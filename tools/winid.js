// print the CGWindowID of the largest window owned by PID (argv[0])
ObjC.import('CoreGraphics');
function run(argv) {
  const list = ObjC.deepUnwrap(ObjC.castRefToObject($.CGWindowListCopyWindowInfo(0, 0)));
  const w = list.filter(x => x.kCGWindowOwnerPID == Number(argv[0]))
    .sort((a, b) => b.kCGWindowBounds.Width * b.kCGWindowBounds.Height - a.kCGWindowBounds.Width * a.kCGWindowBounds.Height);
  return w.length ? String(w[0].kCGWindowNumber) : '';
}
