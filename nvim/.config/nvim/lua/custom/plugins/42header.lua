-- 42 school header: insert/update with <F1> or :Stdheader
return {
  '42Paris/42header',
  keys = { { '<F1>', '<cmd>Stdheader<CR>', desc = '42 header' } },
  cmd = 'Stdheader',
  init = function()
    vim.g.user42 = 'alamjada'
    vim.g.mail42 = 'alamjada@student.42.fr'
  end,
}
