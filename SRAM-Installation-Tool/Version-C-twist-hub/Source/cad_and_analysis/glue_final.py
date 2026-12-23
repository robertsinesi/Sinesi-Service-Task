import subprocess, json, re
o = subprocess.run(["python3", "glue2d.py", "77.8", "-3"], capture_output=True, text=True).stdout; print(o)
import numpy as np, bars_c as B, tool_c as T
X = B.X; F = 77.8; d = lambda xs: np.where((X > xs[0]) & (X < xs[1]), 3.175, 0.); teq = lambda q: (4.7625**3 + q**3)**(1/3)
Mf, cf, _ = B.solve(teq(d(T.XSF)), B.w_front(X), 1); Mb, cb, _ = B.solve(teq(d(T.XSB)), B.w_back(X), 0); If = B.w_front(X) * teq(d(T.XSF))**3 / 12; Ib = B.w_back(X) * teq(d(T.XSB))**3 / 12
print("glue failed: front", (F * np.abs(Mf) * 4.7625 / 2 / If).max(), "back", (F * np.abs(Mb) * 4.7625 / 2 / Ib).max(), "flex", 72.4 * (cf + cb))
