# Imports
import json
import os
import shutil
import tkinter
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, available_timezones

import customtkinter
from PIL import Image, ImageSequence


# Project paths
project_root = Path(__file__).resolve().parents[3]
config_path = project_root / "data" / "user_config.json"
logo_dir = project_root / "assets" / "branding" / "logo"

# Colors and fonts
BG, PANEL, LINE = "#05050F", "#0D0C1F", "#2A2350"
PURPLE, HOVER, CYAN = "#7547E8", "#6038C7", "#7FE3FF"
WHITE, SOFT, DIM = "#F6F2FF", "#B7B5C9", "#68647A"
FONT, MONO = "Segoe UI", "Consolas"
FOOTER = "\u00a9 P.O.L.A.R.I.S."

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

# Where each answer lives in the config file
PROFILE_KEYS = ("display_name", "birthday", "timezone", "occupation", "goals")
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
        ("birthday", "entry", "Birthday (optional)", "YYYY-MM-DD"),
        ("timezone", "entry", "Timezone (blank uses this computer's)", "America/New_York"),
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
    ("Scheduling", "Tell me the shape of your day. Times like 7:00 AM or 19:00 both work.", [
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


# --- Configuration ---
def read_json(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Config must be a JSON object")
    return data


# Returns (config, damaged). Falls back to the backup if the main file is broken
def read_config():
    damaged = False
    for path in (config_path, config_path.with_suffix(".bak")):
        try:
            return read_json(path), damaged
        except FileNotFoundError:
            continue
        except ValueError:
            damaged = damaged or path == config_path
    return {}, damaged


def load_config():
    try:
        return read_config()[0]
    except OSError:
        return {}


def is_onboarding_complete():
    return load_config().get("onboarding_complete") is True


def section_of(data, key):
    value = data.get(key)
    return dict(value) if isinstance(value, dict) else {}


# Flattens the config into answers (also reads the older all-in-profile layout)
def answers_from(config):
    answers = section_of(config, "profile")
    if "name" in answers:
        answers.setdefault("display_name", answers["name"])
    preferences = section_of(config, "preferences")
    for group in PREFERENCE_GROUPS:
        answers.update(section_of(preferences, group))
    for key, settings in section_of(config, "modules").items():
        if key in MODULES and isinstance(settings, dict):
            answers[key] = settings.get("enabled", False)
    return answers


# Merges the answers in and keeps every setting this screen does not manage
def build_config(config, answers):
    profile = section_of(config, "profile")
    preferences = section_of(config, "preferences")
    modules = section_of(config, "modules")

    # Remove keys that older versions stored in the profile
    old_keys = ["name", "activities", "routines", "intelligence", "scheduling"]
    for key in old_keys + [k for keys in PREFERENCE_GROUPS.values() for k in keys]:
        profile.pop(key, None)

    profile.update({key: answers[key] for key in PROFILE_KEYS})
    for group, keys in PREFERENCE_GROUPS.items():
        preferences[group] = {**section_of(preferences, group),
                              **{key: answers[key] for key in keys}}
    for key in MODULES:
        modules[key] = {**section_of(modules, key), "enabled": bool(answers[key])}

    return {**config, "version": 2, "profile": profile, "preferences": preferences,
            "modules": modules, "onboarding_complete": True}


# Data and the "complete" flag are written together, or not at all
def save_config(answers):
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config, damaged = read_config()  # OSError here stops us overwriting unread data
    data = build_config(config, answers)

    if damaged:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(config_path, config_path.with_suffix(f".{stamp}.corrupt"))
    elif config_path.exists():
        shutil.copy2(config_path, config_path.with_suffix(".bak"))

    temp = config_path.with_suffix(".tmp")
    try:
        with temp.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, config_path)
    finally:
        temp.unlink(missing_ok=True)
    return data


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
    answers = answers_from(load_config())
    saved = {}              # the config that was written
    for _, _, fields in SECTIONS:
        for key, kind, _, extra in fields:
            default = extra[0] if kind == "choice" else extra if kind in ("switch", "time") else ""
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
    logos = {}              # animation frames, loaded when first needed
    logo_state = "idle"
    frame_index = 0
    busy = False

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
        for name in list(jobs):
            cancel(name)
        for key, binding in (("<Return>", return_binding), ("<Escape>", escape_binding)):
            try:
                polaris.unbind(key, binding)
            except tkinter.TclError:
                pass  # The window is already closing

    # --- Interface helpers ---
    def label(parent, text="", size=14, color=WHITE, bold=False, font=FONT, **options):
        return customtkinter.CTkLabel(
            parent, text=text, text_color=color,
            font=(font, size, "bold" if bold else "normal"), **options
        )

    def box(parent, color="transparent", **options):
        return customtkinter.CTkFrame(parent, fg_color=color, **options)

    # --- Layout ---
    frame = box(polaris, BG, corner_radius=0)
    frame.place(relx=0, rely=0, relwidth=1, relheight=1)

    # Header
    header = box(frame)
    header.pack(fill="x", padx=30, pady=(18, 8))
    label(header, "P.O.L.A.R.I.S.", 20, bold=True).pack(side="left")
    label(header, "  //  CALIBRATION", 12, CYAN, font=MONO).pack(side="left")
    clock = label(header, "", 12, SOFT, font=MONO)
    clock.pack(side="right")

    progress = customtkinter.CTkProgressBar(frame, height=3, progress_color=CYAN, fg_color=LINE)
    progress.pack(fill="x", padx=30)

    # Footer is packed before the body so it can never be pushed off screen
    footer = box(frame)
    footer.pack(side="bottom", fill="x", padx=30, pady=18)
    label(footer, FOOTER, 11, DIM).pack(side="left")

    body = box(frame)
    body.pack(fill="both", expand=True, padx=30, pady=(16, 0))

    # Sidebar with the step tracker
    sidebar = box(body, PANEL, width=210, border_width=1, border_color=LINE)
    sidebar.pack(side="left", fill="y", padx=(0, 20))
    sidebar.pack_propagate(False)
    logo_label = label(sidebar, "")
    logo_label.pack(pady=(18, 4))
    status = label(sidebar, "ONLINE", 11, CYAN, font=MONO)
    status.pack(pady=(0, 12))
    step_rows = []
    for title, _, _ in SECTIONS:
        row = label(sidebar, "", 12, DIM, font=MONO, anchor="w")
        row.pack(fill="x", padx=18)
        step_rows.append(row)

    main = box(body)
    main.pack(side="left", fill="both", expand=True)
    title_label = label(main, "", 30, bold=True, anchor="w")
    title_label.pack(fill="x")
    speech = label(main, "", 14, CYAN, font=MONO, anchor="nw", justify="left",
                   height=48, wraplength=640)
    speech.pack(fill="x", pady=(4, 10))
    card_holder = None      # replaced on every step, so each one starts at the top
    card = None

    def new_card():
        nonlocal card_holder, card
        if card_holder is not None:
            card_holder.destroy()
        card_holder = box(main)
        card_holder.pack(fill="both", expand=True)
        card = customtkinter.CTkScrollableFrame(
            card_holder, fg_color=PANEL, border_width=1, border_color=LINE,
            scrollbar_button_color=LINE, scrollbar_button_hover_color=PURPLE
        )
        card.pack(fill="both", expand=True)

    # --- Animation ---
    def get_logo(state):
        if state not in logos:
            images = []
            try:
                with Image.open(logo_dir / f"polaris_{state}.webp") as source:
                    for picture in ImageSequence.Iterator(source):
                        small = picture.convert("RGBA").resize((240, 240), Image.Resampling.LANCZOS)
                        images.append(customtkinter.CTkImage(small, small, size=(120, 120)))
            except OSError:
                pass  # The screen still works without the logo
            logos[state] = images
        return logos[state]

    def animate_logo():
        nonlocal frame_index
        images = get_logo(logo_state)
        if images:
            frame_index = (frame_index + 1) % len(images)
            logo_label.configure(image=images[frame_index])
        zone = None
        if answers["timezone"]:
            try:
                zone = ZoneInfo(answers["timezone"])
            except (KeyError, ValueError, OSError):
                pass
        pattern = "%H:%M:%S" if answers["time_format"] == "24-hour" else "%I:%M:%S %p"
        clock.configure(text=datetime.now(zone).strftime("%a %d %b  " + pattern).upper())
        schedule("logo", 50, animate_logo)

    def set_state(state, text):
        nonlocal logo_state
        logo_state = state
        status.configure(text=text)

    # Types the message out while the logo "speaks"
    def say(message, count=0):
        if count == 0:
            cancel("type")
            set_state("speaking", "SPEAKING")
        speech.configure(text=message[:count] + "\u258c")
        if count < len(message):
            schedule("type", 22, say, message, count + 1)
        else:
            speech.configure(text=message)
            set_state("idle", "ONLINE")

    # --- Fields and summary ---
    def add_field(key, kind, text, extra):
        row = box(card)
        row.pack(fill="x", padx=18, pady=9)
        value = answers[key]

        if kind == "switch":
            variable = customtkinter.BooleanVar(value=bool(value))
            customtkinter.CTkSwitch(
                row, text=text, variable=variable, progress_color=PURPLE,
                text_color=WHITE, font=(FONT, 14)
            ).pack(anchor="w")
            getters[key] = variable.get
            return

        label(row, text, 13, SOFT).pack(anchor="w", pady=(0, 4))

        if kind == "choice":
            widget = customtkinter.CTkSegmentedButton(
                row, values=extra, selected_color=PURPLE, selected_hover_color=HOVER,
                fg_color=LINE, unselected_color=LINE, unselected_hover_color=HOVER
            )
            widget.set(value if value in extra else extra[0])
            getters[key] = widget.get
        elif kind == "text":
            widget = customtkinter.CTkTextbox(
                row, height=150, fg_color=BG, border_width=1, border_color=LINE, font=(FONT, 14)
            )
            widget.insert("1.0", value)
            getters[key] = lambda: widget.get("1.0", "end").strip()
        else:
            widget = customtkinter.CTkEntry(
                row, height=36, fg_color=BG, border_color=LINE, font=(FONT, 14),
                placeholder_text=extra if kind == "entry" else "HH:MM"
            )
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
    def show_step():
        title, message, fields = SECTIONS[step]
        getters.clear()
        new_card()

        title_label.configure(text=title)
        progress.set((step + 1) / TOTAL_STEPS)
        for i, row in enumerate(step_rows):
            mark = "\u2713" if i < step else "\u25b6" if i == step else "\u00b7"
            row.configure(text=f"{mark}  {SECTIONS[i][0]}",
                          text_color=CYAN if i < step else WHITE if i == step else DIM)

        for field in fields:
            add_field(*field)
        if title == "Welcome":
            label(card, "I'll ask about you, your goals and your day.\n"
                        "Press Enter to continue, or Esc to go back.",
                  15, SOFT, justify="left").pack(anchor="w", padx=18, pady=24)
        if title == "Completion":
            show_summary()

        back_button.configure(state="normal" if step else "disabled")
        next_button.configure(text="Initialize" if step == TOTAL_STEPS - 1 else "Continue")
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
            on_complete(saved)

    def next_step(event=None):
        nonlocal step, busy
        # Enter adds a new line inside the goals box
        if event is not None and event.widget.winfo_class() == "Text":
            return
        if busy:
            return
        warning = collect()
        if warning:
            say(warning)
        elif step < TOTAL_STEPS - 1:
            step += 1
            show_step()
        else:
            try:
                saved.update(save_config(answers))
            except (OSError, TypeError, ValueError):
                say("I couldn't save your profile. Check the data folder and try again.")
                return
            busy = True
            back_button.configure(state="disabled")
            next_button.configure(state="disabled")
            say(f"Welcome aboard, {answers['display_name']}. Bringing your systems online...")
            schedule("think", 1900, set_state, "thinking", "INITIALIZING")
            schedule("done", 3800, finish)

    def previous_step(event=None):
        nonlocal step
        if step and not busy:
            collect()
            step -= 1
            show_step()

    next_button = customtkinter.CTkButton(
        footer, text="Continue", width=140, height=38, fg_color=PURPLE,
        hover_color=HOVER, font=(FONT, 13, "bold"), command=next_step
    )
    next_button.pack(side="right")
    back_button = customtkinter.CTkButton(
        footer, text="Back", width=100, height=38, fg_color="transparent", border_width=1,
        border_color=LINE, hover_color=PANEL, font=(FONT, 13), command=previous_step
    )
    back_button.pack(side="right", padx=10)

    return_binding = polaris.bind("<Return>", next_step, add=True)
    escape_binding = polaris.bind("<Escape>", previous_step, add=True)

    frame.bind("<Destroy>", cleanup, add=True)
    animate_logo()
    show_step()
    return frame