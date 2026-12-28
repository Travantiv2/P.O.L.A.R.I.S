# Imports
from pathlib import Path
import json

import customtkinter


#projects paths
project_root = Path(__file__).resolve().parents[3]
config_path = project_root / "data" / "user_config.json"

# onboarding configs
FOOTER = "\u00a9 P.O.L.A.R.I.S"
TOTAL_STEPS = 8

# Onboarding questions
ONBOARDING_STEPS = [
    "Welcome",
    "Personal Profile",
    "Preferences",
    "Modules",
    "Goals",
    "Scheduling",
    "Notifications",
    "Completion",
]