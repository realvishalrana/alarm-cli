import datetime
import uuid
from .storage import load_alarms_data, save_alarms_data

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

class Alarm:
    def __init__(self, id=None, label="Alarm", alarm_type="one-off", time_str="", days=None, 
                 enabled=True, snooze_count=0, snoozed_until=None, created_at=None,
                 relative_duration_seconds=0):
        self.id = id or str(uuid.uuid4())[:8]
        self.label = label
        self.alarm_type = alarm_type  # 'one-off', 'daily', 'weekly', 'relative'
        self.time_str = time_str      # 'HH:MM' or 'YYYY-MM-DD HH:MM'
        self.days = days or []        # e.g. ['Mon', 'Wed', 'Fri']
        self.enabled = enabled
        self.snooze_count = snooze_count
        
        self.snoozed_until = self._parse_iso(snoozed_until)
        self.created_at = self._parse_iso(created_at) or datetime.datetime.now()
        self.relative_duration_seconds = relative_duration_seconds

    def _parse_iso(self, dt_str):
        if not dt_str:
            return None
        if isinstance(dt_str, datetime.datetime):
            return dt_str
        try:
            return datetime.datetime.fromisoformat(dt_str)
        except ValueError:
            return None

    def to_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "alarm_type": self.alarm_type,
            "time_str": self.time_str,
            "days": self.days,
            "enabled": self.enabled,
            "snooze_count": self.snooze_count,
            "snoozed_until": self.snoozed_until.isoformat() if self.snoozed_until else None,
            "created_at": self.created_at.isoformat(),
            "relative_duration_seconds": self.relative_duration_seconds
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data.get("id"),
            label=data.get("label", "Alarm"),
            alarm_type=data.get("alarm_type", "one-off"),
            time_str=data.get("time_str", ""),
            days=data.get("days", []),
            enabled=data.get("enabled", True),
            snooze_count=data.get("snooze_count", 0),
            snoozed_until=data.get("snoozed_until"),
            created_at=data.get("created_at"),
            relative_duration_seconds=data.get("relative_duration_seconds", 0)
        )

    def get_next_trigger_time(self, base_time=None):
        if not self.enabled:
            return None

        base_time = base_time or datetime.datetime.now()

        if self.snoozed_until:
            if self.snoozed_until >= base_time:
                return self.snoozed_until

        if self.alarm_type == "relative":
            trigger = self.created_at + datetime.timedelta(seconds=self.relative_duration_seconds)
            if trigger >= base_time or (base_time - trigger <= datetime.timedelta(seconds=10)):
                return trigger
            return None

        try:
            parts = self.time_str.split(" ")
            if len(parts) == 2:
                dt = datetime.datetime.strptime(self.time_str, "%Y-%m-%d %H:%M")
                if dt >= base_time or (base_time - dt <= datetime.timedelta(seconds=10)):
                    return dt
                return None
            elif len(parts) == 1:
                hour_str, min_str = self.time_str.split(":")
                hour, minute = int(hour_str), int(min_str)
            else:
                return None
        except Exception:
            return None

        if self.alarm_type == "one-off":
            dt = base_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if base_time - dt > datetime.timedelta(seconds=10):
                dt += datetime.timedelta(days=1)
            return dt

        elif self.alarm_type == "daily":
            dt = base_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if base_time - dt > datetime.timedelta(seconds=10):
                dt += datetime.timedelta(days=1)
            return dt

        elif self.alarm_type == "weekly":
            if not self.days:
                return None
            
            day_indices = []
            for d in self.days:
                cleaned = d.strip().capitalize()[:3]
                if cleaned in WEEKDAYS:
                    day_indices.append(WEEKDAYS.index(cleaned))
            
            if not day_indices:
                return None

            candidates = []
            for target_weekday in day_indices:
                diff = (target_weekday - base_time.weekday()) % 7
                candidate_date = base_time + datetime.timedelta(days=diff)
                candidate_dt = candidate_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
                
                if diff == 0 and (base_time - candidate_dt > datetime.timedelta(seconds=10)):
                    candidate_dt += datetime.timedelta(days=7)
                candidates.append(candidate_dt)
            
            return min(candidates)

        return None


class AlarmManager:
    def __init__(self, filepath=None):
        self.filepath = filepath
        self.alarms = []
        self.load()

    def load(self):
        data = load_alarms_data(self.filepath) if self.filepath else load_alarms_data()
        self.alarms = [Alarm.from_dict(d) for d in data]

    def save(self):
        data = [a.to_dict() for a in self.alarms]
        if self.filepath:
            save_alarms_data(data, self.filepath)
        else:
            save_alarms_data(data)

    def add_alarm(self, alarm_type, time_str, label="Alarm", days=None, relative_duration_seconds=0):
        alarm = Alarm(
            label=label,
            alarm_type=alarm_type,
            time_str=time_str,
            days=days,
            relative_duration_seconds=relative_duration_seconds
        )
        self.alarms.append(alarm)
        self.save()
        return alarm

    def delete_alarm(self, alarm_id):
        initial_len = len(self.alarms)
        self.alarms = [a for a in self.alarms if a.id != alarm_id]
        if len(self.alarms) != initial_len:
            self.save()
            return True
        return False

    def toggle_alarm(self, alarm_id, enabled):
        for a in self.alarms:
            if a.id == alarm_id:
                a.enabled = enabled
                a.snooze_count = 0
                a.snoozed_until = None
                self.save()
                return True
        return False

    def snooze_alarm(self, alarm_id, snooze_minutes=5):
        for a in self.alarms:
            if a.id == alarm_id:
                a.snooze_count += 1
                a.snoozed_until = datetime.datetime.now() + datetime.timedelta(minutes=snooze_minutes)
                self.save()
                return a
        return None

    def dismiss_alarm(self, alarm_id):
        for a in self.alarms:
            if a.id == alarm_id:
                a.snooze_count = 0
                a.snoozed_until = None
                
                if a.alarm_type in ["one-off", "relative"]:
                    a.enabled = False
                
                self.save()
                return a
        return None

    def get_upcoming_alarms(self):
        active = []
        now = datetime.datetime.now()
        for a in self.alarms:
            if a.enabled:
                trigger = a.get_next_trigger_time(now)
                if trigger:
                    active.append((a, trigger))
        
        active.sort(key=lambda x: x[1])
        return active
