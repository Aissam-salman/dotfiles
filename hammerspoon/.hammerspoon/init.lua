require("hs.ipc")

hs.autoLaunch(true)

-- Launch Ghostty, or focus it if already running
hs.hotkey.bind({"cmd", "shift"}, "return", function()
  hs.application.launchOrFocus("Ghostty")
end)

-- Switch both monitors to the next/previous AeroSpace workspace pair
local aerospace = "/opt/homebrew/bin/aerospace"
local workspaceCount = 10

function switchWorkspace(step)
  local focused = hs.execute(aerospace .. " list-workspaces --focused")
  local current = tonumber(focused:match("%d+")) or 1
  local target = (current - 1 + step) % workspaceCount + 1
  hs.execute(string.format("%s workspace b%d; %s workspace %d", aerospace, target, aerospace, target))
end

-- Three-finger horizontal swipe, same direction as macOS Spaces
local swipeThreshold = 0.1
local swipeStartX = nil
local swipeFired = false

-- Global so the tap is not garbage collected
threeFingerSwipe = hs.eventtap.new({hs.eventtap.event.types.gesture}, function(event)
  local sumX, count = 0, 0
  for _, touch in ipairs(event:getTouches() or {}) do
    if touch.touching and touch.normalizedPosition then
      sumX = sumX + touch.normalizedPosition.x
      count = count + 1
    end
  end

  if count ~= 3 then
    swipeStartX, swipeFired = nil, false
    return false
  end

  local x = sumX / count
  if not swipeStartX then
    swipeStartX = x
  elseif not swipeFired and math.abs(x - swipeStartX) > swipeThreshold then
    swipeFired = true
    switchWorkspace(x < swipeStartX and 1 or -1)
  end
  return false
end)
threeFingerSwipe:start()
