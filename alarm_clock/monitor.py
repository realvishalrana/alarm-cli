import sys
import os
import time
import datetime
import threading

from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.align import Align
from rich.console import Console

from .sound import AlarmSoundPlayer
from .manager import AlarmManager

# Raw mode key handling imports
if sys.platform != "win32":
    import select
    import tty
    import termios

# Custom ASCII digit fonts for a beautiful digital clock (5 lines high)
ASCII_DIGITS = {
    '0': [" ▄████▄ ", "██  ▀███", "██   ███", "██▄ ▄███", " ▀████▀ "],
    '1': [" ▄███▄  ", "   ███  ", "   ███  ", "   ███  ", " ▄█████▄"],
    '2': [" ▄████▄ ", "██▀  ▀██", "   ▄▄██▀", " ▄██▀   ", "████████"],
    '3': [" ▄████▄ ", "▀▀  ▀███", " ▄████▀ ", "▀▀  ▀███", " ▀████▀ "],
    '4': [" ▄██▄██ ", "███ ▄██ ", "████████", "    ███ ", "    ███ "],
    '5': ["████████", "██▄▄▄▄  ", " ▀▀▀███▄", "▄   ████", " ▀████▀ "],
    '6': [" ▄████▄ ", "██▀     ", "██████▄ ", "██▀  ███", " ▀████▀ "],
    '7': ["████████", "   ▄██▀ ", "  ▄██▀  ", " ▄██▀   ", "▄██▀    "],
    '8': [" ▄████▄ ", "██▀  ███", " ▀████▀ ", "██▀  ███", " ▀████▀ "],
    '9': [" ▄████▄ ", "██▀  ███", " ▀████▀▄", "     ███", " ▀████▀ "]
}
ASCII_COLON = ["   ", " ▄ ", "   ", " ▄ ", "   "]
ASCII_SPACE = ["  ", "  ", "  ", "  ", "  "]

def make_ascii_time(time_str):
    """Converts 'HH:MM:SS' string into stylized ASCII large digits."""
    lines = ["", "", "", "", ""]
    for i, char in enumerate(time_str):
        if char == ":":
            glyph = ASCII_COLON
        elif char in ASCII_DIGITS:
            glyph = ASCII_DIGITS[char]
        else:
            glyph = ASCII_SPACE
            
        for r in range(5):
            lines[r] += glyph[r] + " "
    return "\n".join(lines)


class RawTerminal:
    """Context manager to toggle terminal raw mode for non-blocking key input on Unix."""
    def __enter__(self):
        self.old_settings = None
        if sys.platform != "win32":
            try:
                self.fd = sys.stdin.fileno()
                self.old_settings = termios.tcgetattr(self.fd)
                tty.setcbreak(self.fd)
            except Exception:
                pass
        return self

    def __exit__(self, type, value, traceback):
        if self.old_settings and sys.platform != "win32":
            try:
                termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old_settings)
            except Exception:
                pass


class KeyboardListener:
    """Threaded keyboard listener for 100% reliable non-blocking input on all consoles."""
    def __init__(self):
        self.last_key = None
        self._thread = None
        self._stop_event = threading.Event()

    def _read_loop(self):
        while not self._stop_event.is_set():
            try:
                if sys.platform == "win32":
                    import msvcrt
                    ch = msvcrt.getch()
                    if ch in (b'\x00', b'\xe0'):
                        msvcrt.getch()
                        continue
                    self.last_key = ch.decode('utf-8', errors='ignore').lower()
                else:
                    ch = sys.stdin.read(1)
                    self.last_key = ch.lower()
            except Exception:
                time.sleep(0.1)

    def start(self):
        self.last_key = None
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def get_key(self):
        key = self.last_key
        self.last_key = None
        return key


