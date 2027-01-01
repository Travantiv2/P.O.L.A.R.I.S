# Imports
from app.interface.app import create_application
from app.interface.screens.welcome import create_welcome_screen
from app.interface.screens.onboarding import create_onboarding_screen


# Create the application
app = create_application()


# Start onboarding when welcome screen finishes
def start_onboarding():
    create_onboarding_screen(app)


# Display the welcome screen
create_welcome_screen(
    app,
    on_start=start_onboarding
)


# Run the application
app.mainloop()