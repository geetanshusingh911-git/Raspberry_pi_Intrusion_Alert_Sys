# Changes by commit

[Project context](context.md) · [Maintenance notes](agent.md) · [Git history](https://github.com/geetanshusingh911-git/Raspberry_pi_Intrusion_Alert_Sys/commits/main/)

## Documentation commit — Add project context, change history and agent handoff

- Added docs/context.md with the classroom walkthrough, software architecture, operating system concepts and limitations.
- Added docs/changes.md to track changes by commit and docs/agent.md for future maintenance.
- Only documentation changed in this commit. Find its ID with git log --diff-filter=A -- docs/changes.md.

## [db7d48d](https://github.com/geetanshusingh911-git/Raspberry_pi_Intrusion_Alert_Sys/commit/db7d48d) — Dashboard redesign

- Replaced the dark background with white and removed instructional filler, empty-log messages and the duplicate exit control.
- Centered the camera between controls and the right-hand Raspberry Pi diagram. Added a larger full-screen view with F11 and Esc support.
- Replaced painted button hit areas with keyboard-focusable Tk buttons, including a visible focus outline and Return activation.
- Kept live alarm state, component labels, motion boxes and the latest three events. Preserved capture, detection, thresholds, GPIO, alarm, logging and shutdown behavior.
- Changed only laptop/dashboard.py. Checked normal and enlarged layouts at 840 × 490, 1100 × 640, 1366 × 768 and 1920 × 1080. Synthetic dashboard, GPIO and Pico checks passed.

## [5940cf2](https://github.com/geetanshusingh911-git/Raspberry_pi_Intrusion_Alert_Sys/commit/5940cf2) — Initial project

- Added the Python monitor, webcam and keyboard inputs, automatic demo, virtual GPIO, threaded alarm and timestamped CSV logging.
- Added the Tk dashboard, camera sensitivity settings, manual test, mute control and live circuit.
- Added the Wokwi Pico program and circuit wiring, both Windows launchers, pinned dependencies and offline wheels.
- Added the README, setup guide, printable report, sample CSV, GPIO tests, dashboard check, Pico test and Git configuration files.
