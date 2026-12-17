-- Web dev helpers (JSX/TSX/HTML)
return {
  { -- Auto close and rename HTML/JSX tags
    'windwp/nvim-ts-autotag',
    event = { 'BufReadPre', 'BufNewFile' },
    opts = {},
  },
}
