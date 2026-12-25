
# Imports
import json
import os
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QObject, Slot, qWarning


# Creates the Python controller for P.O.L.A.R.I.S
# Inheriting from QObject allows it to communicate with Qt and QML.
class SystemController(QObject):
    # Names accepted by the generic local collection store.
    COLLECTIONS = {"activities", "routines", "events", "courses", "projects", "preferences"}

    # Initializes the controller when an object is created.
    def __init__(self, data_file=None):
        # Initializes the QObject parent class.
        super().__init__()
        local_app_data = os.environ.get("LOCALAPPDATA")
        default_directory = (
            Path(local_app_data) / "POLARIS"
            if local_app_data
            else Path.home() / ".polaris"
        )
        self._data_file = Path(data_file) if data_file else default_directory / "state.json"
        self._data_directory = self._data_file.parent
        self._collections = {}
        self._load_saved_state()

    # Loads saved collections from the user's local application data directory.
    def _load_saved_state(self):
        if not self._data_file.exists():
            return

        try:
            data = json.loads(self._data_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            qWarning(f"Could not read P.O.L.A.R.I.S local data: {error}")
            return

        if not isinstance(data, dict):
            qWarning("P.O.L.A.R.I.S local data must contain a JSON object.")
            return

        self._collections = data

    # Writes the complete state atomically to avoid partial local data files.
    def _write_saved_state(self):
        temporary_file = self._data_file.with_suffix(".tmp")
        try:
            self._data_directory.mkdir(parents=True, exist_ok=True)
            temporary_file.write_text(
                json.dumps(self._collections, indent=2),
                encoding="utf-8",
            )
            temporary_file.replace(self._data_file)
        except OSError as error:
            qWarning(f"Could not save P.O.L.A.R.I.S local data: {error}")
            return False

        return True

    # Loads a named local collection for a QML page.
    @Slot(str, result=str)
    def load_collection(self, name):
        if name not in self.COLLECTIONS:
            qWarning(f"Unknown P.O.L.A.R.I.S collection: {name}")
            return "null"

        if name not in self._collections:
            return "null"

        return json.dumps(self._collections[name])

    # Saves a named local collection supplied by a QML page.
    @Slot(str, str, result=bool)
    def save_collection(self, name, serialized_value):
        if name not in self.COLLECTIONS:
            qWarning(f"Unknown P.O.L.A.R.I.S collection: {name}")
            return False

        try:
            value = json.loads(serialized_value)
        except json.JSONDecodeError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S collection data: {error}")
            return False

        expected_type = dict if name == "preferences" else list
        if not isinstance(value, expected_type):
            qWarning(f"Invalid data type for P.O.L.A.R.I.S collection: {name}")
            return False

        previous_value = self._collections.get(name)
        self._collections[name] = value
        if self._write_saved_state():
            return True

        if previous_value is None:
            self._collections.pop(name, None)
        else:
            self._collections[name] = previous_value
        return False

    # Marks this method as available for Qt/QML communication.
    @Slot()
    def initialize_system(self):
        # Prints a confirmation message in the terminal.
        print("P.O.L.A.R.I.S system initialized.")

    # Marks this method as available for Qt/QML communication.
    # Returns a greeting based on the current hour.
    @Slot(result=str)
    def get_greeting(self):
        # Retrieves the current hour from the system clock.
        current_hour = datetime.now().hour

        # Checks whether the current hour is before noon.
        if current_hour < 12:
            return "Good Morning"

        # Checks whether the current hour is before 5 PM.
        elif current_hour < 17:
            return "Good Afternoon"

        # Returns an evening greeting for all remaining hours.
        else:
            return "Good Evening"

    # Marks this method as available for Qt/QML communication.
    # Returns the current date in a readable format.
    @Slot(result=str)
    def get_current_date(self):
        # Retrieves the current date and time from the system clock.
        current_date = datetime.now()

        # Converts the date into a readable format.
        formatted_date = current_date.strftime("%B %d, %Y")

        # Returns the formatted date to the caller.
        return formatted_date

    # Marks this method as available for Qt/QML communication.
    # Returns the current time in a readable format.
    @Slot(result=str)
    def get_current_time(self):
        # Retrieves the current date and time from the system clock.
        current_time = datetime.now()

        # Converts the time into a 12-hour format with AM/PM.
        formatted_time = current_time.strftime("%I:%M %p")

        # Returns the formatted time to the caller.
        return formatted_time


# Creates an instance of the SystemController class.
system_controller = SystemController()
