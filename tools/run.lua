-- run.lua (from Siege, S_AUTO may end: "en,gx,from,to"): boot the CPC, RUN"SIEGE.GAM (the game without the loader), press keys on a schedule, take snapshots.
-- env: S_SHOTS dir, S_FRAMES total frames, S_EVERY snapshot interval (0 = none),
--      S_FROM first snapshot frame, S_KEYS "start-end:key,start-end:key,..." (CPC key numbers row*8+bit)
--      S_WATCH "addr+addr,every" logs bytes to watch.txt; S_RUN command to type (default RUN"SIEGE.GAM; RUN"SIEGE runs the loader), S_DUMP "addr,len,file,frame" RAM dump
local function env(n, d) local v = os.getenv(n); if v == nil or v == "" then return d end; return v end
local SHOTS = env("S_SHOTS", ".")
local MAXF = tonumber(env("S_FRAMES", "1500"))
local EVERY = tonumber(env("S_EVERY", "50"))
local FROM = tonumber(env("S_FROM", "300"))
local RUNCMD = env("S_RUN", 'RUN"SIEGE.GAM')
local NK = manager.machine.natkeyboard
local SCR = manager.machine.screens[":screen"]
local MEMSP = manager.machine.devices[":maincpu"].spaces["program"]
local RAM = { read = function(self, a) return MEMSP:read_u8(a) end }
local KEYFIELD = {}
for row = 0, 9 do
  local port = manager.machine.ioport.ports[string.format(":kbrow.%d", row)]
  if port then
    for name, f in pairs(port.fields) do
      for bit = 0, 7 do if f.mask == (1 << bit) then KEYFIELD[row * 8 + bit] = f end end
    end
  end
end
local SCHED = {}
for a, b, k in env("S_KEYS", ""):gmatch("(%d+)-(%d+):(%d+)") do
  SCHED[#SCHED + 1] = { tonumber(a), tonumber(b), tonumber(k) }
end
local DUMPS = {}
for a, l, f, fr in env("S_DUMP", ""):gmatch("(%x+),(%d+),([^,]+),(%d+)") do
  DUMPS[#DUMPS + 1] = { tonumber(a, 16), tonumber(l), f, tonumber(fr) }
end
-- S_POKE="frame:SYMBOL_OR_HEX=value,..." write bytes (symbols resolved by run.sh into hex)
local POKES = {}
for fr, a, v in env("S_POKE", ""):gmatch("(%d+):(%x+)=(%d+)") do
  POKES[#POKES + 1] = { tonumber(fr), tonumber(a, 16), tonumber(v) }
end
-- S_AUTO="enemy_addr,gx_addr,from_frame": a test autopilot from that frame: the gun goes under the
-- lowest enemy that is in its place (or on its way to it) and fires
local AEN, AGX, AFR = env("S_AUTO", ""):match("(%x+),(%x+),(%d+)")
local ATO = tonumber(env("S_AUTO", ""):match("%x+,%x+,%d+,(%d+)") or "999999")
local function auto(F)
  local best, by = nil, -1
  for i = 0, 7 do
    local b = tonumber(AEN, 16) + 16 * i
    local st, x, y = RAM:read(b), RAM:read(b + 3), RAM:read(b + 5)
    if st >= 2 and y > by then best, by = x, y end
  end
  local gx = RAM:read(tonumber(AGX, 16)) + 8
  local L, R, FI = KEYFIELD[8], KEYFIELD[1], KEYFIELD[47]
  L:set_value(0); R:set_value(0)
  if best then
    if best < gx - 2 then L:set_value(1) elseif best > gx + 2 then R:set_value(1) end
  end
  FI:set_value((F % 8 < 4) and 1 or 0)
end
-- S_STAT="frames_addr,nrender_addr,from_frame": print rendered frames per second from there to the end
local STA, STB, STF = env("S_STAT", ""):match("(%x+),(%x+),(%d+)")
local st0 = nil
local function rw(a) return RAM:read(a) | (RAM:read(a + 1) << 8) end
-- S_WATCH="addr+addr+...,every": write F and those bytes to watch.txt every so many frames
local WA, WE = env("S_WATCH", ""):match("([%x+]+),(%d+)")
local WF = nil
if WA then WF = io.open(SHOTS .. "/watch.txt", "w") end
local F = 0
FN = emu.add_machine_frame_notifier(function()
  F = F + 1
  if F == 60 then NK:post_coded(RUNCMD .. '{ENTER}') end
  for _, s in ipairs(SCHED) do
    local f = KEYFIELD[s[3]]
    if f then
      if F == s[1] then f:set_value(1) elseif F == s[2] then f:set_value(0) end
    end
  end
  for _, p in ipairs(POKES) do
    if F == p[1] then MEMSP:write_u8(p[2], p[3]) end
  end
  if AEN and F >= tonumber(AFR) and F < ATO then auto(F) end
  if AEN and F == ATO then for _, k in ipairs({8, 1, 47}) do KEYFIELD[k]:set_value(0) end end
  for _, d in ipairs(DUMPS) do
    if F == d[4] then
      local t = {}
      for a = d[1], d[1] + d[2] - 1 do t[#t + 1] = string.char(RAM:read(a)) end
      local o = io.open(d[3], "wb"); o:write(table.concat(t)); o:close()
    end
  end
  if EVERY > 0 and F >= FROM and (F - FROM) % EVERY == 0 then
    SCR:snapshot(string.format("%s/f%05d.png", SHOTS, F))
  end
  if STA and F == tonumber(STF) then st0 = { rw(tonumber(STA, 16)), rw(tonumber(STB, 16)) } end
  if WF and F % tonumber(WE) == 0 then
    local t = { tostring(F) }
    for a in WA:gmatch("%x+") do t[#t + 1] = tostring(RAM:read(tonumber(a, 16))) end
    WF:write(table.concat(t, " ") .. "\n")
  end
  if F >= MAXF then
    if WF then WF:close() end
    if st0 then
      local fr, nr = rw(tonumber(STA, 16)) - st0[1], rw(tonumber(STB, 16)) - st0[2]
      local f = io.open(SHOTS .. "/stat.txt", "w")
      f:write(string.format("ticks=%d frames=%d fps=%.2f\n", fr, nr, nr * 50 / math.max(fr, 1))); f:close()
    end
    manager.machine:exit()
  end
end)