def generate_layout(manager: AlarmManager, ringing_alarms, flash_state, current_time_str, date_str):
    """Generates the Rich grid layout for the monitor dashboard."""
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body", ratio=1),
        Layout(name="footer", size=3)
    )

    # Header Panel
    layout["header"].update(Panel(
        Align.center("[bold cyan]⏰ PY-CLI ALARM CLOCK DASHBOARD ⏰[/bold cyan]"),
        border_style="cyan"
    ))

    # Footer / Instructions Panel
    if ringing_alarms:
        footer_style_name = "bold white on red" if flash_state else "bold red on white"
        footer_text = "🚨 ALARM ACTIVE! 🚨 Press 'd' to Dismiss or 's' to Snooze (5m)."
        footer_panel = Panel(
            Align.center(footer_text),
            style=footer_style_name,
            border_style="white"
        )
    else:
        footer_panel = Panel(
            Align.center("Controls: Press [bold yellow]q[/bold yellow] to Exit Monitor. Configure alarms in another terminal tab using python main.py."),
            border_style="dim cyan"
        )
        
    layout["footer"].update(footer_panel)

    # Body Split: Clock and Alarms List
    layout["body"].split_row(
        Layout(name="clock_area", ratio=1),
        Layout(name="alarms_area", ratio=1)
    )

    # Make ASCII clock representation
    ascii_clock_str = make_ascii_time(current_time_str)

    if ringing_alarms:
        # Visual flashing state
        bg_style = "bold white on red" if flash_state else "bold red on white"
        alarm_names = ", ".join([f"'{a.label}'" for a in ringing_alarms])
        
        clock_panel = Panel(
            Align.center(
                f"\n🔔 ALARM TRIGGERED 🔔\n\n"
                f"{alarm_names}\n\n"
                f"Time: {current_time_str}",
                vertical="middle"
            ),
            title="Triggered!",
            style=bg_style,
            border_style="white"
        )
    else:
        clock_panel = Panel(
            Align.center(
                f"[bold green]{date_str}[/bold green]\n\n"
                f"[bold cyan]{ascii_clock_str}[/bold cyan]\n",
                vertical="middle"
            ),
            title="Current Time",
            border_style="green"
        )

    layout["clock_area"].update(clock_panel)

    # Alarms Table Panel
    table = Table(expand=True)
    table.add_column("Label", style="bold white")
    table.add_column("Type", style="cyan")
    table.add_column("Schedule/Time", style="green")
    table.add_column("Next Ring", style="magenta")

    upcoming = manager.get_upcoming_alarms()
    now = datetime.datetime.now()

    for alarm, trigger_time in upcoming:
        diff = trigger_time - now
        total_seconds = int(diff.total_seconds())
        if total_seconds < 0:
            time_remaining = "Ringing..."
        else:
            h = total_seconds // 3600
            m = (total_seconds % 3600) // 60
            s = total_seconds % 60
            parts = []
            if h: parts.append(f"{h}h")
            if m: parts.append(f"{m}m")
            parts.append(f"{s}s")
            time_remaining = f"in {' '.join(parts)}"

        schedule_str = alarm.time_str
        if alarm.alarm_type == "weekly" and alarm.days:
            schedule_str += f" ({','.join(alarm.days)})"

        table.add_row(alarm.label, alarm.alarm_type, schedule_str, f"{trigger_time.strftime('%H:%M:%S')} ({time_remaining})")

    if not upcoming:
        layout["alarms_area"].update(Panel(
            Align.center("\n\n[dim yellow]No upcoming active alarms.[/dim yellow]", vertical="middle"),
            title="Alarms Queue",
            border_style="yellow"
        ))
    else:
        layout["alarms_area"].update(Panel(
            table,
            title="Upcoming Alarms",
            border_style="yellow"
        ))

    return layout


def run_monitor(manager: AlarmManager):
    console = Console()
    sound_player = AlarmSoundPlayer()
    ringing_alarms = []
    
    listener = KeyboardListener()
    listener.start()
    
    last_triggered_minutes = {}

    filepath = manager.filepath or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "alarms.json")
    last_mtime = 0
    try:
        if os.path.exists(filepath):
            last_mtime = os.path.getmtime(filepath)
    except Exception:
        pass

    console.clear()
    
    with RawTerminal():
        with Live(screen=True, auto_refresh=False) as live:
            flash_state = False
            last_flash_toggle = time.time()
            
            while True:
                now = datetime.datetime.now()
                current_time_str = now.strftime("%H:%M:%S")
                date_str = now.strftime("%A, %B %d, %Y")
                current_minute_key = (now.year, now.month, now.day, now.hour, now.minute)

                upcoming = manager.get_upcoming_alarms()
                for alarm, trigger_time in upcoming:
                    is_time = now >= trigger_time
                    already_triggered = last_triggered_minutes.get(alarm.id) == current_minute_key
                    
                    if is_time and not already_triggered:
                        if alarm not in ringing_alarms:
                            ringing_alarms.append(alarm)
                            last_triggered_minutes[alarm.id] = current_minute_key

                if ringing_alarms:
                    sound_player.start(label=ringing_alarms[0].label)
                    if time.time() - last_flash_toggle >= 0.5:
                        flash_state = not flash_state
                        last_flash_toggle = time.time()
                else:
                    sound_player.stop()

                layout = generate_layout(manager, ringing_alarms, flash_state, current_time_str, date_str)
                live.update(layout, refresh=True)

                key = listener.get_key()
                if key in ['q', '\x03', '\x1b']:
                    break
                elif key == 'd' and ringing_alarms:
                    for a in ringing_alarms:
                        manager.dismiss_alarm(a.id)
                    ringing_alarms.clear()
                    sound_player.stop()
                    manager.load()
                elif key == 's' and ringing_alarms:
                    for a in ringing_alarms:
                        manager.snooze_alarm(a.id, snooze_minutes=5)
                    ringing_alarms.clear()
                    sound_player.stop()
                    manager.load()

                time.sleep(0.05)
                
                try:
                    if os.path.exists(filepath):
                        mtime = os.path.getmtime(filepath)
                        if mtime != last_mtime:
                            manager.load()
                            last_mtime = mtime
                except Exception:
                    pass

    listener.stop()
    sound_player.stop()
    console.clear()
    console.print("[bold green]Monitor exited. Have a great day![/bold green]")
