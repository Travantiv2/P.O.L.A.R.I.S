# Imports
import json
import sqlite3
import tkinter
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, available_timezones

import customtkinter

from app.storage.database import close, connect, initialize_database
from app.interface.widgets import DatePicker, TimePicker
from assets.reusables.hud import HUD


# Project paths
project_root = Path(__file__).resolve().parents[3]
old_config_path = project_root / "data" / "user_config.json"  # only used to pre-fill
logo_dir = project_root / "assets" / "branding" / "logo"

# Colors and fonts
BG, PANEL, LINE = "#03040C", "#080B1C", "#27306A"
PURPLE, HOVER, CYAN = "#6D3FE0", "#5530B8", "#7FE3FF"
WHITE, SOFT = "#F6F2FF", "#A9B4DE"
FONT, MONO = "Segoe UI", "Consolas"
WARN = "#FF7A9C"

TIMEZONES = ["", "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles",
             "America/Anchorage", "Pacific/Honolulu", "Europe/London", "Europe/Paris",
             "Asia/Kolkata", "Asia/Tokyo", "Australia/Sydney"]

MODULE_HINTS = {
    "scheduling": "Calendar and daily planning",
    "learning": "Courses and study time",
    "coding": "Projects and practice",
    "languages": "Lessons and streaks",
    "budgeting": "Spending and limits",
    "fitness": "Workouts and activity",
    "routines": "Daily habits",
    "personal_goals": "Long-term targets",
}

# Module registry: the single list to edit when modules change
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

# Answers stored in the profile table, and in preferences as 'group.key'
PROFILE_KEYS = ("display_name", "birthday", "timezone", "occupation")
PREFERENCE_GROUPS = {
    "general": ("time_format", "week_start"),
    "assistant": ("tone", "detail", "voice"),
    "schedule": ("wake", "sleep", "focus"),
    "notifications": ("reminders", "briefing", "quiet"),
}

# Each section: title, what Polaris says, and its fields (key, type, label, choices/hint)
SECTIONS = [
    ("Welcome", "Systems online. Let's calibrate me to you. This takes about two minutes.", []),
    ("Personal Profile", "First things first. Who am I working with?", [
        ("display_name", "entry", "Display name", "What should I call you?"),
        ("birthday", "date", "Birthday (optional)", None),
        ("timezone", "zone", "Timezone (blank = this computer)", TIMEZONES),
        ("occupation", "entry", "Occupation (optional)", "Student, developer, designer..."),
        ("time_format", "choice", "Time format", ["12-hour", "24-hour"]),
        ("week_start", "choice", "First day of the week", ["Sunday", "Monday", "Saturday"]),
    ]),
    ("Preferences", "How would you like me to behave?", [
        ("tone", "choice", "Personality", ["Professional", "Friendly", "Witty"]),
        ("detail", "choice", "Response length", ["Brief", "Balanced", "Detailed"]),
        ("voice", "switch", "Voice responses", True),
    ]),
    ("Modules", "Choose which of my modules to bring online.",
     [(key, "switch", title, False) for key, title in MODULES.items()]),
    ("Goals", "What are we working toward? One goal per line works well.", [
        ("goals", "text", "Your goals", None),
    ]),
    ("Scheduling", "Tell me the shape of your day. Pick your times below.", [
        ("wake", "time", "Wake up", "07:00"),
        ("sleep", "time", "Wind down", "23:00"),
        ("focus", "choice", "Best focus time", ["Morning", "Afternoon", "Evening", "Night"]),
    ]),
    ("Notifications", "When may I interrupt you?", [
        ("reminders", "switch", "Task reminders", True),
        ("briefing", "switch", "Daily briefing", True),
        ("quiet", "switch", "Stay quiet while I sleep", True),
    ]),
    ("Completion", "Calibration complete. Review your profile, then initialize.", []),
]
TOTAL_STEPS = len(SECTIONS)


# --- Database ---
# Answers from the earlier JSON version, so nobody has to type them twice
def old_answers():
    try:
        config = json.loads(old_config_path.read_text(encoding="utf-8"))
        answers = dict(config.get("profile", {}))
        for group in config.get("preferences", {}).values():
            answers.update(group)
        for key, settings in config.get("modules", {}).items():
            answers[key] = settings.get("enabled", False)
        return answers
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


