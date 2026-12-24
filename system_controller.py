# Imports
from PySide6.QtCore import QObject


class SystemController(QObject):
    
    def __init__(self):
        super().__init__()
    def initialize_system(self):
        print("P.O.L.A.R.I.S. system initialized.")
        
system_controller = SystemController()
system_controller.initialize_system()