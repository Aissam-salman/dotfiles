-- Theme switcher + transparency toggle, persisted across restarts.
local M = {}

M.themes = {
  'tokyonight-night',
  'tokyonight-storm',
  'tokyonight-moon',
  'catppuccin-mocha',
  'catppuccin-macchiato',
  'catppuccin-frappe',
  'kanagawa-wave',
  'kanagawa-dragon',
  'rose-pine-main',
  'rose-pine-moon',
  'gruvbox',
  'nightfox',
  'carbonfox',
  'duskfox',
  'onedark',
  'everforest',
  'cyberdream',
}

-- Used when macOS is in light mode (never transparent: unreadable on a light terminal)
M.light_themes = {
  'catppuccin-latte',
  'tokyonight-day',
  'rose-pine-dawn',
  'kanagawa-lotus',
  'dayfox',
  'dawnfox',
}

local state_file = vim.fn.stdpath 'state' .. '/theme.json'
local state = { theme = 'tokyonight-night', theme_light = 'catppuccin-latte', transparent = false }

-- Groups whose background is cleared when transparency is on
local transparent_groups = {
  'Normal',
  'NormalNC',
  'NormalFloat',
  'FloatBorder',
  'FloatTitle',
  'SignColumn',
  'FoldColumn',
  'LineNr',
  'CursorLineNr',
  'EndOfBuffer',
  'StatusLine',
  'StatusLineNC',
  'TabLine',
  'TabLineFill',
  'WinBar',
  'WinBarNC',
  'WinSeparator',
  'VertSplit',
  'MsgArea',
  'TelescopeNormal',
  'TelescopeBorder',
  'TelescopePromptNormal',
  'TelescopePromptBorder',
  'TelescopeResultsNormal',
  'TelescopeResultsBorder',
  'TelescopePreviewNormal',
  'TelescopePreviewBorder',
  'WhichKeyNormal',
  'WhichKeyBorder',
  'NeoTreeNormal',
  'NeoTreeNormalNC',
  'NeoTreeEndOfBuffer',
  'MiniStatuslineInactive',
  'MiniStatuslineFilename',
}

local function save()
  pcall(vim.fn.writefile, { vim.json.encode(state) }, state_file)
end

local function load()
  local ok, lines = pcall(vim.fn.readfile, state_file)
  if not ok or not lines[1] then
    return
  end
  local ok_json, data = pcall(vim.json.decode, lines[1])
  if ok_json and type(data) == 'table' then
    state = vim.tbl_extend('force', state, data)
  end
end

local function is_light()
  local out = vim.fn.system { 'defaults', 'read', '-g', 'AppleInterfaceStyle' }
  return vim.v.shell_error ~= 0 or not out:match 'Dark'
end

local light = false

local function clear_backgrounds()
  for _, group in ipairs(transparent_groups) do
    local hl = vim.api.nvim_get_hl(0, { name = group, link = false })
    if not vim.tbl_isempty(hl) or group == 'Normal' then
      hl.bg = nil
      hl.ctermbg = nil
      vim.api.nvim_set_hl(0, group, hl)
    end
  end
end

function M.apply(theme)
  vim.o.background = light and 'light' or 'dark'
  local ok, err = pcall(vim.cmd.colorscheme, theme)
  if not ok then
    vim.notify('Theme "' .. theme .. '" introuvable: ' .. err, vim.log.levels.ERROR)
    return false
  end
  state[light and 'theme_light' or 'theme'] = theme
  save()
  return true
end

local function current()
  return light and state.theme_light or state.theme
end

-- Re-read the system appearance and switch theme if it changed
function M.sync()
  local now = is_light()
  if now ~= light then
    light = now
    M.apply(current())
  end
end

function M.toggle_transparency()
  state.transparent = not state.transparent
  save()
  -- Reload the theme so its original backgrounds come back when disabling
  M.apply(current())
  vim.notify('Transparence ' .. (state.transparent and 'activée' or 'désactivée'))
end

function M.pick()
  local original = current()
  vim.ui.select(light and M.light_themes or M.themes, {
    prompt = 'Theme (actuel: ' .. original .. ')',
  }, function(choice)
    if choice then
      M.apply(choice)
    end
  end)
end

function M.setup()
  load()

  vim.api.nvim_create_autocmd('ColorScheme', {
    group = vim.api.nvim_create_augroup('custom-transparency', { clear = true }),
    callback = function()
      if state.transparent and not light then
        clear_backgrounds()
      end
    end,
  })

  light = is_light()
  if not M.apply(current()) then
    M.apply(light and 'catppuccin-latte' or 'tokyonight-night')
  end

  -- Follow macOS light/dark changes when coming back to nvim
  vim.api.nvim_create_autocmd('FocusGained', {
    group = vim.api.nvim_create_augroup('custom-appearance', { clear = true }),
    callback = M.sync,
  })

  vim.keymap.set('n', '<leader>tt', M.toggle_transparency, { desc = '[T]oggle [T]ransparence' })
  vim.keymap.set('n', '<leader>tc', M.pick, { desc = '[T]heme [C]hanger' })
end

return M
