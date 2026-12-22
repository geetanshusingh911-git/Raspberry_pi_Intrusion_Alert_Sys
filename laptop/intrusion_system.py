import argparse
import queue
import csv
import signal
import threading
import time
from datetime import datetime
from pathlib import Path

from gpiozero import MotionSensor, Buzzer
from gpiozero.pins.mock import MockFactory

LOG = Path(__file__).with_name("intrusion_log.csv")


class Monitor:
    def __init__(self, path=LOG, quiet=False):
        self.path = path
        self.events = queue.SimpleQueue()
        self.quiet = quiet
        self.lock = threading.Lock()
        self.active = threading.Event()
        self.stop = threading.Event()
        self.factory = MockFactory()
        self.buzzer = Buzzer(27, pin_factory=self.factory)
        self.sensor = MotionSensor(17, queue_len=1, sample_rate=50,
                                   pin_factory=self.factory)
        self.pin = self.factory.pin(17)
        self.pin.drive_low()
        self.sensor.motion_detected  # wait for initial low sample
        self.sensor.when_motion = self.detect
        self.sensor.when_no_motion = self.clear
        self.worker = threading.Thread(target=self.sound, name="alarm")
        self.worker.start()

    def detect(self):
        self.transition(True)

    def clear(self):
        self.transition(False)

    def transition(self, high):
        with self.lock:
            if high == self.active.is_set() or (high and self.stop.is_set()):
                return
            stamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
            self.buzzer.value = high
            if high:
                self.active.set()
            else:
                self.active.clear()
            row = [stamp, "INTRUSION_DETECTED" if high else "AREA_CLEAR",
                   "GPIO 17", "ON" if high else "OFF"]
            print(*row, flush=True)
            try:
                with self.path.open("a", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file)
                    if file.tell() == 0:
                        writer.writerow(["Timestamp", "Event", "GPIO_Pin", "Buzzer_State"])
                    writer.writerow(row)
            except OSError as error:
                print("CSV unavailable:", error, flush=True)
                self.events.put((row, False))
            else:
                self.events.put((row, True))

    def sound(self):
        while True:
            self.active.wait()
            if self.stop.is_set():
                return
            if not self.quiet:
                try:
                    import winsound
                    winsound.Beep(1100, 180)
                except (ImportError, RuntimeError):
                    print("\a", end="", flush=True)
            self.stop.wait(0.35)

    def close(self):
        self.stop.set()
        self.pin.drive_low()
        self.sensor.close()
        self.clear()
        self.active.set()  # wake the sleeper for shutdown
        self.worker.join()
        self.active.clear()
        self.buzzer.close()
        self.factory.close()


def gray(cv, frame):
    small = cv.resize(frame, (640, 360))
    return cv.GaussianBlur(cv.cvtColor(small, cv.COLOR_BGR2GRAY), (15, 15), 0)


def moved(cv, before, after):
    mask = cv.threshold(cv.absdiff(before, after), 25, 255, cv.THRESH_BINARY)[1]
    contours = cv.findContours(cv.dilate(mask, None, iterations=2),
                               cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
    return any(cv.contourArea(c) > 4000 for c in contours)


def camera(m):
    try:
        import cv2 as cv
    except (ImportError, OSError):
        return False
    cap = None
    try:
        cap = cv.VideoCapture(0)
        previous = None
        until = 0
        while not m.stop.is_set():
            ok, frame = cap.read()
            if not ok:
                return False
            current = gray(cv, frame)
            if previous is not None and moved(cv, previous, current):
                until = time.monotonic() + 1.5
            previous = current
            high = time.monotonic() < until
            m.pin.drive_high() if high else m.pin.drive_low()
            cv.putText(frame, "INTRUSION" if high else "Monitoring", (16, 38),
                       cv.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255) if high else (0, 220, 80), 2)
            cv.imshow("PIR simulator - Q to exit", frame)
            if cv.waitKey(30) & 255 in (27, 81, 113):
                return True
        return True
    except cv.error as error:
        print(error)
        return False
    finally:
        m.pin.drive_low()
        if cap is not None:
            cap.release()
        try:
            cv.destroyAllWindows()
        except cv.error:
            pass


def burst(m, seconds):
    m.pin.drive_high()
    m.stop.wait(seconds)
    m.pin.drive_low()
    m.stop.wait(0.2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["keyboard", "camera", "demo"],
                        default="keyboard", nargs="?")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    m = Monitor(quiet=args.quiet)
    def interrupt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGINT, interrupt)
    try:
        print("Monitoring | CSV:", LOG)
        if args.mode == "demo":
            for _ in range(2):
                burst(m, 1)
            return
        if args.mode == "camera":
            if camera(m):
                return
            print("Camera unavailable. Switching to keyboard.")
            time.sleep(0.2)
        while True:
            cmd = input("Enter = motion for 2 s  |  q + Enter = quit > ").strip().lower()
            if cmd == "q":
                break
            if not cmd:
                burst(m, 2)
    except (KeyboardInterrupt, EOFError):
        print("\nStopping")
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        m.close()
        print("Alarm off. GPIO released.")


if __name__ == "__main__":
    main()
