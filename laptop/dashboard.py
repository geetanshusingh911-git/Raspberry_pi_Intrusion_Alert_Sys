"""Local presentation view. All camera processing stays in memory."""
import threading
import time
import tkinter as tk
from queue import SimpleQueue
import cv2 as cv
from intrusion_system import Monitor, LOG

BG, PANEL, TEXT, DIM = "#091725", "#112638", "#eff6ff", "#a2bbce"
GREEN, RED, GOLD = "#55e3b6", "#ff626a", "#ffcb65"


def detect(frame, prev, threshold):
    gray = cv.GaussianBlur(cv.cvtColor(frame, cv.COLOR_BGR2GRAY), (5, 5), 0)
    boxes = []
    if prev is not None:
        diff = cv.absdiff(prev, gray)
        mask = cv.threshold(diff, 24, 255, cv.THRESH_BINARY)[1]
        mask = cv.dilate(mask, None, iterations=2)
        for c in cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]:
            if cv.contourArea(c) >= threshold:
                boxes.append(cv.boundingRect(c))
    return gray, boxes


def stream(stop, slot):
    cap = None
    try:
        cap = cv.VideoCapture(0)
        while not stop.is_set():
            ok, frame = cap.read()
            if not ok:
                break
            slot[:] = [(time.monotonic(), cv.flip(cv.resize(frame, (640, 360)), 1))]
    finally:
        if cap is not None:
            cap.release()
        slot[:] = [None]


