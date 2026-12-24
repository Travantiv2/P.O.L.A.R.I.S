
# Imports
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtCore import QUrl
from PySide6.QtCore import QObject
from pathlib import Path
import sys


# Function that welcomes the user
def welcome_user(name):
    print("Welcome Back,", name)


# Asks the user for their name
player_name = input("Enter your name: ")


# Creates the graphical application
app = QGuiApplication([])

# Creates the engine responsible for loading the QML interface
engine = QQmlApplicationEngine()

# Finds the main project directory
project_folder = Path(__file__).parent

# Builds the path to the Main.qml interface
qml_file = project_folder / "qml" / "Main.qml"

# Converts the file path into a URL Qt can understand
qml_url = QUrl.fromLocalFile(str(qml_file))

# Loads the QML interface into the engine
engine.load(qml_url)

# Checks whether the QML interface failed to load
if not engine.rootObjects():
    sys.exit(-1)

# Calls the welcome function using the entered name
welcome_user(player_name)

# Starts the application event loop
sys.exit(app.exec())
