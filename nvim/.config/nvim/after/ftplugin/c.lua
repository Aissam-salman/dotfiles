-- C / C++ settings (42 Norm: tabs of width 4, 80 columns max)
vim.bo.expandtab = false
vim.bo.tabstop = 4
vim.bo.shiftwidth = 4
vim.bo.softtabstop = 4
vim.wo.colorcolumn = '81'
vim.opt_local.list = true
vim.opt_local.listchars = { tab = '  ', trail = '·', nbsp = '␣' }

local map = function(lhs, rhs, desc)
  vim.keymap.set('n', lhs, rhs, { buffer = true, desc = desc })
end

-- Switch between foo.c / foo.cpp and foo.h / foo.hpp
map('<leader>ch', '<cmd>LspClangdSwitchSourceHeader<CR>', '[C] Switch source/[H]eader')
-- Build with the Makefile of the current directory, errors go to the quickfix list
map('<leader>cm', '<cmd>make<CR><cmd>cwindow<CR>', '[C] [M]ake')
map('<leader>cr', '<cmd>make re<CR><cmd>cwindow<CR>', '[C] make [R]e')
