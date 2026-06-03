import sys
import os
import time
import subprocess
import threading

def _speak_message(message):
    """Speaks a message using system text-to-speech (TTS) engines."""
    platform = sys.platform
    try:
        if platform.startswith("win"):
            cmd = f"Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{message}')"
            subprocess.Popen(["powershell.exe", "-Command", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif platform.startswith("darwin"):
            subprocess.Popen(["say", message], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def _play_windows_beep(frequency=1500, duration=400):
    try:
        import winsound
        winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except Exception:
        try:
            import winsound
            winsound.Beep(frequency, duration)
        except Exception:
            print("\a", end="", flush=True)

def _play_macos_sound():
    sound_path = "/System/Library/Sounds/Glass.aiff"
    if not os.path.exists(sound_path):
        sound_path = "/System/Library/Sounds/Ping.aiff"
    
    try:
        subprocess.run(["afplay", sound_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        print("\a", end="", flush=True)
        time.sleep(0.5)

def _play_linux_beep():
    try:
        print("\a", end="", flush=True)
        time.sleep(0.5)
    except Exception:
        pass

def voice_announcement_loop(stop_event: threading.Event, label):
    """Speaks the alarm alert periodically in the background."""
    message = f"Alarm. {label}."
    while not stop_event.is_set():
        _speak_message(message)
        for _ in range(60):
            if stop_event.is_set():
                return
            time.sleep(0.1)

def play_alarm_loop(stop_event: threading.Event, label="Alarm"):
    platform = sys.platform
    
    voice_thread = threading.Thread(
        target=voice_announcement_loop, 
        args=(stop_event, label), 
        daemon=True
    )
    voice_thread.start()
    
    while not stop_event.is_set():
        if platform.startswith("win"):
            _play_windows_beep(1500, 300)
            if stop_event.is_set():
                break
            time.sleep(1.2)
        elif platform.startswith("darwin"):
            _play_macos_sound()
            if stop_event.is_set():
                break
            time.sleep(1.0)
        else:
            _play_linux_beep()
            if stop_event.is_set():
                break
            time.sleep(1.0)

class AlarmSoundPlayer:
    def __init__(self):
        self._thread = None
        self._stop_event = threading.Event()

    def start(self, label="Alarm"):
        """Starts the alarm sound loop in a background thread."""
        if self._thread and self._thread.is_alive():
            return
        
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=play_alarm_loop, 
            args=(self._stop_event, label), 
            daemon=True
        )
        self._thread.start()

    def stop(self):
        """Stops the alarm sound loop."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None
