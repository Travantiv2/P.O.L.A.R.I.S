# Imports
from PIL import Image, ImageDraw

# Rendering quality
SCALE = 4

# Canvas dimensions
WIDTH = 500
HEIGHT = 500

# Creates a high-resolution transparent canvas
canvas = Image.new(
    "RGBA",
    (WIDTH * SCALE, HEIGHT * SCALE),
    (0, 0, 0, 0)
)

# Creates the drawing tool
draw = ImageDraw.Draw(canvas)


# Scales coordinates for high-resolution drawing
def scale_points(points):
    return [
        (x * SCALE, y * SCALE)
        for x, y in points
    ]



# Draw the eight-point Polaris star
draw.polygon(
    scale_points([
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
    ]),
    fill="#7547E8"
)

# Create the central crystal
draw.polygon(
    scale_points([
        (250, 210),
        (285, 250),
        (250, 290),
        (215, 250)
    ]),
    fill="#B49AFF"
)

# Create the innermost energy core
draw.ellipse(
    tuple(
        value * SCALE
        for value in (240, 240, 260, 260)
    ),
    fill="#72DFFF"
)


# Resize using high-quality antialiasing
canvas = canvas.resize(
    (WIDTH, HEIGHT),
    Image.Resampling.LANCZOS
)

# Save the finished logo
canvas.save("polaris_logo.png")
