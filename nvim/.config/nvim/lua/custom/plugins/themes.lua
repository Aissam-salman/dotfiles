-- Colorschemes. They are lazy-loaded by lazy.nvim when `:colorscheme` is called.
-- The active theme and transparency are managed in `lua/custom/themes.lua`.
return {
  { 'catppuccin/nvim', name = 'catppuccin', lazy = true },
  { 'rebelot/kanagawa.nvim', lazy = true },
  { 'rose-pine/neovim', name = 'rose-pine', lazy = true },
  { 'ellisonleao/gruvbox.nvim', lazy = true },
  { 'EdenEast/nightfox.nvim', lazy = true },
  { 'navarasu/onedark.nvim', lazy = true },
  { 'neanias/everforest-nvim', lazy = true },
  { 'scottmckendry/cyberdream.nvim', lazy = true },
}
