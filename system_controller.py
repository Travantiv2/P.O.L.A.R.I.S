# Imports
from PySide6.QtCore import QObject, Slot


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


# Creates an instance of the SystemController class.
system_controller = SystemController()