# Reads whatever is already saved. Database values win over the old JSON file
def load_answers():
    answers = old_answers()
    initialize_database()
    db = connect()
    try:
        profile = db.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if profile:
            answers.update({key: profile[key] or "" for key in PROFILE_KEYS})
        for row in db.execute("SELECT key, value FROM preferences"):
            answers[row["key"].split(".")[-1]] = json.loads(row["value"])
        for row in db.execute("SELECT key, enabled FROM modules"):
            if profile:
                answers[row["key"]] = bool(row["enabled"])
        goals = db.execute("SELECT title FROM goals WHERE status = 'active' ORDER BY id").fetchall()
        if goals:
            answers["goals"] = "\n".join(row["title"] for row in goals)
    finally:
        close(db)
    return answers


def is_onboarding_complete():
    initialize_database()
    db = connect()
    try:
        row = db.execute("SELECT value FROM preferences WHERE key = 'onboarding.complete'").fetchone()
        return bool(row) and json.loads(row["value"]) is True
    finally:
        close(db)


# One transaction: either everything is saved, or nothing is
def save_answers(answers):
    initialize_database()
    db = connect()
    try:
        with db:
            db.execute(
                "INSERT INTO profile (id, display_name, birthday, timezone, occupation) "
                "VALUES (1, ?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET "
                "display_name = excluded.display_name, birthday = excluded.birthday, "
                "timezone = excluded.timezone, occupation = excluded.occupation",
                [answers[key] or None for key in ("display_name", "birthday", "timezone", "occupation")],
            )
            preferences = {f"{group}.{key}": answers[key]
                           for group, keys in PREFERENCE_GROUPS.items() for key in keys}
            preferences["onboarding.complete"] = True
            db.executemany(
                "INSERT INTO preferences (key, value) VALUES (?, ?) ON CONFLICT (key) "
                "DO UPDATE SET value = excluded.value, updated_at = unixepoch()",
                [(key, json.dumps(value)) for key, value in preferences.items()],
            )
            db.executemany("UPDATE modules SET enabled = ? WHERE key = ?",
                           [(int(answers[key]), key) for key in MODULES])
            for goal in filter(None, (line.strip() for line in answers["goals"].splitlines())):
                db.execute(
                    "INSERT INTO goals (title, module_key) SELECT ?, 'personal_goals' "
                    "WHERE NOT EXISTS (SELECT 1 FROM goals WHERE title = ?)", (goal, goal))
    finally:
        close(db)


# --- Time helpers ---
# Accepts "19:30" or "7:30 PM" and returns "19:30", or None
def parse_time(text):
    cleaned = text.strip().upper().replace(".", "").replace(" ", "")
    for pattern in ("%H:%M", "%I:%M%p", "%I%p"):
        try:
            return datetime.strptime(cleaned, pattern).strftime("%H:%M")
        except ValueError:
            pass
    return None


def show_time(value, time_format):
    if time_format == "24-hour":
        return value
    return datetime.strptime(value, "%H:%M").strftime("%I:%M %p").lstrip("0")


