from machine import Pin, PWM
import time
import os

pir = Pin(16, Pin.IN, Pin.PULL_DOWN)
led = Pin(14, Pin.OUT, value=0)
tone = PWM(Pin(15))
tone.duty_u16(0)
tone.freq(1200)
path = "intrusion_log.csv"
changed = False


def edge(pin):
    global changed
    changed = True


def record(high):
    t = time.localtime()
    stamp = "%04d-%02d-%02d %02d:%02d:%02d" % t[:6]
    event = "INTRUSION_DETECTED" if high else "AREA_CLEAR"
    row = "%s,%d,%s,GP16,%s" % (stamp, time.ticks_ms(), event,
                                "ON" if high else "OFF")
    print(row)
    try:
        new = path not in os.listdir()
        with open(path, "a") as f:
            if new:
                f.write("PicoClock,Ticks_ms,Event,Pin,Alarm\n")
            f.write(row + "\n")
    except OSError as e:
        print("CSV unavailable:", e)


pir.irq(handler=edge, trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING)
changed = True
active = False
print("ARMED | Select PIR and click Simulate Motion")
try:
    while True:
        if changed:
            changed = False
            high = bool(pir.value())
            if high != active:
                active = high
                led.value(high)
                tone.duty_u16(32768 if high else 0)
                record(high)
        time.sleep_ms(10)
finally:
    pir.irq(handler=None)
    led.off()
    tone.duty_u16(0)
    tone.deinit()
