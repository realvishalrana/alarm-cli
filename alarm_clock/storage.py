import json
import os

# Resolves to alarms.json in the parent (root) directory of the alarm_clock package
DEFAULT_FILEPATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "alarms.json")

def load_alarms_data(filepath=DEFAULT_FILEPATH):
    """Loads alarms list of dictionaries from the JSON file."""
    if not os.path.exists(filepath):
        return []
    
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except (json.JSONDecodeError, IOError) as e:
        print(f"[Warning] Failed to load alarms: {e}. Starting fresh.")
        return []

def save_alarms_data(alarms_data, filepath=DEFAULT_FILEPATH):
    """Saves alarms list of dictionaries to the JSON file."""
    try:
        temp_filepath = filepath + ".tmp"
        with open(temp_filepath, "w", encoding="utf-8") as f:
            json.dump(alarms_data, f, indent=4, ensure_ascii=False)
        
        if os.path.exists(filepath):
            os.remove(filepath)
        os.rename(temp_filepath, filepath)
        return True
    except IOError as e:
        print(f"[Error] Failed to save alarms: {e}")
        return False
