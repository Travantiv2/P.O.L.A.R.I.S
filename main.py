# Imports
from app.interface.app import create_application
from app.interface.navigator import Navigator
from app.interface.screens.home import Home, placeholder
from app.interface.screens.onboarding import create_onboarding_screen, is_onboarding_complete
from app.interface.screens.welcome import create_welcome_screen

app = create_application()
nav = Navigator(app)

nav.register("home", Home, "Main screen with clock, greeting and modules", ("dashboard", "main screen"))
nav.register("settings", placeholder("Settings"), "Preferences and profile", ("preferences",))

MODULE_PAGES = {
    "scheduling": ("schedule", "calendar"), "learning": ("study",), "coding": ("code",),
    "languages": ("language",), "budgeting": ("budget", "money"), "fitness": ("workout",),
    "routines": ("routine", "habits"), "personal_goals": ("goals",),
}
for name, aliases in MODULE_PAGES.items():
    title = name.replace("_", " ").title()
    nav.register(name, placeholder(title), f"{title} module", aliases)


def after_welcome():
    if is_onboarding_complete():
        nav.go("home")
    else:
        create_onboarding_screen(app, on_complete=lambda answers: nav.go("home"))


create_welcome_screen(app, on_start=after_welcome)
app.mainloop()