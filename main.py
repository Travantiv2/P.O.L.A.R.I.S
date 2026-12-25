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


# Finds bundled resources when deployed, or the project directory in development.
compiled_application = globals().get("__compiled__")
resource_directories = []
if compiled_application:
    resource_directories.append(Path(compiled_application.containing_dir))
resource_directories.append(Path(sys.executable).resolve().parent)
resource_directories.append(Path(__file__).resolve().parent)
project_folder = next(
    (
        directory
        for directory in resource_directories
        if (directory / "qml" / "Main.qml").is_file()
    ),
    resource_directories[-1],
)

# Builds the path to the Main.qml interface
qml_file = project_folder / "qml" / "Main.qml"
if not qml_file.is_file():
    raise FileNotFoundError(f"Could not find the P.O.L.A.R.I.S QML files in {project_folder}")

# Converts the file path into a URL Qt can understand
qml_url = QUrl.fromLocalFile(str(qml_file))

# Loads the QML interface into the engine
engine.load(qml_url)

# Checks whether the QML interface failed to load
if not engine.rootObjects():
    system_controller.close()
    sys.exit(-1)

# Starts the application event loop
app.aboutToQuit.connect(system_controller.close)
sys.exit(app.exec())
