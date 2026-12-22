import tkinter as tk
import time
import numpy as np
import dashboard as d
from tempfile import TemporaryDirectory
from pathlib import Path
with TemporaryDirectory() as folder:
    root=tk.Tk()
    root.withdraw()
    root.update()
    m=d.Monitor(Path(folder)/'test.csv',quiet=True)
    try:
        a=d.Dashboard(root,m)
        a.c.winfo_width=lambda:1100
        a.c.winfo_height=lambda:640
        a.running=True
        frame=np.full((360,640,3),220,np.uint8)
        a.slot=[(time.monotonic(),frame.copy())]
        a.tick()
        assert a.photo.width()==576
        a.warm=0
        frame[60:200,100:105]=5
        a.slot=[(time.monotonic(),frame)]
        a.tick()
        assert m.active.wait(1)
        time.sleep(.1)
        a.tick()
        assert a.rows[0][0][3]=='ON'
        time.sleep(1.6)
        a.tick()
        time.sleep(.15)
        a.tick()
        assert a.rows[0][0][3]=='OFF'
        print("Dashboard + thin object + auto-clear OK")
    finally:
        root.destroy()
        m.close()
