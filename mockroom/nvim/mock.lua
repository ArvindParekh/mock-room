-- Loaded with `nvim --cmd "luafile ..."`, before their own config: the Mock Room's rules for an interview, applied
-- without touching ~/.config/nvim. Everything else (plugins, keymaps, LSP, theme) is theirs, as it would be on a
-- real round where the user shares their own screen.
vim.g.mockroom = true

-- No AI help in an interview. Copilot powers both completions and Sidekick's next-edit suggestions, so stopping
-- the Copilot language server whenever it attaches covers both, whatever plugin started it.
vim.g.ai_cmp = false
vim.g.sidekick_nes = false
-- Refuse to start it at all (every LSP client, vim.lsp.enable's included, goes through vim.lsp.start), so there's
-- no "client quit" warning on screen. The LspAttach stop below is the backstop.
local lsp_start = vim.lsp.start
vim.lsp.start = function(config, ...)
  if type(config) == "table" and type(config.name) == "string" and config.name:lower():find("copilot") then
    return nil
  end
  return lsp_start(config, ...)
end
vim.api.nvim_create_autocmd("LspAttach", {
  callback = function(ev)
    local client = vim.lsp.get_client_by_id(ev.data.client_id)
    if client and client.name:lower():find("copilot") then
      vim.schedule(function() client:stop(true) end)
    end
  end,
})

-- Save as the user types, so the interviewer, the Run button and the React preview see the code without :w.
local timer = vim.uv.new_timer()
vim.api.nvim_create_autocmd({ "TextChanged", "TextChangedI" }, {
  callback = function()
    timer:stop()
    timer:start(300, 0, vim.schedule_wrap(function()
      if vim.bo.modified and vim.bo.buftype == "" and vim.api.nvim_buf_get_name(0) ~= "" then
        vim.cmd("silent! noautocmd write")
      end
    end))
  end,
})
vim.opt.swapfile = false

-- Write the file in place. The default may rename the old file away and write a new one, and the room reading it
-- at that instant would see no code at all. Set again after their config loads, in case it changes these.
local function in_place() vim.opt.backupcopy = "yes"; vim.opt.writebackup = false end
in_place()
vim.api.nvim_create_autocmd("VimEnter", { callback = in_place })

-- The room's surface behind their colorscheme: the editor background matches the window it sits in (the room's
-- glass, #09090d), so Neovim reads as part of the room rather than a slab of another color. Syntax colors,
-- lualine and everything else stay theirs. Re-applied if a colorscheme loads later.
local function room_surface()
  for _, group in ipairs({ "Normal", "NormalNC", "EndOfBuffer" }) do
    local hl = vim.api.nvim_get_hl(0, { name = group, link = false })
    hl.bg = "#09090d"
    vim.api.nvim_set_hl(0, group, hl)
  end
  for _, group in ipairs({ "SignColumn", "LineNr", "FoldColumn" }) do
    local hl = vim.api.nvim_get_hl(0, { name = group, link = false })
    hl.bg = nil
    vim.api.nvim_set_hl(0, group, hl)
  end
end
vim.api.nvim_create_autocmd({ "VimEnter", "ColorScheme" }, { callback = room_surface })

-- The room may write the file itself: when the interviewer puts the problem's signature on the pad, it becomes the
-- starting code, as on LeetCode (server.py, Session.pad_stub), but only while the file is still the bare starter. Pick
-- that up: an untouched buffer reloads when the file changes on disk. A buffer with unsaved changes is never
-- reloaded, and the user hasn't typed anything yet when it happens, so nothing of theirs is lost.
vim.opt.autoread = true
local watch = vim.uv.new_timer()
watch:start(700, 700, vim.schedule_wrap(function()
  if vim.fn.mode() == "n" and not vim.bo.modified and vim.bo.buftype == "" then vim.cmd("silent! checktime") end
end))
