# Imports
import threading
from pathlib import Path
from time import monotonic

import customtkinter
from PIL import Image, ImageSequence


project_root = Path(__file__).resolve().parents[3]
logo_path = project_root / "assets" / "branding" / "logo" / "polaris_idle.webp"

LOGO_SIZE = (140, 140)
FOOTER = "\u00a9 P.O.L.A.R.I.S."  # small grey text at the bottom
TICK_MS = 33          # how often the screen updates
LOGO_FRAME_S = 0.05   # your logo was generated at 20 FPS

# Text timing in seconds
FADE_S = 1.2
HOLD_S = 2.2
PAUSE_S = 0.3

MESSAGES = [
    "Hello! I am P.O.L.A.R.I.S",
    "Your Personal Operating Layer for Activities,\n"
    "Routines, Intelligence, and Scheduling.",
    "I'm here to help you navigate your potential.",
    "Click anywhere to get started\nor say \u201cPolaris, start\u201d",
]


# Blends from black (0) to white (1), which looks like a fade on a black screen
def fade_color(amount):
    amount = max(0.0, min(1.0, amount))
    amount = amount * amount * (3 - 2 * amount)  # ease in and out
    level = int(255 * amount)
    return f"#{level:02x}{level:02x}{level:02x}"


# Works out which message to show and how visible it is
def message_at(elapsed):
    cycle = FADE_S + HOLD_S + FADE_S + PAUSE_S
    last = len(MESSAGES) - 1
    index = min(int(elapsed // cycle), last)
    local = elapsed - index * cycle

    if local < FADE_S:
        return index, local / FADE_S

    # The last message stays on screen
    if index == last or local < FADE_S + HOLD_S:
        return index, 1.0

    return index, 1.0 - (local - FADE_S - HOLD_S) / FADE_S


def create_welcome_screen(polaris, on_start=None):

    # Prepare every frame once, so nothing is rebuilt during playback
    with Image.open(logo_path) as logo:
        logo_images = []

        for frame_image in ImageSequence.Iterator(logo):
            # Shrink with a high-quality filter (2x keeps it sharp on scaled displays)
            picture = frame_image.convert("RGBA").resize(
                (LOGO_SIZE[0] * 2, LOGO_SIZE[1] * 2), Image.Resampling.LANCZOS
            )
            logo_images.append(customtkinter.CTkImage(
                light_image=picture, dark_image=picture, size=LOGO_SIZE
            ))

    # Create the welcome screen background
    frame = customtkinter.CTkFrame(polaris, fg_color="black", corner_radius=0)
    frame.place(relx=0, rely=0, relwidth=1, relheight=1)

    logo_label = customtkinter.CTkLabel(frame, text="", image=logo_images[0])
    logo_label.place(relx=0.5, rely=0.47, anchor="center")

    text_label = customtkinter.CTkLabel(
        frame,
        text="",
        text_color="black",
        font=("Segoe UI", 17),
        justify="center",
    )
    text_label.place(relx=0.5, rely=0.70, anchor="center")

    footer_label = customtkinter.CTkLabel(
        frame, text=FOOTER, text_color="#777777", font=("Segoe UI", 12)
    )
    footer_label.place(relx=0.5, rely=0.945, anchor="center")

    # Voice code on another thread can safely set this
    start_requested = threading.Event()
    start_time = monotonic()
    shown = {"logo": 0, "message": None, "color": None}
    job = None

    def start(event=None):
        if job is not None:
            frame.after_cancel(job)

        frame.destroy()

        if on_start:
            on_start()

    def animate():
        nonlocal job

        if start_requested.is_set():
            job = None
            start()
            return

        elapsed = monotonic() - start_time

        # Logo
        logo_index = int(elapsed / LOGO_FRAME_S) % len(logo_images)
        if logo_index != shown["logo"]:
            logo_label.configure(image=logo_images[logo_index])
            shown["logo"] = logo_index

        # Text (only updated when something actually changes)
        message_index, visibility = message_at(elapsed)
        color = fade_color(visibility)
        if (message_index, color) != (shown["message"], shown["color"]):
            text_label.configure(text=MESSAGES[message_index], text_color=color)
            shown["message"], shown["color"] = message_index, color

        job = frame.after(TICK_MS, animate)

    # Click anywhere to continue
    for widget in (frame, logo_label, text_label, footer_label):
        widget.bind("<Button-1>", start)

    # For your voice command: call frame.request_start()
    #frame.request_start = start_requested.set

    animate()
    return frame