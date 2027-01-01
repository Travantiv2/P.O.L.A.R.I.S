# Imports
import math
import random
import tkinter
from typing import Callable, Literal
from PIL import Image, ImageSequence, ImageTk

BG, GRID, LINE = "#03040C", "#0B0F24", "#27306A"
CYAN, PURPLE, WHITE, DIM = "#7FE3FF", "#8B5CFF", "#F6F2FF", "#5A6190"
MONO, FONT = "Consolas", "Segoe UI"


# The animated heads-up display. Everything is drawn on a 1000 x 650 grid and scaled to fit
class HUD(tkinter.Canvas):
    def __init__(self, parent, logo_dir, steps, modules, info):
        super().__init__(parent, bg=BG, highlightthickness=0)
        self.logo_dir, self.steps, self.modules = logo_dir, steps, modules
        self.info = info        # returns (clock text, operator name, enabled module keys)
        self.step, self.tick, self.state = 0, 0, "idle"
        self.title, self.speech, self.status = "", "", "ONLINE"
        self.size, self.job, self.logos = (0, 0), None, {}
        self.booting: tuple[int, Callable[[], None]] | None = None
        random.seed(7)
        self.stars = [(random.uniform(0, 1000), random.uniform(60, 600), random.uniform(.2, .9))
                      for _ in range(45)]
        self.bind("<Configure>", self.redraw)
        self.animate()

    # --- Scaling helpers ---
    def xy(self, *points):
        return [v * (self.sx if i % 2 == 0 else self.sy) for i, v in enumerate(points)]

    def words(self, x, y, text="", size=11, color=CYAN, font=MONO,
              anchor: Literal["w", "e", "center", "nw"] = "w", **options):
        return self.create_text(*self.xy(x, y), text=text, fill=color, anchor=anchor,
                                font=(font, -max(8, int(size * self.s))), **options)

    def ring(self, radius, color, width=1, extent=359.9, start: float = 0):
        cx, cy, r = 155 * self.sx, 200 * self.sy, radius * self.s
        return self.create_arc(cx - r, cy - r, cx + r, cy + r, start=start, extent=extent,
                               style="arc", outline=color, width=max(1, width * self.s))

    # Panel with cut corners and bright brackets
    def panel(self, x1, y1, x2, y2, cut=16):
        self.create_polygon(self.xy(x1 + cut, y1, x2, y1, x2, y2 - cut, x2 - cut, y2,
                                    x1, y2, x1, y1 + cut), fill="", outline=LINE)
        for points in ((x1, y1 + cut + 18, x1, y1 + cut, x1 + cut, y1, x1 + cut + 40, y1),
                       (x2, y2 - cut - 18, x2, y2 - cut, x2 - cut, y2, x2 - cut - 40, y2)):
            self.create_line(self.xy(*points), fill=CYAN, width=2)

    # --- Static artwork, redrawn only when the window size changes ---
    def redraw(self, event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 50 or (w, h) == self.size:
            return
        self.size, self.sx, self.sy = (w, h), w / 1000, h / 650
        self.s = min(self.sx, self.sy)
        self.logos.clear()
        self.delete("all")

        for x in range(0, 1001, 40):
            self.create_line(self.xy(x, 0, x, 650), fill=GRID)
        for y in range(0, 651, 40):
            self.create_line(self.xy(0, y, 1000, y), fill=GRID)
        self.dots = [self.create_oval(0, 0, 0, 0, fill=LINE, outline="") for _ in self.stars]
        self.scan = self.create_line(0, 0, 0, 0, fill="#13224A", width=2)

        # Header
        self.words(22, 27, "P.O.L.A.R.I.S.", 21, WHITE, FONT)
        self.words(190, 28, "// CALIBRATION PROTOCOL", 11)
        self.operator = self.words(520, 28, color=DIM)
        self.clock = self.words(978, 28, color=WHITE, anchor="e")
        self.create_line(self.xy(20, 50, 420, 50, 434, 60, 980, 60), fill=LINE)
        self.progress = self.create_line(0, 0, 0, 0, fill=CYAN, width=3)

        # Reactor: rings, module nodes and step segments around the logo
        self.ring(122, LINE)
        self.ring(76, LINE)
        self.spinners = [(self.ring(r, color, width, extent, start), speed, start)
                         for r, color, width, extent, start, speed in (
                             (112, CYAN, 2, 70, 0, 2.0), (112, CYAN, 2, 70, 180, 2.0),
                             (101, PURPLE, 5, 130, 40, -1.2), (83, PURPLE, 2, 45, 0, 3.4),
                             (83, CYAN, 2, 25, 150, 3.4))]
        self.segments = [self.ring(92, LINE, 5, 360 / len(self.steps) - 6,
                                   90 - (i + 1) * 360 / len(self.steps) + 3)
                         for i in range(len(self.steps))]
        self.nodes = {}
        for i, key in enumerate(self.modules):
            a = math.tau * i / len(self.modules)
            x, y = 155 * self.sx + 122 * self.s * math.cos(a), 200 * self.sy + 122 * self.s * math.sin(a)
            r = 4 * self.s
            self.nodes[key] = self.create_oval(x - r, y - r, x + r, y + r, fill=BG, outline=DIM)
        self.logo = self.create_image(*self.xy(155, 200))
        self.status_text = self.words(155, 338, size=12, anchor="center")

        # Step list
        self.create_line(self.xy(38, 362, 38, 572), fill=LINE)
        self.rows = []
        for i, name in enumerate(self.steps):
            y = 362 + i * 30
            node = self.create_polygon(self.xy(38, y - 6, 44, y, 38, y + 6, 32, y), outline=LINE)
            self.rows.append((node, self.words(56, y, f"{i + 1:02}  {name.upper()}")))

        # Title, speech, voice waveform and content panel
        self.title_text = self.words(315, 94, size=30, color=WHITE, font=FONT)
        self.speech_text = self.words(316, 122, size=13, anchor="nw", width=520 * self.sx)
        self.wave = [self.create_line(0, 0, 0, 0, fill=PURPLE, width=2) for _ in range(24)]
        self.panel(308, 168, 982, 570)
        self.words(22, 622, "\u00a9 P.O.L.A.R.I.S.", 11, DIM)
        self.words(315, 622, "[ENTER] CONTINUE    [ESC] BACK", 10, DIM)
        self.refresh()

    # --- Updates ---
    def refresh(self):
        if not self.size[0]:
            return
        self.itemconfigure(self.title_text, text=self.title)
        self.itemconfigure(self.speech_text, text=self.speech)
        self.itemconfigure(self.status_text, text=f"\u25c9 {self.status}")
        self.coords(self.progress, *self.xy(20, 50, 20 + 400 * (self.step + 1) / len(self.steps), 50))
        for i, (node, text) in enumerate(self.rows):
            color = CYAN if i < self.step else WHITE if i == self.step else DIM
            self.itemconfigure(node, fill=color if i <= self.step else BG)
            self.itemconfigure(text, fill=color)
            self.itemconfigure(self.segments[i], outline=CYAN if i <= self.step else LINE)

    def show(self, title=None, speech=None, step=None, state=None, status=None):
        for name, value in (("title", title), ("speech", speech), ("step", step),
                            ("state", state), ("status", status)):
            if value is not None:
                setattr(self, name, value)
        self.refresh()

    # Short start-up sequence that covers the screen, then calls done()
    def boot(self, done):
        self.booting = (self.tick, done)

    def draw_boot(self):
        if self.booting is None:
            return
        start, done = self.booting
        age = self.tick - start
        self.delete("boot")
        if age > 55:
            self.booting = None
            done()
            return
        self.create_rectangle(0, 0, *self.size, fill=BG, outline="", tags="boot")
        lines = ["LOADING INTERFACE", "READING LOCAL PROFILE", "STARTING CALIBRATION"]
        for i, line in enumerate(lines[:1 + age // 14]):
            self.words(360, 270 + i * 28, f"> {line}", 14, tags="boot")
        self.words(500, 210, "P.O.L.A.R.I.S.", 34, WHITE, FONT, "center", tags="boot")
        self.create_line(self.xy(360, 380, 640, 380), fill=LINE, width=4, tags="boot")
        self.create_line(self.xy(360, 380, 360 + 280 * age / 55, 380), fill=CYAN, width=4, tags="boot")

    def frames(self):
        if self.state not in self.logos:
            side = max(20, int(145 * self.s))
            try:
                with Image.open(self.logo_dir / f"polaris_{self.state}.webp") as source:
                    self.logos[self.state] = [
                        ImageTk.PhotoImage(f.convert("RGBA").resize((side, side), Image.Resampling.LANCZOS),
                                           master=self)
                        for f in ImageSequence.Iterator(source)]
            except OSError:
                self.logos[self.state] = []  # Still works without the logo
        return self.logos[self.state]

    def animate(self):
        self.tick += 1
        if self.size[0]:
            t = self.tick
            for item, speed, start in self.spinners:
                self.itemconfigure(item, start=(start + t * speed) % 360)
            for dot, (x, y, speed) in zip(self.dots, self.stars):
                y = 60 + (y - 60 - t * speed) % 540
                self.coords(dot, *self.xy(x, y, x + 2, y + 2))
            y = 60 + (t * 3) % 590
            self.coords(self.scan, *self.xy(0, y, 1000, y))
            loud = {"speaking": 20, "thinking": 9}.get(self.state, 2)
            for i, bar in enumerate(self.wave):
                height = 1 + loud * abs(math.sin(t * .35 + i * .8) * math.sin(t * .11 + i * .3))
                x = 860 + i * 5
                self.coords(bar, *self.xy(x, 122 - height, x, 122 + height))

            clock, name, enabled = self.info()
            self.itemconfigure(self.clock, text=clock)
            self.itemconfigure(self.operator, text=f"OPERATOR: {(name or 'UNKNOWN').upper()[:16]}"
                               f"   MODULES: {len(enabled)}/{len(self.modules)}")
            for key, node in self.nodes.items():
                self.itemconfigure(node, fill=CYAN if key in enabled else BG)
            images = self.frames()
            if images:
                self.itemconfigure(self.logo, image=images[(t * 2 // 3) % len(images)])
            if self.booting:
                self.draw_boot()
        self.job = self.after(33, self.animate)

    def stop(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None