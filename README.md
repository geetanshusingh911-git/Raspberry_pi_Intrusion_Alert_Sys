# Raspberry Pi Intrusion Alert System

**Operating Systems · CCA Project 15**

Move a pen or hand in front of a webcam and watch the virtual Raspberry Pi circuit respond. The dashboard draws boxes around motion, lights the alarm indicator, sounds a buzzer and records each change with a timestamp. You can also demonstrate the system without a camera or physical hardware.

## Run the classroom demo

1. [Download the project ZIP](https://github.com/geetanshusingh911-git/Raspberry_pi_Intrusion_Alert_Sys/archive/refs/heads/main.zip) and extract it to a writable folder.
2. On Windows, install 64-bit Python 3.12 with Tk and pip. Make sure the **python** command is on PATH.
3. Double-click **SHOW_CIRCUIT.bat**. The launcher creates an isolated Python environment on first use. The included packages support offline installation on Windows x64 with Python 3.12.
4. Press **Space** to test the circuit for two seconds. Select **Start camera** and wait for calibration.
5. Move a contrasting pen against a plain background. Keep it still for 1.5 seconds to see the alarm clear. Repeat with a hand.
6. Press **Esc** to exit. Open [the laptop folder](laptop/) and inspect the newly created **intrusion_log.csv**.

High sensitivity works best for small movements. If the background triggers alarms, switch to Medium or Low. **Mute** silences the computer while keeping the virtual alarm visible.

## How the live circuit works

~~~mermaid
flowchart LR
    A[Webcam] --> B[OpenCV frame difference]
    B --> C[Virtual PIR on GPIO 17]
    D[Manual test] --> C
    C --> E[GPIO Zero callbacks]
    E --> F[GPIO 27 buzzer and LED indicator]
    E --> G[Timestamped CSV]
~~~

OpenCV compares consecutive grayscale frames. The dashboard uses contour area thresholds of 160, 850 or 3,000 pixels. It detects movement without identifying objects or people. Lighting changes and camera shake can also trigger alerts.

GPIO Zero samples the mock input at 50 Hz. A threading event wakes the alarm worker. A lock protects state changes and CSV writes within one process. Closing the app stops the worker and releases the simulated pins.

Camera frames stay in memory. The CSV contains timestamps, events, GPIO input and buzzer state. Manual tests and camera events share the same format. Run one instance at a time and close spreadsheet editors while logging.

| Example time | Event | Input | Buzzer |
| --- | --- | --- | --- |
| 13:49:22.300 | INTRUSION_DETECTED | GPIO 17 | ON |
| 13:49:23.291 | AREA_CLEAR | GPIO 17 | OFF |

[Full sample log](laptop/sample_run.csv) · [Setup and troubleshooting](START_HERE.txt) · [Printable report and viva notes](Project_Report.html) (open the downloaded HTML locally)

## Other ways to run

**RUN_WINDOWS.bat** offers keyboard, automatic and webcam modes in a terminal. For manual installation, run the following from the project root with Python 3.12 and Tk installed.

~~~powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python laptop/dashboard.py
~~~

On Linux or macOS use python3 to create the environment and .venv/bin/python for the remaining commands. Sound outside Windows depends on terminal bell support.

## Wokwi circuit

Open a [MicroPython Pico project](https://wokwi.com/projects/new/micropython-pi-pico). Replace the contents of main.py and diagram.json with [the Pico program](wokwi/main.py) and [the wiring file](wokwi/diagram.json). Start the simulation and click the PIR sensor, then **Simulate Motion**.

| Component | Pico connection |
| --- | --- |
| PIR signal | GP16, rising and falling interrupts |
| Red LED | GP14 through 330 Ω |
| Piezo buzzer | GP15, 1,200 Hz PWM |

This independent simulation uses Wokwi's PIR control. The webcam drives the laptop dashboard only. The Pico prints events to the serial monitor and writes a CSV on its simulated filesystem. Copy the output before restarting because the simulator may reset storage and its clock may be unset.

## Verification

Run these scripts from the project root with the project environment activated.

~~~sh
python laptop/test_system.py
python laptop/check_dashboard.py
python wokwi/test_pico.py
~~~

The tests cover GPIO transitions, shutdown during motion, synthetic camera frames, a thin moving shape, automatic clearing and Pico logic with stand-in pins. The dashboard check needs a desktop session. No camera is opened during these checks. Verify speaker volume, camera access and Wokwi separately before presenting.

This is an educational simulation. The bundled wheels retain their third-party license information.
