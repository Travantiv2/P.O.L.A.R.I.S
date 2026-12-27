# Imports
from PIL import Image, ImageDraw

# Creates the canvas
canvas = Image.new("RGB", (500, 500), (0, 0, 0, 0))
# Creates the drawing tool for canvas
draw = ImageDraw.Draw(canvas)

# Draw the eight-point Polaris star
draw.polygon(
    [
        (250, 100),  # North
        (270, 210),
        (315, 185),  # Northeast
        (290, 230),
        (400, 250),  # East
        (290, 270),
        (315, 315),  # Southeast
        (270, 290),
        (250, 400),  # South
        (230, 290),
        (185, 315),  # Southwest
        (210, 270),
        (100, 250),  # West
        (210, 230),
        (185, 185),  # Northwest
        (230, 210)
    ],
    fill="#7547E8"
)

canvas.save("polaris_logo.png")