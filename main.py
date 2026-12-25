# Imports
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtCore import QUrl
from pathlib import Path
from system_controller import system_controller
import sys

# Select a style that allows the dashboard's custom control backgrounds.
QQuickStyle.setStyle("Basic")

# Creates the graphical application
app = QGuiApplication([])

# Creates the engine responsible for loading the QML interface
engine = QQmlApplicationEngine()
engine.rootContext().setContextProperty("systemController", system_controller)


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

# Starts the application event loop
sys.exit(app.exec())
