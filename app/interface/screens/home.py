# Imports
import tkinter
from datetime import datetime
from pathlib import Path

import customtkinter

from app.storage.database import close, connect, initialize_database
from assets.reusables.hud import HUD


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]
LOGO_DIR = PROJECT_ROOT / "assets" / "branding" / "logo"

# Interface colors
BG = "#03040C"
PANEL = "#080B1C"
LINE = "#27306A"
CYAN = "#7FE3FF"
PURPLE = "#8B5CFF"
WHITE = "#F6F2FF"
DIM = "#5A6190"
MONO = "Consolas"
FONT = "Segoe UI"

MODULES = {
    "scheduling": "Scheduling",
    "learning": "Learning",
    "coding": "Coding",
    "languages": "Languages",
    "budgeting": "Budgeting",
    "fitness": "Fitness",
    "routines": "Routines",
    "personal_goals": "Personal Goals",
}


# --- Database ---
def read_dashboard_data():
    initialize_database()
    db = connect()

    try:
        profile = db.execute(
            "SELECT display_name, timezone FROM profile WHERE id = 1"
        ).fetchone()

        modules = [
            row["key"]
            for row in db.execute(
                "SELECT key FROM modules WHERE enabled = 1"
            )
        ]

        tasks = db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE status IN ('open', 'in_progress')
            """
        ).fetchone()[0]

        goals = db.execute(
            """
            SELECT COUNT(*)
            FROM goals
            WHERE status = 'active'
            """
        ).fetchone()[0]

        return {
            "name": profile["display_name"] if profile else "",
            "timezone": profile["timezone"] if profile else "",
            "modules": modules,
            "tasks": tasks,
            "goals": goals,
        }

    finally:
        close(db)


# --- Home screen ---
def create_home_screen(polaris, nav=None):

    try:
        data = read_dashboard_data()
    except Exception as error:
        print(f"Dashboard database problem: {error}")
        data = {
            "name": "",
            "timezone": "",
            "modules": [],
            "tasks": 0,
            "goals": 0,
        }

    name = data["name"] or "Operator"
    enabled_modules: list[str] = data["modules"]

    # --- Live information for the HUD ---
    def live_info():
        now = datetime.now()

        clock = now.strftime("%a %d %b  %H:%M:%S").upper()

        return clock, name, enabled_modules

    # --- Main interface ---
    frame = customtkinter.CTkFrame(
        polaris,
        fg_color=BG,
        corner_radius=0
    )

    frame.place(
        relx=0,
        rely=0,
        relwidth=1,
        relheight=1
    )

    # Reuse the onboarding HUD
    hud = HUD(
        frame,
        LOGO_DIR,
        ["HOME", "SYSTEMS", "ACTIVITY"],
        MODULES,
        live_info
    )

    hud.place(
        relx=0,
        rely=0,
        relwidth=1,
        relheight=1
    )

    # --- Dashboard panels ---
    def panel(x, y, width, height, title):
        hud.panel(x, y, x + width, y + height)

        hud.words(
            x + 18,
            y + 20,
            title.upper(),
            11,
            CYAN
        )

    # Left panel: personal greeting and system overview
    panel(315, 180, 300, 150, "OPERATOR OVERVIEW")

    hud.words(
        335, 225,
        f"Welcome back, {name}.",
        19,
        WHITE,
        FONT
    )

    hud.words(
        335, 253,
        "Your systems are ready.",
        12,
        DIM
    )

    hud.words(
        335, 292,
        f"ACTIVE MODULES     {len(enabled_modules):02}",
        12,
        CYAN
    )

    # Right panel: current workload
    panel(635, 180, 330, 150, "DAILY OPERATIONS")

    hud.words(
        655, 225,
        "OPEN TASKS",
        12,
        DIM
    )

    hud.words(
        925, 225,
        str(data["tasks"]).zfill(2),
        22,
        WHITE,
        anchor="e"
    )

    hud.words(
        655, 270,
        "ACTIVE GOALS",
        12,
        DIM
    )

    hud.words(
        925, 270,
        str(data["goals"]).zfill(2),
        22,
        WHITE,
        anchor="e"
    )

    # Lower panel: enabled modules
    panel(315, 355, 650, 175, "AVAILABLE SYSTEMS")

    if enabled_modules:

        for index, key in enumerate(enabled_modules):

            column = index % 4
            row = index // 4

            x = 350 + column * 150
            y = 415 + row * 48

            hud.create_oval(
                *hud.xy(x, y - 5, x + 10, y + 5),
                fill=CYAN,
                outline=""
            )

            hud.words(
                x + 20,
                y,
                MODULES.get(key, key).upper(),
                11,
                WHITE
            )

    else:

        hud.words(
            340,
            420,
            "NO MODULES CURRENTLY ACTIVE.",
            12,
            DIM
        )

    # --- Command input ---
    command_label = customtkinter.CTkLabel(
        frame,
        text="COMMAND",
        font=(MONO, 11, "bold"),
        text_color=CYAN
    )

    command_label.place(
        relx=0.318,
        rely=0.855
    )

    command_entry = customtkinter.CTkEntry(
        frame,
        placeholder_text="Talk to P.O.L.A.R.I.S. or enter a command...",
        height=42,
        fg_color=PANEL,
        border_color=LINE,
        border_width=1,
        text_color=WHITE,
        placeholder_text_color=DIM,
        font=(FONT, 13),
        corner_radius=0
    )

    command_entry.place(
        relx=0.318,
        rely=0.885,
        relwidth=0.65
    )

    def process_command(event=None):
        command = command_entry.get().strip()

        if not command:
            return

        hud.show(
            speech=f"Command received: {command}",
            state="thinking",
            status="PROCESSING"
        )

        command_entry.delete(0, "end")

        # Navigation can be connected here later.
        if nav:
            target = nav.resolve(command)

            if target:
                frame.after_idle(nav.go, target)
                return

        hud.show(
            speech="Command processing is not connected yet.",
            state="idle",
            status="ONLINE"
        )

    command_entry.bind("<Return>", process_command)

    # --- Cleanup ---
    def cleanup(event=None):
        hud.stop()

    frame.bind("<Destroy>", cleanup, add=True)

    hud.show(
        title="SYSTEM OVERVIEW",
        speech=f"Good to see you, {name}. All available systems are standing by.",
        state="idle",
        status="ONLINE",
        step=0
    )

    return frame
