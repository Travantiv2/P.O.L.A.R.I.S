
# Imports
from PySide6.QtCore import QObject, Slot
from datetime import datetime, date, timedelta


# Creates the Python controller for P.O.L.A.R.I.S.
# Inheriting from QObject allows it to communicate with Qt and QML.
class SystemController(QObject):

    # Initializes the controller when an object is created.
    def __init__(self):
        # Initializes the QObject parent class.
        super().__init__()

    # Marks this method as available for Qt/QML communication.
    @Slot()
    def initialize_system(self):
        # Prints a confirmation message in the terminal.
        print("P.O.L.A.R.I.S. system initialized.")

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
        formatted_date = current_date.strftime("%A, %B %d, %Y")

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
