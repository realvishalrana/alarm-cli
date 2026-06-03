import sys
import os
import datetime
import argparse

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .manager import AlarmManager, WEEKDAYS

console = Console()
manager = AlarmManager()

def parse_relative_time(time_str):
    if not time_str.startswith("+"):
        return None
    
    val_str = time_str[1:]
    if not val_str:
        return None
    
    unit = val_str[-1].lower()
    num_part = val_str[:-1]
    
    if not num_part.isdigit():
        return None
    
    val = int(num_part)
    if unit == "s":
        return val
    elif unit == "m":
        return val * 60
    elif unit == "h":
        return val * 3600
    
    return None

def handle_add(args):
    time_val = args.time.strip()
    label = args.label or "Alarm"
    days = None
    relative_duration = parse_relative_time(time_val)

    if relative_duration is not None:
        alarm_type = "relative"
        time_str = f"+{relative_duration}s"
    else:
        if args.days:
            alarm_type = "weekly"
            days = [d.strip().capitalize()[:3] for d in args.days.split(",")]
            for d in days:
                if d not in WEEKDAYS:
                    console.print(f"[bold red]Error:[/bold red] Invalid weekday '{d}'. Use Mon, Tue, Wed, Thu, Fri, Sat, Sun.")
                    return
        else:
            parts = time_val.split(" ")
            if len(parts) == 2:
                alarm_type = "one-off"
            else:
                alarm_type = "daily" if args.daily else "one-off"

        time_str = time_val

    from .manager import Alarm
    test_alarm = Alarm(alarm_type=alarm_type, time_str=time_str, days=days, relative_duration_seconds=relative_duration or 0)
    if not test_alarm.get_next_trigger_time():
        console.print("[bold red]Error:[/bold red] Invalid time format. Examples: '07:30', '2026-06-04 07:30', '+10m', '+30s'.")
        return

    alarm = manager.add_alarm(
        alarm_type=alarm_type,
        time_str=time_str,
        label=label,
        days=days,
        relative_duration_seconds=relative_duration or 0
    )
    
    next_trigger = alarm.get_next_trigger_time()
    next_str = next_trigger.strftime("%Y-%m-%d %H:%M:%S") if next_trigger else "Never"
    
    days_str = f" ({', '.join(alarm.days)})" if alarm.days else ""
    console.print(Panel(
        f"[bold green]Alarm added successfully![/bold green]\n"
        f"ID: [yellow]{alarm.id}[/yellow]\n"
        f"Label: {alarm.label}\n"
        f"Type: [cyan]{alarm.alarm_type}[/cyan]\n"
        f"Time: {alarm.time_str}{days_str}\n"
        f"Next Ring: [magenta]{next_str}[/magenta]",
        title="Alarm Created",
        expand=False
    ))

def handle_list(args):
    if not manager.alarms:
        console.print("[yellow]No alarms configured. Add one with 'add' command.[/yellow]")
        return

    table = Table(title="Configure Alarms")
    table.add_column("ID", style="yellow")
    table.add_column("Label", style="bold white")
    table.add_column("Type", style="cyan")
    table.add_column("Time/Schedule", style="green")
    table.add_column("Enabled", style="bold")
    table.add_column("Next Trigger Time", style="magenta")

    now = datetime.datetime.now()
    for a in manager.alarms:
        status_str = "[green]ON[/green]" if a.enabled else "[red]OFF[/red]"
        
        schedule_str = a.time_str
        if a.alarm_type == "weekly" and a.days:
            schedule_str += f" ({', '.join(a.days)})"
        elif a.alarm_type == "relative":
            rem = a.relative_duration_seconds
            h = rem // 3600
            m = (rem % 3600) // 60
            s = rem % 60
            parts = []
            if h: parts.append(f"{h}h")
            if m: parts.append(f"{m}m")
            if s: parts.append(f"{s}s")
            schedule_str = f"Relative (+{'/'.join(parts)})"

        next_trig = a.get_next_trigger_time(now)
        next_str = next_trig.strftime("%Y-%m-%d %H:%M:%S") if next_trig else "-"
        
        table.add_row(a.id, a.label, a.alarm_type, schedule_str, status_str, next_str)

    console.print(table)

def handle_delete(args):
    if manager.delete_alarm(args.id):
        console.print(f"[bold green]Success:[/bold green] Deleted alarm with ID [yellow]{args.id}[/yellow].")
    else:
        console.print(f"[bold red]Error:[/bold red] Alarm with ID [yellow]{args.id}[/yellow] not found.", err=True)

def handle_toggle(args):
    target_state = None
    if args.on:
        target_state = True
    elif args.off:
        target_state = False

    found = False
    for a in manager.alarms:
        if a.id == args.id:
            found = True
            new_state = target_state if target_state is not None else not a.enabled
            manager.toggle_alarm(a.id, new_state)
            state_str = "[green]ON[/green]" if new_state else "[red]OFF[/red]"
            console.print(f"Alarm [yellow]{args.id}[/yellow] is now {state_str}.")
            break
            
    if not found:
        console.print(f"[bold red]Error:[/bold red] Alarm with ID [yellow]{args.id}[/yellow] not found.", err=True)

def handle_monitor(args):
    from .monitor import run_monitor
    run_monitor(manager)

def main():
    parser = argparse.ArgumentParser(
        description="Python CLI Alarm Clock - A feature-rich, beautiful CLI alarm tool."
    )
    subparsers = parser.add_subparsers(dest="command", help="Subcommands")

    add_parser = subparsers.add_parser("add", help="Add a new alarm")
    add_parser.add_argument("-t", "--time", required=True, help="Time format: 'HH:MM', 'YYYY-MM-DD HH:MM', or relative '+10s', '+5m', '+2h'")
    add_parser.add_argument("-l", "--label", help="Custom label/description for the alarm")
    add_parser.add_argument("-d", "--days", help="Comma-separated weekdays for weekly alarms (e.g. 'Mon,Wed,Fri')")
    add_parser.add_argument("--daily", action="store_true", help="Set alarm to trigger daily")
    
    subparsers.add_parser("list", help="List all configured alarms")
    subparsers.add_parser("show", help="List all configured alarms (alias for list)")

    del_parser = subparsers.add_parser("delete", help="Delete an alarm by ID")
    del_parser.add_argument("id", help="The 8-character alarm ID to delete")

    toggle_parser = subparsers.add_parser("toggle", help="Enable or disable an alarm by ID")
    toggle_parser.add_argument("id", help="The 8-character alarm ID to toggle")
    toggle_group = toggle_parser.add_mutually_exclusive_group()
    toggle_group.add_argument("--on", action="store_true", help="Force alarm ON")
    toggle_group.add_argument("--off", action="store_true", help="Force alarm OFF")

    subparsers.add_parser("monitor", help="Start the alarm clock monitor dashboard")

    if len(sys.argv) == 1:
        args = parser.parse_args(["monitor"])
    else:
        args = parser.parse_args()

    if args.command == "add":
        handle_add(args)
    elif args.command in ["list", "show"]:
        handle_list(args)
    elif args.command == "delete":
        handle_delete(args)
    elif args.command == "toggle":
        handle_toggle(args)
    elif args.command == "monitor":
        handle_monitor(args)
    else:
        parser.print_help()
