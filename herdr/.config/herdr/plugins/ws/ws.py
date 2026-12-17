#!/usr/bin/env python3
"""Herdr workspace manager: recent list, park (save + close), restore.

Usage:
  ws.py picker            fzf popup over open + parked workspaces
  ws.py list              rows for the picker
  ws.py park [WS_ID]      snapshot a workspace, then close it
  ws.py open LABEL        focus an open workspace or restore a parked one
  ws.py touch             record the focused workspace as recently used
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time

HERDR = os.environ.get("HERDR_BIN_PATH") or shutil.which("herdr") or "herdr"
STATE = os.environ.get("HERDR_PLUGIN_STATE_DIR") or os.path.expanduser("~/.local/state/herdr-ws")
SAVED = os.path.join(STATE, "saved")
RECENT = os.path.join(STATE, "recent.json")
SHELLS = {"zsh", "bash", "sh", "fish", "-zsh", "-bash", "login"}
HOME = os.path.expanduser("~")


def herdr(*args):
    out = subprocess.run([HERDR, *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"herdr {' '.join(args)}: {out.stderr.strip() or out.stdout.strip()}")
    try:
        return json.loads(out.stdout).get("result", {})
    except json.JSONDecodeError:
        return {}


def slug(label):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", label).strip("_") or "workspace"


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def touch_label(label):
    recent = load_json(RECENT, {})
    recent[label] = time.time()
    save_json(RECENT, recent)


def workspaces():
    return herdr("workspace", "list").get("workspaces", [])


# ---------- snapshot ----------

def build_tree(rect, panes, splits):
    """Rebuild the split tree from flat pane/split rectangles."""
    if len(panes) == 1:
        return {"pane": panes[0]["pane_id"]}
    split = next((s for s in splits if s["rect"] == rect), None)
    if split is None:  # fallback: smallest split containing all panes
        split = splits[0]
    r, ratio = split["rect"], split["ratio"]
    if split["direction"] == "right":
        bound = r["x"] + r["width"] * ratio
        first = [p for p in panes if p["rect"]["x"] + p["rect"]["width"] / 2 < bound]
        bx = min(p["rect"]["x"] for p in panes if p not in first)
        r1 = dict(r, width=bx - r["x"])
        r2 = dict(r, x=bx, width=r["x"] + r["width"] - bx)
    else:
        bound = r["y"] + r["height"] * ratio
        first = [p for p in panes if p["rect"]["y"] + p["rect"]["height"] / 2 < bound]
        by = min(p["rect"]["y"] for p in panes if p not in first)
        r1 = dict(r, height=by - r["y"])
        r2 = dict(r, y=by, height=r["y"] + r["height"] - by)
    second = [p for p in panes if p not in first]
    rest = [s for s in splits if s is not split]
    return {"split": {
        "dir": split["direction"], "ratio": ratio,
        "first": build_tree(r1, first, rest),
        "second": build_tree(r2, second, rest),
    }}


def pane_command(pane_id, info):
    """Command to replay in the pane on restore."""
    if info.get("agent") == "claude":
        sess = (info.get("agent_session") or {}).get("value")
        return {"claude": sess or ""}
    try:
        procs = herdr("pane", "process-info", "--pane", pane_id)["process_info"]["foreground_processes"]
    except (RuntimeError, KeyError):
        return {}
    for p in procs:
        if p.get("name") not in SHELLS and p.get("argv"):
            return {"cmd": shlex.join(p["argv"])}
    return {}


def fill_leaves(tree, infos):
    if "pane" in tree:
        pid = tree["pane"]
        info = infos.get(pid, {})
        tree["pane"] = {"cwd": info.get("foreground_cwd") or info.get("cwd") or HOME,
                        **pane_command(pid, info)}
    else:
        fill_leaves(tree["split"]["first"], infos)
        fill_leaves(tree["split"]["second"], infos)


def snapshot(ws):
    wid = ws["workspace_id"]
    infos = {p["pane_id"]: p for p in herdr("pane", "list", "--workspace", wid).get("panes", [])}
    tabs = []
    for t in herdr("tab", "list", "--workspace", wid).get("tabs", []):
        lay = None
        for pid, p in infos.items():
            if p["tab_id"] == t["tab_id"]:
                lay = herdr("pane", "layout", "--pane", pid)["layout"]
                break
        if lay is None:
            continue
        tree = build_tree(lay["area"], lay["panes"], lay["splits"])
        fill_leaves(tree, infos)
        tabs.append({"label": t.get("label") or "", "active": t["tab_id"] == ws.get("active_tab_id"),
                     "tree": tree})
    first_cwd = next((p.get("cwd") for p in infos.values()), HOME)
    return {"label": ws["label"], "cwd": first_cwd, "saved_at": time.time(), "tabs": tabs}


def busy_agents(wid):
    panes = herdr("pane", "list", "--workspace", wid).get("panes", [])
    return [p["pane_id"] for p in panes if p.get("agent_status") in ("working", "blocked")]


def park(wid=None, force=False):
    wid = wid or os.environ.get("HERDR_WORKSPACE_ID")
    ws = next((w for w in workspaces() if w["workspace_id"] == wid or w["label"] == wid), None)
    if ws is None:
        sys.exit(f"workspace not found: {wid}")
    busy = busy_agents(ws["workspace_id"])
    if busy and not force:
        sys.exit(f"{ws['label']}: agent still working in {', '.join(busy)} — not parked")
    snap = snapshot(ws)
    save_json(os.path.join(SAVED, slug(ws["label"]) + ".json"), snap)
    touch_label(ws["label"])
    herdr("workspace", "close", ws["workspace_id"])
    print(f"parked {ws['label']}")


# ---------- restore ----------

def leaf_first(tree):
    while "split" in tree:
        tree = tree["split"]["first"]
    return tree["pane"]


def build(tree, pane_id, leaves):
    if "pane" in tree:
        leaves.append((pane_id, tree["pane"]))
        return
    s = tree["split"]
    cwd = leaf_first(s["second"]).get("cwd", HOME)
    new = herdr("pane", "split", "--pane", pane_id, "--direction", s["dir"],
                "--ratio", str(s["ratio"]), "--cwd", cwd, "--no-focus")["pane"]["pane_id"]
    build(s["first"], pane_id, leaves)
    build(s["second"], new, leaves)


def run_in(pane_id, leaf):
    if "claude" in leaf:
        cmd = f"claude --resume {leaf['claude']}" if leaf["claude"] else "claude --continue"
    elif leaf.get("cmd"):
        cmd = leaf["cmd"]
    else:
        return
    herdr("pane", "send-text", pane_id, cmd)
    herdr("pane", "send-keys", pane_id, "enter")


def restore(label):
    snap = load_json(os.path.join(SAVED, slug(label) + ".json"), None)
    if not snap or not snap.get("tabs"):
        sys.exit(f"no saved layout for {label}")
    tabs = snap["tabs"]
    first_cwd = leaf_first(tabs[0]["tree"]).get("cwd", HOME)
    res = herdr("workspace", "create", "--cwd", first_cwd, "--label", snap["label"], "--focus")
    wid = res["workspace"]["workspace_id"]
    leaves, active_tab = [], None
    for i, t in enumerate(tabs):
        if i == 0:
            tab_id, root = res["tab"]["tab_id"], res["root_pane"]["pane_id"]
        else:
            cwd = leaf_first(t["tree"]).get("cwd", HOME)
            r = herdr("tab", "create", "--workspace", wid, "--cwd", cwd, "--no-focus")
            tab_id, root = r["tab"]["tab_id"], r["root_pane"]["pane_id"]
        if t.get("label"):
            herdr("tab", "rename", tab_id, t["label"])
        if t.get("active"):
            active_tab = tab_id
        build(t["tree"], root, leaves)
    time.sleep(0.4)  # let shells reach their prompt
    for pane_id, leaf in leaves:
        run_in(pane_id, leaf)
    if active_tab:
        herdr("tab", "focus", active_tab)
    touch_label(snap["label"])


def open_ws(label):
    ws = next((w for w in workspaces() if w["label"] == label), None)
    if ws:
        herdr("workspace", "focus", ws["workspace_id"])
        touch_label(label)
    else:
        restore(label)


# ---------- picker ----------

def ago(ts):
    d = time.time() - ts
    for unit, sec in (("j", 86400), ("h", 3600), ("min", 60)):
        if d >= sec:
            return f"{int(d // sec)} {unit}"
    return "now"


def rows():
    recent = load_json(RECENT, {})
    live = {w["label"]: w for w in workspaces()}
    saved = {}
    if os.path.isdir(SAVED):
        for f in os.listdir(SAVED):
            if f.endswith(".json"):
                s = load_json(os.path.join(SAVED, f), None)
                if s:
                    saved[s["label"]] = s
    labels = set(live) | set(saved)
    out = []
    for label in sorted(labels, key=lambda l: -recent.get(l, saved.get(l, {}).get("saved_at", 0))):
        if label in live:
            w = live[label]
            mark = "●" if not w.get("focused") else "◆"
            state = f"open  {w.get('tab_count', 0)} tabs {w.get('pane_count', 0)} panes"
            cwd = saved.get(label, {}).get("cwd", "")
        else:
            s = saved[label]
            mark, state, cwd = "○", f"parked {ago(s['saved_at'])}", s.get("cwd", "")
        cwd = cwd.replace(HOME, "~")
        out.append(f"{label}\t{mark} {label:<22} {state:<26} {cwd}")
    return out


def picker():
    fzf = shutil.which("fzf") or "/opt/homebrew/bin/fzf"
    me = f"python3 {shlex.quote(os.path.abspath(__file__))}"
    header = "enter open · ctrl-x park (save+close) · esc quit\n◆ current  ● open  ○ parked"
    proc = subprocess.run(
        [fzf, "--delimiter", "\t", "--with-nth", "2", "--no-sort", "--reverse",
         "--prompt", "workspace > ", "--header", header, "--header-first",
         "--bind", f"ctrl-x:execute({me} park {{1}} || sleep 2)+reload({me} list)",
         "--bind", "j:down,k:up,/:show-input+unbind(j,k,/)",
         "--no-input"],
        input="\n".join(rows()), capture_output=False, stdout=subprocess.PIPE, text=True)
    choice = proc.stdout.strip()
    if choice:
        open_ws(choice.split("\t", 1)[0])


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "picker"
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd == "picker":
        picker()
    elif cmd == "list":
        print("\n".join(rows()))
    elif cmd == "park":
        park(arg, force="--force" in sys.argv)
    elif cmd == "open":
        open_ws(arg)
    elif cmd == "touch":
        ws = next((w for w in workspaces() if w.get("focused")), None)
        if ws:
            touch_label(ws["label"])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        sys.exit(str(e))
