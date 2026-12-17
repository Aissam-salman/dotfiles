# Dotfiles (macOS)

Source de vérité de ma config macOS. Chaque dossier reproduit l'arborescence de `$HOME`.

| Dossier | Contenu |
|---|---|
| `ghostty/` | Terminal : config, thèmes clair et sombre, shader de curseur |
| `herdr/` | Multiplexeur (à la place de tmux) et mon plugin de workspaces |
| `nvim/` | Neovim, basé sur kickstart : C/C++, Rust, web |
| `zed/` | Zed, pour le web, en mode vim |
| `zsh/` | zsh + oh-my-zsh, prompt starship |
| `starship/` | Prompt |
| `git/` | Config git, diffs avec delta |
| `lazygit/`, `btop/` | Outils terminal |
| `hammerspoon/` | Raccourcis macOS |
| `tmux/` | Config tmux et scripts de session |
| `Brewfile` | Paquets et applications Homebrew |

L'ancienne config Linux est sur la branche `main`.

## Installation

```bash
git clone -b macos https://github.com/Aissam-salman/dotfiles.git ~/dotfiles
cd ~/dotfiles
brew bundle                # paquets et applications
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" "" --unattended --keep-zshrc
./dev-env --dry            # voir ce qui sera copié
./dev-env                  # copier (écrase les configs existantes)
```

Adapter ensuite le nom et l'email dans `~/.gitconfig`. Les secrets vont dans `~/.zshrc.local`, chargé par `.zshrc` et jamais versionné.

## Raccourcis

- `Ctrl+F` dans zsh : chercher un dossier dans `~/Work`, `~/.config`, `~/dotfiles` (fzf)
- herdr `prefix + s` : workspaces récents, `prefix + Q` : ranger un workspace
- `Cmd+Shift+Entrée` : ouvrir Ghostty
