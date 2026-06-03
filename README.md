# Python CLI Alarm Clock

A feature-rich, high-performance, and visually stunning Command Line Interface (CLI) Alarm Clock application built in Python. It features a real-time terminal dashboard, custom ASCII block fonts, platform-native voice alerts (Text-to-Speech), full-screen flashing visual warnings, and a robust asynchronous keyboard listener.

![CLI Dashboard Screenshot](cli_screenshot.png)

---

## 🛠️ Technology Stack & Architecture

This application is built with zero external C-dependencies to ensure seamless, cross-platform portability on both Windows and macOS:

*   **Language**: Python 3.11+
*   **Terminal Interface**: Custom multi-panel grid layout powered by the [Rich](https://github.com/Textualize/rich) terminal layout engine.
*   **Persistent Storage**: Flat-file JSON database (`alarms.json`) utilizing atomic rename-on-write operations to prevent configuration corruption.
*   **Audio Engines**:
    *   **Windows**: Native system warning alerts via `winsound` coupled with voice synthesis via .NET `System.Speech.Synthesis.SpeechSynthesizer`.
    *   **macOS**: System audio output via native `afplay` command and voice announcements via native `say` subprocesses.
    *   **Linux/Fallback**: Low-level ASCII Terminal Bell (`\a`) output.
*   **Non-Blocking Input Handling**: Dedicated background thread execution using Python's `threading` and platform-specific raw buffer hooks (`msvcrt` on Windows, `tty`/`termios` on Unix) to guarantee 100% keystroke capturing in alternate console screens.

### 📂 Directory Structure

The project uses a modular, package-based python architecture to ensure clean separation of concerns and product readiness:

```text
├── alarm_clock/              # Core Application Package
│   ├── __init__.py           # Package marker & metadata
│   ├── cli.py                # Command-Line Argument Parsing & Handlers
│   ├── manager.py            # Alarm triggers & timezone arithmetic
│   ├── monitor.py            # Terminal Live Dashboard (TUI)
│   ├── sound.py              # Platform-detecting sound and voice player
│   └── storage.py            # Safe JSON serialization and atomic IO
├── libs/                     # Vendorized Third-Party Dependencies (Git-ignored)
├── .gitignore                # Git Exclusions
├── README.md                 # System Documentation & Run instructions
├── main.py                   # Root bootstrap launcher script
└── requirements.txt          # Package dependencies manifest
```

---

## ✨ Features

1.  **Command-Line CRUD Operations**: Quickly add, toggle, delete, and list alarms using simple arguments.
2.  **Diverse Alarm Schedules**:
    *   **One-off Alarms**: Date-specific (`YYYY-MM-DD HH:MM`) or time-specific (`HH:MM`).
    *   **Daily Alarms**: Triggers at the specified time every day.
    *   **Weekly Alarms**: Triggers on specific weekdays (e.g. `Mon,Wed,Fri` at `09:00`).
    *   **Relative Timers**: Triggers after a relative offset (e.g. `+10s` for 10 seconds, `+5m` for 5 minutes).
3.  **Active Monitor Dashboard**:
    *   Large 5-line ASCII digital clock displaying current hours, minutes, and seconds.
    *   Real-time countdown table showing upcoming alarms.
    *   Instant reload: Monitor dynamically syncs with the database file updates within 0.05 seconds of running any CLI command in another tab.
4.  **Premium Alerting**:
    *   **Voice Alerts (TTS)**: System voices speak the name of your alarm (e.g., *"Alarm. Coffee Break."*) out loud through your speakers.
    *   **Visual Flashing**: The entire panel background and borders flash between solid white and red when an alarm triggers.
    *   **Responsive Actions**: Press `'d'` to dismiss, `'s'` to snooze (adds 5 minutes), and `'q'` or `Esc` or `Ctrl+C` to quit.

## 📦 Installation

If you are cloning this repository fresh, you will need to install the dependencies (like the `rich` library) into the local `libs/` folder before running the project:

```powershell
d:
cd d:\Projects\better-project
& "C:\Program Files\LibreOffice\program\python.exe" -m pip install -r requirements.txt --target libs
```

---

## 🚀 How to Run the Project

Commands can be run using your standard Python environment, or using the specific Python executable path configured for your machine:

> [!TIP]
> If your environment has standard python in the path, you can replace `& "C:\Program Files\LibreOffice\program\python.exe"` with simply `python` in the commands below.

### 1. Launch the Active Alarm Monitor Dashboard
Open a terminal tab, navigate to the project directory, and launch the monitor:
```powershell
d:
cd d:\Projects\better-project
& "C:\Program Files\LibreOffice\program\python.exe" main.py monitor
```
*Keep this window open to listen for and display active alarms.*

### 2. Configure Alarms (in another terminal tab)

*   **Add a Relative Alarm (Timer):**
    ```powershell
    & "C:\Program Files\LibreOffice\program\python.exe" main.py add -t +30s -l "Plates Check"
    ```
*   **Add a Daily Alarm:**
    ```powershell
    & "C:\Program Files\LibreOffice\program\python.exe" main.py add -t 07:30 --daily -l "Wake Up"
    ```
*   **Add a Weekly Recurring Alarm:**
    ```powershell
    & "C:\Program Files\LibreOffice\program\python.exe" main.py add -t 09:00 -d Mon,Wed,Fri -l "Standup Meeting"
    ```
*   **List Configured Alarms:**
    ```powershell
    & "C:\Program Files\LibreOffice\program\python.exe" main.py list
    ```
*   **Toggle Alarm Status (ON/OFF) by ID:**
    ```powershell
    & "C:\Program Files\LibreOffice\program\python.exe" main.py toggle <alarm-id> --off
    ```
*   **Delete an Alarm:**
    ```powershell
    & "C:\Program Files\LibreOffice\program\python.exe" main.py delete <alarm-id>
    ```