class Dashboard:
    def __init__(self, root, monitor):
        self.root, self.m = root, monitor
        root.title("Raspberry Pi   |   Intrusion Alert System")
        root.geometry("1100x640")
        root.minsize(840, 490)
        self.c = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.buttons = []
        self.rows = []
        self.slot = []
        self.cancel = threading.Event()
        self.running = False
        self.prev = self.photo = self.last = None
        self.status = "Camera off"
        self.until = self.warm = 0
        self.sensitivity = 0
        self.manual = False
        self.c.bind("<Button-1>", self.click)
        root.bind("<space>", lambda e: self.pulse())
        root.bind("<Escape>", lambda e: root.destroy())
        self.tick()

    def click(self, e):
        for x, y, w, fn in self.buttons:
            if x <= e.x/self.s <= x+w and y <= e.y/self.s <= y+38:
                fn()
                break

    def pulse(self):
        self.manual = True
        self.until = time.monotonic()+2

    def toggle(self):
        self.until = 0
        self.prev = self.photo = self.last = None
        if self.running:
            self.cancel.set()
            self.running = False
            self.status = "Camera off"
        else:
            self.status = "Opening camera..."
            self.running = True
            self.cancel = threading.Event()
            self.slot = []
            threading.Thread(target=stream, args=(self.cancel, self.slot), daemon=True).start()

    def change(self):
        self.sensitivity = (self.sensitivity + 1) % 3

    def mute(self):
        self.m.quiet = not self.m.quiet

    def tick(self):
        now = time.monotonic()
        if self.running and self.slot:
            item = self.slot[0]
            if item is None or now-item[0] > 4:
                self.toggle()
                self.status = "Camera unavailable"
            elif item[0] != self.last:
                self.last, frame = item
                if self.prev is None:
                    self.warm = now+1.3
                self.prev, boxes = detect(frame, self.prev, [160, 850, 3000][self.sensitivity])
                self.status = "Live camera" if now >= self.warm else "Calibrating..."
                if boxes and now >= self.warm:
                    self.until = now+1.5
                    self.manual = False
                    for x,y,w,h in boxes:
                        cv.rectangle(frame,(x,y),(x+w,y+h),(85,80,255),3)
                self.frame = frame
                self.photo = None
        if now >= self.until:
            self.manual = False
            self.m.pin.drive_low()
        else:
            self.m.pin.drive_high()
        while not self.m.events.empty():
            self.rows.insert(0, self.m.events.get())
            self.rows = self.rows[:3]
        self.draw()
        self.root.after(40, self.tick)

    def draw(self):
        c = self.c
        c.delete("all")
        self.buttons = []
        s = self.s = min(c.winfo_width()/1100, c.winfo_height()/640)
        if s < .1:
            return
        on = self.m.active.is_set()
        color = RED if on else GREEN
        def box(x,y,w,h,fill):
            c.create_rectangle(x*s,y*s,(x+w)*s,(y+h)*s,fill=fill,outline="")
        def label(x,y,t,n=16,col=TEXT,bold=False,anchor="w"):
            c.create_text(x*s,y*s,text=t,fill=col,anchor=anchor,
                          font=("Segoe UI", -max(8,int(n*s)), "bold" if bold else "normal"))
        def dot(x,y,r,fill):
            c.create_oval((x-r)*s,(y-r)*s,(x+r)*s,(y+r)*s,fill=fill,outline="")
        def line(col,*coords):
            c.create_line(*[v*s for v in coords],fill=col,width=3*s)
        def button(x,w,title,action,fill=PANEL):
            box(x,583,w,38,fill)
            label(x+w/2,602,title,15,TEXT,True,"center")
            self.buttons.append((x,583,w,action))
        label(24,34,"Raspberry Pi   /   Intrusion Alert System",27,TEXT,True)
        dot(860,34,7,color)
        label(880,34,"MOTION ALERT" if on else "AREA CLEAR",20,color,True)
        box(24,70,592,380,PANEL)
        label(40,93,self.status,17,TEXT,True)
        label(598,93,"MANUAL TEST" if self.manual else "MOTION INPUT",13,GOLD if self.manual else DIM,True,"e")
        box(32,118,576,324,"#07111c")
        if self.running and self.last is not None:
            width = int(576*s)
            if self.photo is None or self.photo.width()!=width:
                img = cv.resize(self.frame,(width,int(324*s)))
                self.photo = tk.PhotoImage(data=cv.imencode(".ppm",img)[1].tobytes(),format="PPM")
            c.create_image(32*s,118*s,anchor="nw",image=self.photo)
        else:
            label(320,250,"Start camera",29,GREEN,True,"center")
            label(320,291,"Move a pen or hand in front of the lens.",18,TEXT,False,"center")
            label(320,325,"Press Space to test the circuit without a camera.",15,DIM,False,"center")
        box(632,70,444,380,PANEL)
        label(650,94,"Virtual circuit",18,TEXT,True)
        label(1058,94,"GPIO ZERO",13,DIM,True,"e")
        wire = RED if on else "#547083"
        line(wire,714,223,714,266,782,266)
        line(wire,926,210,988,210,988,185)
        line(wire,926,300,994,300,994,327)
        box(675,161,78,60,"#247861")
        dot(714,185,30,"#b4c8cf")
        dot(714,185,23,"#e8f4f9")
        dot(714,185,12,"#c8dae6")
        label(714,136,"PIR input",16,TEXT,True,"center")
        label(714,293,"HIGH" if on else "LOW",17,color,True,"center")
        box(778,147,150,217,"#17634f")
        for x in (788,917):
            for y in range(160,358,14):
                dot(x,y,3,GOLD)
        box(814,178,76,48,"#103836")
        label(852,202,"GPIO",18,TEXT,True,"center")
        label(802,266,"17   IN",15,TEXT,True)
        label(902,300,"OUT   27",15,TEXT,True,"e")
        label(852,340,"Raspberry Pi",14,TEXT,True,"center")
        dot(988,171,28,"#793741" if on else "#273b4a")
        dot(988,171,18,RED if on else "#61404a")
        label(988,236,"LED ON" if on else "LED OFF",15,color,True,"center")
        dot(994,337,28,wire)
        dot(994,337,24,"#07111c")
        dot(994,337,9,wire)
        if on:
            for r in (34,41):
                c.create_arc((994-r)*s,(337-r)*s,(994+r)*s,(337+r)*s,start=-35,extent=70,style="arc",outline=RED,width=2*s)
        label(994,389,"Buzzer ON" if on else "Buzzer OFF",15,color,True,"center")
        label(650,424,"LED mirrors the alarm   /   GPIO 27 drives the buzzer",14,DIM)
        box(24,464,1052,104,PANEL)
        label(42,490,"Event log",19,TEXT,True)
        label(42,526,"Local time",14,DIM)
        if not self.rows:
            label(210,512,"Waiting for the first motion event",17,DIM)
        for i,(row,saved) in enumerate(self.rows):
            y=486+29*i
            label(210,y,row[0][11:23],16)
            label(393,y,row[1].replace("_"," "),16,RED if row[3]=="ON" else GREEN,True)
            label(660,y,"Buzzer "+row[3],16)
            label(885,y,"CSV saved" if saved else "CSV write failed",15,DIM if saved else GOLD)
        button(24,185,"Stop camera" if self.running else "Start camera",self.toggle,"#096855")
        button(221,230,"Sensitivity: "+["High","Medium","Low"][self.sensitivity],self.change)
        button(463,206,"Test motion  [Space]",self.pulse)
        button(681,175,"Unmute" if self.m.quiet else "Mute",self.mute)
        button(868,208,"Exit  [Esc]",self.root.destroy)


if __name__ == "__main__":
    root = tk.Tk()
    monitor = Monitor()
    try:
        app = Dashboard(root, monitor)
        root.mainloop()
    finally:
        if "app" in globals():
            app.cancel.set()
        monitor.close()
