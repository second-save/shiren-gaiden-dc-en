-- Flycast route runner. Env: FC_ROUTE (route file), FC_OUT (shot dir), FC_WIN (window id file).
-- Route lines:  wait N | press BTN[+BTN] [N frames, default 4] | shot NAME | w8 ADDR VAL | w16/w32 ADDR VAL | quit
local BTN = { C = 1, B = 2, A = 4, START = 8, UP = 0x10, DOWN = 0x20, LEFT = 0x40, RIGHT = 0x80,
  Z = 0x100, Y = 0x200, X = 0x400, D = 0x800 }
local route, pc, waitn, held = {}, 1, 0, 0
local out = os.getenv("FC_OUT") or "."
local f = io.open(os.getenv("FC_ROUTE") or "", "r")
if f then
  for l in f:lines() do if l:match("%S") and not l:match("^#") then route[#route + 1] = l end end
  f:close()
end

local function winid()
  local w = io.open(os.getenv("FC_WIN") or "", "r")
  if not w then return nil end
  local id = w:read("*l"); w:close(); return id
end

function cbVBlank()
  if waitn > 0 then
    waitn = waitn - 1
    if waitn == 0 and held ~= 0 then flycast.input.releaseButtons(1, held); held = 0; waitn = 4 end
    return
  end
  local l = route[pc]
  if not l then return end
  pc = pc + 1
  local cmd, a, b = l:match("^(%S+)%s*(%S*)%s*(%S*)")
  if cmd == "wait" then waitn = tonumber(a)
  elseif cmd == "press" then
    held = 0
    for name in a:gmatch("[^+]+") do held = held | BTN[name] end
    flycast.input.pressButtons(1, held)
    waitn = tonumber(b) or 4
  elseif cmd == "shot" then
    local id = winid()
    if id then os.execute(string.format("screencapture -x -o -l%s '%s/%s.png'", id, out, a)) end
  elseif cmd == "w8" then flycast.memory.write8(tonumber(a), tonumber(b))
  elseif cmd == "w16" then flycast.memory.write16(tonumber(a), tonumber(b))
  elseif cmd == "w32" then flycast.memory.write32(tonumber(a), tonumber(b))
  elseif cmd == "quit" then flycast.emulator.exit()
  end
end
