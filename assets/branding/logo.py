# Imports
from math import cos, sin, radians
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter

# Rendering quality
SCALE = 4

# Canvas dimensions
WIDTH = 1000
HEIGHT = 1000
SIZE = (WIDTH * SCALE, HEIGHT * SCALE)

# Color palette (mostly purple, with soft accents)
DEEP = "#3B1C8C"
PURPLE = "#7547E8"
VIOLET = "#9B6DFF"
LAVENDER = "#C9B3FF"
PINK = "#E58BEA"
BLUE = "#6C83FF"
CYAN = "#7FE3FF"
WHITE = "#F6F2FF"

# Creates a high-resolution transparent canvas
canvas = Image.new("RGBA", SIZE, (0, 0, 0, 0))

# Creates the drawing tool
draw = ImageDraw.Draw(canvas)


# Scales coordinates for high-resolution drawing
def scale_points(points):
    return [(x * SCALE, y * SCALE) for x, y in points]


# Finds a point around the center (0 degrees is north)
def around(angle, radius):
    a = radians(angle - 90)
    return (500 + radius * cos(a), 500 + radius * sin(a))


# Box for a circle around the center
def circle_box(radius):
    low, high = (500 - radius) * SCALE, (500 + radius) * SCALE
    return (low, low, high, high)


# Draws a line that fades in like a comet tail
def fading_arc(radius, start, length, color, width):
    rgb = ImageColor.getrgb(color)
    steps = 90
    for i in range(steps):
        a = start + length * i / steps
        alpha = int(255 * ((i + 1) / steps) ** 1.6)
        draw.arc(circle_box(radius), a - 90, a - 90 + length / steps + 0.4,
                 fill=rgb + (alpha,), width=width * SCALE)


# Draws a glowing dot
def orb(angle, radius, size, color):
    x, y = around(angle, radius)
    for extra, fill in [(size * 0.6, color), (0, WHITE)]:
        r = size * 0.5 + extra
        draw.ellipse(scale_points([(x - r, y - r), (x + r, y + r)]), fill=fill)


# Draw the fading comet rings
for radius, start, length, color, width in [
    (455, 20, 150, VIOLET, 9), (455, 200, 150, PURPLE, 9),
    (432, 110, 110, PINK, 4), (432, 290, 110, CYAN, 4),
    (330, 60, 260, LAVENDER, 4), (295, 240, 250, PURPLE, 10),
]:
    fading_arc(radius, start, length, color, width)
    orb((start + length) % 360, radius - width / 2, width + 3, color)

# Draw the tick marks
for angle in range(0, 360, 3):
    if min(angle % 90, 90 - angle % 90) > 6:
        end = 412 if angle % 15 == 0 else 402
        draw.line(scale_points([around(angle, 392), around(angle, end)]),
                  fill=VIOLET, width=3 * SCALE)

# Draw the segmented reactor ring
for i in range(48):
    if i % 12:
        color = [DEEP, PURPLE, VIOLET, PURPLE][i % 4]
        draw.arc(circle_box(372), i * 7.5 - 92.6, i * 7.5 - 87.4,
                 fill=color, width=22 * SCALE)

# Draw two tilted orbits for a space feel
for tilt, color in [(32, LAVENDER), (-32, PINK)]:
    orbit = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(orbit).ellipse(
        scale_points([(130, 390), (870, 610)]), outline=color, width=3 * SCALE
    )
    canvas.alpha_composite(orbit.rotate(tilt, resample=Image.Resampling.BICUBIC))

# Draw the faceted Polaris star: angle, length, light side, dark side
for angle, length, light, dark in [
    (22.5, 175, VIOLET, DEEP), (67.5, 175, VIOLET, DEEP),
    (112.5, 175, VIOLET, DEEP), (157.5, 175, VIOLET, DEEP),
    (202.5, 175, VIOLET, DEEP), (247.5, 175, VIOLET, DEEP),
    (292.5, 175, VIOLET, DEEP), (337.5, 175, VIOLET, DEEP),
    (45, 250, PINK, PURPLE), (135, 250, PINK, PURPLE),
    (225, 250, PINK, PURPLE), (315, 250, PINK, PURPLE),
    (90, 355, LAVENDER, PURPLE), (270, 355, LAVENDER, PURPLE),
    (180, 385, LAVENDER, PURPLE), (0, 482, WHITE, VIOLET),
]:
    center, tip = (500, 500), around(angle, length)
    waist = 34 if angle % 45 else 62
    draw.polygon(scale_points([center, around(angle - 45, waist), tip]), fill=light)
    draw.polygon(scale_points([center, tip, around(angle + 45, waist)]), fill=dark)

# Create the central crystal
draw.polygon(scale_points([(500, 438), (562, 500), (500, 562), (438, 500)]), fill=DEEP)
draw.polygon(scale_points([(500, 450), (550, 500), (500, 550), (450, 500)]), fill=LAVENDER)
draw.polygon(scale_points([(500, 450), (550, 500), (500, 500)]), fill=WHITE)
draw.polygon(scale_points([(500, 500), (500, 550), (450, 500)]), fill=VIOLET)

# Create the innermost energy core
orb(0, 0, 24, CYAN)

# Scatter some sparkles
for angle, radius, size in [(38, 215, 16), (118, 250, 10), (250, 225, 13),
                            (318, 480, 18), (142, 485, 12)]:
    x, y = around(angle, radius)
    thin = size * 0.18
    draw.polygon(scale_points([
        (x, y - size), (x + thin, y - thin), (x + size, y), (x + thin, y + thin),
        (x, y + size), (x - thin, y + thin), (x - size, y), (x - thin, y - thin)
    ]), fill=LAVENDER)


# Makes a soft glow from a copy of the artwork
def make_glow(image, blur, strength):
    soft = image.convert("RGBa").filter(ImageFilter.GaussianBlur(blur * SCALE))
    soft = soft.convert("RGBA")
    soft.putalpha(ImageChops.multiply(
        soft.getchannel("A"), Image.new("L", SIZE, int(255 * strength))
    ))
    return soft


# Layer the glows behind the artwork
final = make_glow(canvas, 28, 0.75)
final.alpha_composite(make_glow(canvas, 8, 0.65))
final.alpha_composite(canvas)

# Resize using high-quality antialiasing
final = final.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)

# Save the finished logo
final.save("polaris_logo.png")