# Project context

[Setup](../README.md) · [Commit history](changes.md) · [Maintenance notes](agent.md)

## Purpose

Operating Systems CCA project 15 demonstrates a Raspberry Pi intrusion alert system. The assignment calls for a motion sensor, an immediate alarm and a timestamped event record. The classroom setup uses software simulations so a student can demonstrate each step without buying a Pi or sensor.

## Classroom walkthrough

On Windows x64 with Python 3.12, extract the project and open **SHOW_CIRCUIT.bat**. The first run creates laptop/.venv and installs the bundled wheels. On other platforms see the README.

1. Show the inactive LED and buzzer on the right. Click **Test motion** to simulate a two-second pulse. The event log shows the alert and the return to clear.
2. Click **Start camera**. Allow 1.3 seconds for calibration. Choose **Larger view** or press F11 for full screen. The controls remain on the left and the camera stays centered.
3. Move a contrasting pen close to the camera against a plain background. Red boxes mark changed regions. Try a hand next. High sensitivity detects smaller changes. Cycle to Medium or Low to reduce noise.
4. Hold still for 1.5 seconds. The indicator and buzzer turn off. Mute affects computer audio only. Restore the normal view with Esc or **Restore view**.
5. Stop the camera and close the window. Open laptop/intrusion_log.csv. Run only one instance at a time and close any spreadsheet editor that locks the file.

## Signal path and OS concepts

| Stage | Implementation |
| --- | --- |
| Camera input | A worker reads camera 0, mirrors the image and supplies the most recent 640 × 360 frame. The Tk event loop checks for updates every 40 ms. |
| Motion | OpenCV applies a 5 × 5 Gaussian blur to grayscale frames, compares adjacent frames, thresholds differences above 24 and dilates the mask twice. Contour area thresholds are 160, 850 and 3,000 pixels. |
| Virtual GPIO | Camera or manual input drives MockFactory GPIO 17. MotionSensor samples at 50 Hz. State transitions call detect or clear. |
| Alarm | The callback switches GPIO 27. A threading.Event wakes the sound worker. The diagram mirrors the alarm state. |
| Critical section | A lock serializes state changes and CSV appends within the process. A queue passes event rows and write status to the dashboard. |
| Shutdown | The dashboard signals capture to stop and closes the monitor. The terminal handles Ctrl+C. Cleanup clears the alarm, joins the alarm worker and closes the GPIO devices. |

The CSV records local time with UTC offset, event, GPIO input and buzzer state. Camera frames stay in memory. Tests and camera events use the same CSV format. The dashboard shows the three newest events. See [sample output](../laptop/sample_run.csv).

## Other demonstrations

**RUN_WINDOWS.bat** provides keyboard, automatic and terminal camera modes. The terminal camera uses its own larger contour threshold of 4,000 pixels. The automatic run generates two one-second bursts.

The [Wokwi project](../wokwi/) runs independently. Its PIR connects to GP16, its red LED to GP14 through 330 Ω and its buzzer to GP15. The rising and falling edge interrupt sets a flag. The main loop checks it every 10 ms, drives the LED and 1,200 Hz PWM tone, and records changes to serial output and the Pico CSV. The simulated clock and storage may reset. The webcam drives only the desktop diagram.

## Limits and evidence

The system detects image changes. It cannot distinguish a person from a pen, judge intent or guarantee detection of every movement. Lighting changes and camera shake can trigger alerts. Automated checks use synthetic frames and stand-in hardware. Check the actual webcam, audio and Wokwi simulation before presenting. See the [printable report](../Project_Report.html) for results and viva questions.
