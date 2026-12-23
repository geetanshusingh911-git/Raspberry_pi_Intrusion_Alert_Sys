"""Local presentation view. All camera processing stays in memory."""
import threading
import time
import tkinter as tk
from queue import SimpleQueue
import cv2 as cv
from intrusion_system import Monitor, LOG

BG, TEXT, DIM = "#ffffff", "#152537", "#45566a"
GREEN, RED, RULE = "#006b51", "#b71c32", "#dce3e9"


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
        self.expanded = False
        self.buttons = {}
        self.rows = []
        self.slot = []
        self.cancel = threading.Event()
        self.running = False
        self.prev = self.photo = self.last = None
        self.status = "Camera off"
        self.until = self.warm = 0
        self.sensitivity = 0
        self.manual = False
        actions = [
            ("camera", self.toggle), ("view", self.expand),
            ("sensitivity", self.change), ("test", self.pulse), ("sound", self.mute)
        ]
        for key, action in actions:
            primary = key == "camera"
            button = tk.Button(root, command=action, takefocus=True,
                               font=("Segoe UI", -15, "bold"), cursor="hand2",
                               bg=GREEN if primary else "#edf2f6",
                               fg=BG if primary else TEXT, relief="flat",
                               activebackground="#d6e7ee", activeforeground=TEXT,
                               borderwidth=0, highlightthickness=0)
            button.bind("<Return>", lambda e, fn=action: fn())
            button.bind("<FocusIn>", lambda e: self.draw())
            button.bind("<FocusOut>", lambda e: self.draw())
            self.buttons[key] = button
        root.bind("<space>", self.shortcut)
        root.bind("<Escape>", lambda e: self.expand() if self.expanded else root.destroy())
        root.bind("<F11>", lambda e: self.expand())
        self.tick()

    def shortcut(self, event):
        # Preserve native Space activation when a button has keyboard focus.
        if not isinstance(event.widget, tk.Button):
            self.pulse()

    def expand(self):
        self.expanded = not self.expanded
        self.root.attributes("-fullscreen", self.expanded)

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
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 100:
            return
        c.delete("all")
        on = self.m.active.is_set()
        accent = RED if on else GREEN

        def text(x, y, value, size=15, color=TEXT, bold=False, anchor="w"):
            c.create_text(x, y, text=value, fill=color, anchor=anchor,
                          font=("Segoe UI", -size, "bold" if bold else "normal"))

        def dot(x, y, radius, fill):
            c.create_oval(x-radius, y-radius, x+radius, y+radius, fill=fill, outline="")

        def rule(y):
            c.create_line(20, y, w-20, y, fill=RULE)

        text(20, 32, "Intrusion alert", 25, TEXT, True)
        state = "Test alarm" if self.manual else "Motion detected" if on else "Area clear"
        text(w-20, 32, state, 18, accent, True, "e")
        rule(61)

        # Equal side columns keep the camera on the window centreline.
        side = 190 if self.expanded else min(262, max(190, round(w*.24)))
        bottom = h - (92 if self.expanded else 128)
        cy = (104 + bottom)//2
        width = min(w-2*side, int((bottom-110)*16/9))
        height = round(width*9/16)
        left = (w-width)//2
        top = cy-height//2
        text(20, 85, "Controls", 16, TEXT, True)
        text(left, 85, self.status, 16, TEXT, True)
        text(w-side/2, 85, "Raspberry Pi", 16, TEXT, True, "center")
        titles = {
            "camera": "Stop camera" if self.running else "Start camera",
            "view": "Restore view" if self.expanded else "Larger view",
            "sensitivity": "Sensitivity: " + ["High", "Medium", "Low"][self.sensitivity],
            "test": "Test motion",
            "sound": "Unmute" if self.m.quiet else "Mute",
        }
        gap = min(64, (bottom-110)//5)
        for i, (key, button) in enumerate(self.buttons.items()):
            y = cy - (gap*5)//2 + gap*i + 4
            bh = gap-8
            button.configure(text=titles[key])
            button.place(x=20, y=y, width=side-40, height=bh)
            if self.root.focus_get() == button:
                c.create_rectangle(17, y-3, side-17, y+bh+3, outline="#185bbb", width=2)

        if self.running and self.last is not None:
            if self.photo is None or self.photo.width() != width:
                img = cv.resize(self.frame, (width, height))
                self.photo = tk.PhotoImage(data=cv.imencode(".ppm", img)[1].tobytes(),
                                           format="PPM")
            c.create_image(w//2, cy, image=self.photo)
        else:
            c.create_rectangle(left, top, left+width, top+height,
                               outline=RULE, fill="#f8fafb")
            x = w//2
            c.create_rectangle(x-28, cy-15, x+10, cy+15, outline=DIM, width=3)
            c.create_polygon(x+10, cy-5, x+27, cy-14, x+27, cy+14, x+10, cy+5,
                             outline=DIM, fill="", width=3)
            c.create_line(x-32, cy-26, x+32, cy+26, fill=DIM, width=3)

        # Signal diagram follows the same virtual GPIO state as the event log.
        x = w-side//2
        dy = min(109, (bottom-110)//3)
        wire = RED if on else "#748899"
        c.create_line(x, cy-dy+8, x, cy-36, fill=wire, width=3, arrow="last")
        dot(x, cy-dy-10, 22, "#aebfc9")
        dot(x, cy-dy-10, 18, "#edf4fa")
        dot(x, cy-dy-10, 11, "#d0dfe8")
        text(x+30, cy-dy-10, "PIR", 14, DIM, True)
        c.create_rectangle(x-72, cy-35, x+72, cy+35, fill="#09664f", outline="")
        for dx in (-61, 61):
            for offset in range(-24, 25, 12):
                dot(x+dx, cy+offset, 3, "#f3d17e")
        text(x, cy-13, "GPIO 17  IN", 14, BG, True, "center")
        text(x, cy+13, "GPIO 27  OUT", 14, BG, True, "center")
        y = cy+dy-10
        for dx in (-44, 44):
            c.create_line(x, cy+35, x, cy+44, x+dx, cy+44, x+dx, y-16,
                          fill=wire, width=3)
        dot(x-44, y, 17, "#ffccd2" if on else RULE)
        dot(x-44, y, 11, RED if on else "#91a2b0")
        dot(x+44, y, 17, TEXT)
        dot(x+44, y, 8, RED if on else "#91a2b0")
        for dx, name in [(-44, "LED"), (44, "Buzzer")]:
            text(x+dx, y+29, name+(" on" if on else " off"), 14,
                 RED if on else DIM, True, "center")

        rule(bottom)
        text(20, bottom+20, "Event log", 16, TEXT, True)
        for i, (row, saved) in enumerate(self.rows):
            y = bottom+18+i*(25 if self.expanded else 35)
            high = row[3] == "ON"
            text(side, y, row[0][11:23], 14, DIM)
            text(w*.42, y, "Motion detected" if high else "Area clear",
                 15, RED if high else GREEN, True)
            text(w*.65, y, "Alarm "+row[3].lower(), 14)
            text(w-20, y, "CSV saved" if saved else "CSV write failed",
                 14, DIM if saved else RED, False, "e")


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
