// Send key presses to a process without focusing it. usage: osascript -l JavaScript tools/key.js PID KEY[:holdms] ...
// KEY: start a b x y up down left right (Flycast default keyboard map), or wNNN = wait NNN ms
ObjC.import('CoreGraphics');
const MAP = { f2: 120, f4: 118, tab: 48, l: 12, r: 14, start: 36, a: 7, b: 8, x: 6, y: 1, up: 126, down: 125, left: 123, right: 124 };
function run(argv) {
  const pid = Number(argv[0]);
  for (const tok of argv.slice(1)) {
    if (tok[0] == 'w' && !isNaN(tok.slice(1))) { delay(Number(tok.slice(1)) / 1000); continue; }
    const [k, hold] = tok.split(':');
    const code = k in MAP ? MAP[k] : Number(k.slice(1));   // kNN = raw macOS key code
    const dn = $.CGEventCreateKeyboardEvent(null, code, true);
    if (k[0] == 'f' && k.length == 2) $.CGEventSetFlags(dn, 0x800000);   // function keys carry the Fn flag
    $.CGEventPostToPid(pid, dn);
    delay((Number(hold) || 120) / 1000);
    const up = $.CGEventCreateKeyboardEvent(null, code, false);
    $.CGEventPostToPid(pid, up);
    delay(0.25);
  }
}
