
# Imports
from pathlib import Path
import json

import customtkinter


# Project paths
project_root = Path(__file__).resolve().parents[3]
config_path = project_root / "data" / "user_config.json"


# Onboarding sections
ONBOARDING_SECTIONS = [
    "Welcome",
    "Personal Profile",
    "Preferences",
    "Modules",
    "Goals",
    "Scheduling",
    "Notifications",
    "Completion",
]


# Onboarding configuration
FOOTER = "\u00a9 P.O.L.A.R.I.S."
TOTAL_STEPS = len(ONBOARDING_SECTIONS)


def create_onboarding_screen(polaris, on_complete=None):
    
    # Create the onboarding screen background
    frame = customtkinter.CTkFrame(
        polaris,
        fg_color="#080817",
        corner_radius=0,
    )
    frame.place(relx=0, rely=0, relwidth=1, relheight=1)

    # Header
    header = customtkinter.CTkFrame(
        frame,
        fg_color="transparent",
        height=70,
    )
    header.pack(fill="x", padx=40, pady=20)

    # P.O.L.A.R.I.S. branding
    logo_label = customtkinter.CTkLabel(
        header,
        text="P.O.L.A.R.I.S.",
        font=("Segoe UI", 20, "bold"),
        text_color="#FFFFFF",
    )
    logo_label.pack(side="left")
    
    # Main content area
    content = customtkinter.CTkFrame(
        frame,
        fg_color="transparent",
    )
    content.pack(
        expand=True,
        fill="both",
        padx=40,
        pady=20,
    )
    
    # Footer
    footer = customtkinter.CTkFrame(
        frame,
        fg_color="transparent",
        height=50,
    )
    footer.pack(fill="x", padx=40, pady=20)

    # Copyright
    footer_label = customtkinter.CTkLabel(
        footer,
        text=FOOTER,
        font=("Segoe UI", 11),
        text_color="#68647A",
    )
    footer_label.pack(side="left")
    
    # Onboarding progress
    progress_bar = customtkinter.CTkProgressBar(
        header,
        width=200,
        height=5,
        progress_color="#7547E8",
        fg_color="#302849",
    )
    progress_bar.pack(side="right")
    progress_bar.set(0)
    
    # Current onboarding section
    step_label = customtkinter.CTkLabel(
        header,
        text=f"1 OF {TOTAL_STEPS}",
        font=("Segoe UI", 11),
        text_color="#B7B5C9",
    )
    step_label.pack(side="right", padx=15)
    return frame
