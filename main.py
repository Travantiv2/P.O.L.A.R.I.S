# Imports
import customtkinter
from app.interface.app import create_application
from app.interface.screens.welcome import create_welcome_screen

app = create_application()

create_welcome_screen(app)

app.mainloop()