# Agent handoff

Read [context.md](context.md) for the product and [changes.md](changes.md) for the implementation history. This file is the project maintenance guide. No agent service runs inside the application.

## What to preserve

- Keep the dashboard white and uncluttered. Controls belong on the left, the camera on the centerline and the complete Raspberry Pi schematic on the far right. Keep useful status and error feedback. Avoid placeholder copy and redundant controls.
- Preserve keyboard access, visible focus, large click targets, text labels for alarm states and the full-screen toggle. Space triggers a test when no button has focus. With focus, Space or Return activates the button. Esc first leaves full screen and otherwise exits.
- For UI-only requests, edit the presentation pieces of laptop/dashboard.py. The same file also holds detection, camera capture and timing logic. Preserve detect, stream, pulse, toggle, change, mute and tick unless a functional change is requested.
- Keep camera access opt-in. Never commit real event logs, camera captures, credentials or virtual environments. Keep the sample CSV separate from live records.

## File map

| Location | Responsibility |
| --- | --- |
| laptop/dashboard.py | Tk layout, keyboard bindings, drawing, live webcam input and motion processing |
| laptop/intrusion_system.py | Shared Monitor, GPIO Zero, alarm worker, CSV lock, event queue, CLI and cleanup |
| laptop/test_system.py | Mock GPIO, duplicate suppression, shutdown and synthetic frame tests |
| laptop/check_dashboard.py | Hidden Tk integration check with a five-pixel-wide moving bar |
| wokwi/main.py and diagram.json | Independent Pico firmware and simulated wiring |
| wokwi/test_pico.py | Desktop test with stand-in pins, PWM and clock |
| SHOW_CIRCUIT.bat and RUN_WINDOWS.bat | Dashboard and terminal launchers |
| requirements.txt and laptop/wheels/ | Python packages and offline Windows x64 Python 3.12 installation |
| README.md, START_HERE.txt and Project_Report.html | Setup, demonstration and viva material |

## Before handing off changes

Run these commands from the repository root using an environment with the dependencies installed. The Tk test needs a graphical desktop. These checks do not open a webcam.

~~~sh
python laptop/test_system.py
python laptop/check_dashboard.py
python wokwi/test_pico.py
git diff --check
git status --short
~~~

At 1100 × 640 the existing dashboard check expects a 576-pixel-wide camera image. Keep the aspect ratio at 16:9. Verify that the smallest supported window, 840 × 490, still shows every control and component. Check the keyboard focus order, manual alarm, clear transition, mute and restore view. Report live hardware checks separately from synthetic tests.

When recording a change, include its scope, relevant checks and commit ID in changes.md. Keep unrelated work out of the commit and preserve user edits.