# --- Onboarding screen ---
def create_onboarding_screen(polaris, on_complete=None):
    try:
        answers = load_answers()
        load_error = False
    except (OSError, sqlite3.Error, RuntimeError, ValueError) as error:
        print(f"Database problem: {error}")
        answers, load_error = {}, True
    for _, _, fields in SECTIONS:
        for key, kind, _, extra in fields:
            default = extra[0] if kind in ("choice", "zone") else extra if kind in ("switch", "time") else ""
            if key == "week_start":
                default = "Monday"
            # Replace missing or wrong-typed values from the file
            if not isinstance(answers.get(key), type(default)):
                answers[key] = default
    answers.setdefault("goals", "")
    for key in ("wake", "sleep"):
        answers[key] = parse_time(answers[key]) or ("07:00" if key == "wake" else "23:00")

    step = 0
    getters = {}            # reads the inputs on the current step
    jobs = {}               # scheduled callbacks, so they can be cancelled
    busy = True             # stays locked until the boot sequence ends

    # --- Scheduled callbacks and cleanup ---
    closed = False

    def schedule(name, delay, callback, *args):
        cancel(name)
        if not closed:
            jobs[name] = frame.after(delay, callback, *args)

    def cancel(name):
        job = jobs.pop(name, None)
        if job is not None:
            frame.after_cancel(job)

    def cleanup(event=None):
        nonlocal closed
        if closed:
            return
        closed = True
        hud.stop()
        for name in list(jobs):
            cancel(name)
        for key, binding in (("<Return>", return_binding), ("<Escape>", escape_binding)):
            try:
                polaris.unbind(key, binding)
            except tkinter.TclError:
                pass  # The window is already closing

    # --- Interface helpers ---
    def label(parent, text="", size=14, color=WHITE, font=FONT, **options):
        return customtkinter.CTkLabel(
            parent, text=text, text_color=color,
            font=(font, size), **options
        )

    def box(parent, color="transparent", **options):
        return customtkinter.CTkFrame(parent, fg_color=color, **options)

    # --- Layout ---
    # Live data for the display: clock, operator name and enabled modules
    def live_info():
        zone = None
        if answers["timezone"]:
            try:
                zone = ZoneInfo(answers["timezone"])
            except (KeyError, ValueError, OSError):
                pass
        pattern = "%H:%M:%S" if answers["time_format"] == "24-hour" else "%I:%M:%S %p"
        clock = datetime.now(zone).strftime("%a %d %b  " + pattern).upper()
        current = {**answers, **{key: get() for key, get in getters.items()}}
        return clock, current["display_name"], [key for key in MODULES if current[key]]

    frame = box(polaris, BG, corner_radius=0)
    frame.place(relx=0, rely=0, relwidth=1, relheight=1)
    hud = HUD(frame, logo_dir, [title for title, _, _ in SECTIONS], MODULES, live_info)
    hud.place(relx=0, rely=0, relwidth=1, relheight=1)

    card_holder = None      # replaced on every step, so each one starts at the top
    card: customtkinter.CTkScrollableFrame   # created by new_card()

    def new_card():
        nonlocal card_holder, card
        if card_holder is not None:
            card_holder.destroy()
        card_holder = box(frame, PANEL, corner_radius=0)
        card_holder.place(relx=0.318, rely=0.277, relwidth=0.654, relheight=0.585)
        card = customtkinter.CTkScrollableFrame(
            card_holder, fg_color=PANEL, corner_radius=0,
            scrollbar_button_color=LINE, scrollbar_button_hover_color=PURPLE
        )
        card.pack(fill="both", expand=True)
        slide(5)

    # Each step glides up into place
    def slide(frames):
        holder = card_holder
        if holder is None:
            raise RuntimeError("The onboarding card has not been created.")
        holder.place(relx=0.318, rely=0.277 + frames * 0.008, relwidth=0.654, relheight=0.585)
        if frames:
            schedule("slide", 20, slide, frames - 1)

    # Types the message out while the logo "speaks"
    def say(message, count=0, color=CYAN):
        if count == 0:
            cancel("type")
            hud.show(state="speaking", status="SPEAKING")
        if count < len(message):
            hud.show(speech=message[:count] + "\u258c")
            schedule("type", 18, say, message, count + 1, color)
        else:
            hud.show(speech=message, state="idle", status="ONLINE")
        if hasattr(hud, "speech_text"):
            hud.itemconfigure(hud.speech_text, fill=color)

    # --- Fields and summary ---
    def add_field(key, kind, text, extra, position, columns):
        row = box(card)
        row.grid(row=position // columns, column=position % columns, sticky="ew", padx=14, pady=8)
        value = answers[key]

        # Modules are shown as tiles that light up when switched on
        if key in MODULES:
            row.configure(fg_color=BG, border_width=1, border_color=LINE, corner_radius=0)
            variable = customtkinter.BooleanVar(value=bool(value))

            def light():
                row.configure(border_color=CYAN if variable.get() else LINE)

            customtkinter.CTkSwitch(
                row, text=text.upper(), variable=variable, command=light,
                progress_color=CYAN, text_color=WHITE, font=(MONO, 14, "bold")
            ).pack(anchor="w", padx=12, pady=(8, 0))
            label(row, MODULE_HINTS.get(key, ""), 12, SOFT).pack(anchor="w", padx=12, pady=(0, 6))
            light()
            getters[key] = variable.get
            return

        if kind == "switch":
            variable = customtkinter.BooleanVar(value=bool(value))
            customtkinter.CTkSwitch(
                row, text=text, variable=variable, progress_color=CYAN,
                text_color=WHITE, font=(FONT, 14)
            ).pack(anchor="w")
            getters[key] = variable.get
            return

        label(row, text, 13, SOFT).pack(anchor="w", pady=(0, 4))

        if kind == "choice":
            widget = customtkinter.CTkSegmentedButton(
                row, values=extra, selected_color=PURPLE, selected_hover_color=HOVER,
                fg_color=LINE, unselected_color=LINE, unselected_hover_color=HOVER, corner_radius=0
            )
            widget.set(value if value in extra else extra[0])
            getters[key] = widget.get
        elif kind == "text":
            widget = customtkinter.CTkTextbox(
                row, height=150, fg_color=BG, border_width=1, border_color=LINE, font=(FONT, 14),
                corner_radius=0
            )
            widget.insert("1.0", value)
            getters[key] = lambda: widget.get("1.0", "end").strip()
        elif kind == "date":
            widget = DatePicker(row, value)
            getters[key] = widget.get
        elif kind == "time":
            widget = TimePicker(row, value, answers["time_format"] == "12-hour")
            getters[key] = widget.get
        elif kind == "zone":
            widget = customtkinter.CTkComboBox(
                row, values=extra, height=36, fg_color=BG, border_color=LINE, button_color=LINE,
                button_hover_color=PURPLE, corner_radius=0, font=(FONT, 14)
            )
            widget.set(value)
            getters[key] = lambda: widget.get().strip()
        else:
            widget = customtkinter.CTkEntry(
                row, height=36, fg_color=BG, border_color=LINE, font=(FONT, 14),
                corner_radius=0, placeholder_text=extra
            )
            # The box glows while you type in it
            widget.bind("<FocusIn>", lambda e, w=widget: w.configure(border_color=CYAN))
            widget.bind("<FocusOut>", lambda e, w=widget: w.configure(border_color=LINE))
            if value:
                widget.insert(0, value)
            getters[key] = lambda: widget.get().strip()
        widget.pack(fill="x")

    def show_summary():
        modules = [title for key, title in MODULES.items() if answers[key]]
        goals = [g for g in answers["goals"].splitlines() if g.strip()]
        time_format = answers["time_format"]
        for name, value in [
            ("OPERATOR", answers["display_name"]),
            ("BIRTHDAY", answers["birthday"] or "Not set"),
            ("TIMEZONE", answers["timezone"] or "This computer's"),
            ("ROLE", answers["occupation"] or "Not set"),
            ("CALENDAR", f"{time_format} clock, weeks start {answers['week_start']}"),
            ("STYLE", f"{answers['tone']}, {answers['detail'].lower()} replies"),
            ("MODULES", ", ".join(modules) or "None"),
            ("GOALS", f"{len(goals)} logged"),
            ("DAY", f"{show_time(answers['wake'], time_format)} to "
                    f"{show_time(answers['sleep'], time_format)}, {answers['focus'].lower()} focus"),
        ]:
            row = box(card)
            row.pack(fill="x", padx=18, pady=5)
            label(row, name, 12, CYAN, font=MONO, width=110, anchor="w").pack(side="left")
            label(row, value, 14, anchor="w", justify="left", wraplength=480).pack(side="left")

    # --- Steps and navigation ---
    # Puts the cursor in the first text box so you can just start typing
    def focus_first():
        def find(widget):
            if isinstance(widget, customtkinter.CTkEntry):
                return widget
            return next(filter(None, map(find, widget.winfo_children())), None)

        entry = find(card)
        if entry:
            entry.focus_set()

    def show_step():
        title, message, fields = SECTIONS[step]
        getters.clear()
        new_card()

        hud.show(title=title.upper(), step=step)

        columns = 2 if title in ("Personal Profile", "Modules") else 1
        if fields:
            for column in range(2):
                card.grid_columnconfigure(column, weight=1 if column < columns else 0)
        for position, field in enumerate(fields):
            key, kind, text, extra = field
            add_field(key, kind, text, extra, position, columns)
        if title == "Personal Profile":
            schedule("focus", 100, focus_first)
        if title == "Welcome":
            label(card, "I'll ask about you, your goals and your day.\n"
                        "Press Enter to continue, or Esc to go back.",
                  15, SOFT, justify="left").pack(anchor="w", padx=18, pady=24)
        if title == "Completion":
            show_summary()

        back_button.configure(state="normal" if step else "disabled")
        next_button.configure(text="INITIALIZE \u25b6" if step == TOTAL_STEPS - 1 else "CONTINUE \u25b6")
        say(message)

    # Stores the inputs, and returns a warning if something is wrong
    def collect():
        for key, get in getters.items():
            answers[key] = get()
        for key, kind, text, _ in SECTIONS[step][2]:
            if kind == "time":
                value = parse_time(answers[key])
                if not value:
                    return f"{text} needs a time like 7:30 AM or 07:30."
                answers[key] = value
        if "display_name" in getters:
            if not answers["display_name"]:
                return "I'll need a name to call you by."
            if answers["birthday"]:
                try:
                    if date.fromisoformat(answers["birthday"]) > date.today():
                        return "That birthday is in the future."
                except ValueError:
                    return "Please write your birthday as YYYY-MM-DD."
            zones = available_timezones()  # Empty on Windows without tzdata
            if answers["timezone"] and zones:
                match = next((z for z in zones if z.lower() == answers["timezone"].lower()), None)
                if not match:
                    return "I don't know that timezone. Try one like America/New_York."
                answers["timezone"] = match
        return None

    def finish():
        cleanup()
        frame.destroy()
        if on_complete:
            on_complete(answers)

    def next_step(event=None):
        nonlocal step, busy
        # Enter adds a new line inside the goals box
        if event is not None and event.widget.winfo_class() == "Text":
            return
        if busy:
            return
        warning = collect()
        if warning:
            say(warning, color=WARN)
        elif step < TOTAL_STEPS - 1:
            step += 1
            show_step()
        else:
            try:
                save_answers(answers)
            except (OSError, sqlite3.Error, RuntimeError, ValueError) as error:
                print(f"Database problem: {error}")
                say("I couldn't save your profile. Check the terminal and try again.", color=WARN)
                return
            busy = True
            back_button.configure(state="disabled")
            next_button.configure(state="disabled")
            say(f"Welcome aboard, {answers['display_name']}. Bringing your systems online...")
            schedule("think", 1900, lambda: hud.show(state="thinking", status="INITIALIZING"))
            schedule("done", 3800, finish)

    def previous_step(event=None):
        nonlocal step
        if step and not busy:
            collect()
            step -= 1
            show_step()

    next_button = customtkinter.CTkButton(
        frame, text="CONTINUE \u25b6", width=160, height=38, corner_radius=0, fg_color=PURPLE,
        hover_color=HOVER, border_width=1, border_color=CYAN, font=(MONO, 13, "bold"),
        command=next_step
    )
    back_button = customtkinter.CTkButton(
        frame, text="\u25c0 BACK", width=110, height=38, corner_radius=0, fg_color=BG,
        border_width=1, border_color=LINE, hover_color=PANEL, font=(MONO, 13),
        command=previous_step
    )

    # Shows the controls once the boot sequence has finished
    def online():
        nonlocal busy
        busy = False
        next_button.place(relx=0.982, rely=0.935, anchor="e")
        back_button.place(relx=0.805, rely=0.935, anchor="e")
        show_step()
        if load_error:
            say("I couldn't read the database. Check the terminal for details.", color=WARN)

    return_binding = polaris.bind("<Return>", next_step, add=True)
    escape_binding = polaris.bind("<Escape>", previous_step, add=True)

    frame.bind("<Destroy>", cleanup, add=True)
    hud.boot(online)
    return frame