# Imports
from PIL import Image, ImageDraw

# Creates the canvas
canvas = Image.new("RGB", (500, 500), (0, 0, 0, 0))
# Creates the drawing tool for canvas
draw = ImageDraw.Draw(canvas)
canvas.save("polaris_logo.png")