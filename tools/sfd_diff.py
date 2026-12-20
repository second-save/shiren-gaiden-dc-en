"""Frames that differ between two movies, by decode order: sfd_diff.py A.SFD B.SFD  (prints ranges and worst MSE)."""
import itertools, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sfd
rs, na = [], 0
for n, (a, b) in enumerate(itertools.zip_longest(sfd.frames(sys.argv[1]), sfd.frames(sys.argv[2]))):
    assert a is not None and b is not None, 'frame counts differ at %d' % n
    m = float(((a.astype(np.int16) - b) ** 2).mean())
    if m > 2:
        if rs and n - rs[-1][1] <= 1:
            rs[-1][1] = n; rs[-1][2] = max(rs[-1][2], m)
        else:
            rs.append([n, n, m])
print(n + 1, 'frames; changed:', [(a, b, round(m)) for a, b, m in rs])
