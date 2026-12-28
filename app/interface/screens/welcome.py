# Imports
import customtkinter
from PIL import Image, ImageSequence
from pathlib import Path


project_root = Path(__file__).resolve().parents[3]
logo_path = project_root / "assets" / "branding" / "logo" / "polaris_idle.webp"


def create_welcome_screen(polaris):

    # Load the animated logo
    logo = Image.open(logo_path)

    # Extract the animation frames
    logo_frames = []

    for image in ImageSequence.Iterator(logo):
        logo_frames.append(image.copy())

    # Create the image object
    logo_image = customtkinter.CTkImage(
        light_image=logo_frames[0],
        dark_image=logo_frames[0],
        size=(300, 300)
    )

    # Create the welcome screen background
    frame = customtkinter.CTkFrame(
        polaris,
        width=800,
        height=500
    )

    # Create the logo display
    logo_label = customtkinter.CTkLabel(
        frame,
        text="",
        image=logo_image
    )

    # Display the widgets
    frame.place(relwidth=1, relheight=1)
