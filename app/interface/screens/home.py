# The home screen, drawn on a 1000 x 650 grid
import math
import random
import tkinter
from datetime import datetime
from pathlib import Path
from typing import Literal

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageSequence, ImageTk

from app.storage.database import close, connect, initialize_database

LOGOS = Path(__file__).resolve().parents[3] / "assets" / "branding" / "logo"
BG, LINE, PURPLE, CYAN, WHITE, DIM = "#03040C", "#27306A", "#8B5CFF", "#7FE3FF", "#F6F2FF", "#8D96C8"
ICONS = {"scheduling": "\u25a6", "learning": "\u270e", "coding": "</>", "languages": "\u6587",
         "budgeting": "$", "fitness": "\u2665", "routines": "\u21bb", "personal_goals": "\u25ce"}


def read_data():
    initialize_database()
    db = connect()
    try:
        row = db.execute("SELECT display_name FROM profile WHERE id = 1").fetchone()
        modules = [r["key"] for r in db.execute("SELECT key FROM modules WHERE enabled = 1")]
        tasks = db.execute("SELECT COUNT(*) FROM tasks WHERE status IN ('open', 'in_progress')").fetchone()[0]
        return (row["display_name"] if row else "") or "there", modules, tasks
    finally:
        close(db)


class Home(tkinter.Canvas):
    def __init__(self, window, nav):
        super().__init__(window, bg=BG, highlightthickness=0)
        self.nav, self.tick, self.job, self.size = nav, 0, None, None
        self.name, self.modules, self.tasks = read_data()
        self.message = f"I'm ready when you are. Open tasks: {self.tasks}."
        self.entry = ctk.CTkEntry(self, placeholder_text="Type a command, like \u201copen coding\u201d",
                                  fg_color="#080B1C", border_width=0, font=("Segoe UI", 14))
        self.entry.place(relx=0.13, rely=0.915, relwidth=0.52, anchor="w")
        self.entry.bind("<Return>", self.command)
        self.bind("<Configure>", self.draw)
        self.bind("<Destroy>", self.stop, add=True)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.animate()

    def p(self, x, y):
        return x * self.sx, y * self.sy

    def text(self, x, y, value, size, color=WHITE, style="normal",
             anchor: Literal["nw", "n", "ne", "w", "center", "e", "sw", "s", "se"] = "w",
             font="Segoe UI", **options):
        return self.create_text(*self.p(x, y), text=value, fill=color, anchor=anchor,
                                font=(font, -max(8, int(size * self.s)), style), **options)

    def circle(self, x, y, r, **options):
        cx, cy = self.p(x, y)
        r *= self.s
        return self.create_oval(cx - r, cy - r, cx + r, cy + r, **options)

    # A clickable circle that lights up under the mouse
    def orb_button(self, x, y, r, icon, caption, action, tag):
        ring = self.circle(x, y, r, outline=PURPLE, width=2, fill="#0B0E24", tags=tag)
        self.text(x, y, icon, r * .8, CYAN, anchor="center", tags=tag)
        self.text(x, y + r + 14, caption, 12, DIM, anchor="center", tags=tag)

        def hover(on):
            self.itemconfigure(ring, outline=CYAN if on else PURPLE, width=4 if on else 2)
            self.configure(cursor="hand2" if on else "")

        self.tag_bind(tag, "<Enter>", lambda e: hover(True))
        self.tag_bind(tag, "<Leave>", lambda e: hover(False))
        self.tag_bind(tag, "<Button-1>", lambda e: self.after_idle(action))

    def backdrop(self, w, h):
        image = Image.new("RGB", (200, 130), BG)
        draw = ImageDraw.Draw(image)
        draw.ellipse((105, 10, 195, 95), fill="#1B1250")
        draw.ellipse((120, 30, 160, 65), fill="#33207A")
        image = image.filter(ImageFilter.GaussianBlur(14)).resize((w, h), Image.Resampling.BICUBIC)
        draw = ImageDraw.Draw(image)
        random.seed(3)
        for _ in range(170):
            x, y = random.randrange(w), random.randrange(h)
            draw.point((x, y), fill=random.choice((DIM, WHITE, PURPLE)))
        return ImageTk.PhotoImage(image, master=self)

    def load(self, name, side):
        try:
            with Image.open(LOGOS / name) as source:
                return [ImageTk.PhotoImage(f.convert("RGBA").resize((side, side), Image.Resampling.LANCZOS),
                                           master=self) for f in ImageSequence.Iterator(source)]
        except OSError:
            return []

    def draw(self, event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 100 or (w, h) == self.size:
            return
        self.size, self.sx, self.sy = (w, h), w / 1000, h / 650
        self.s = min(self.sx, self.sy)
        self.delete("all")
        self.back = self.backdrop(w, h)
        self.create_image(0, 0, image=self.back, anchor="nw")
        self.create_polygon(*(v for x, y in ((24, 10), (976, 10), (990, 24), (990, 626), (976, 640),
                                             (24, 640), (10, 626), (10, 24)) for v in self.p(x, y)),
                            fill="", outline=LINE, width=2)

        self.mark = self.load("polaris_logo.png", int(58 * self.s))
        if self.mark:
            self.create_image(*self.p(58, 52), image=self.mark[0])
        self.text(96, 52, "P.O.L.A.R.I.S.", 22, CYAN)
        self.clock = self.text(42, 130, "", 46)
        self.day = self.text(44, 172, "", 16, DIM)
        self.create_line(*self.p(46, 205), *self.p(46, 262), fill=PURPLE, width=4)
        self.greet = self.text(62, 218, "", 28, style="italic", font="Georgia")
        self.text(62, 250, "Let\u2019s make it productive.", 15, DIM)

        for i, key in enumerate(self.modules):
            self.orb_button(80 + (i % 4) * 104, 330 + (i // 4) * 105, 32, ICONS.get(key, "\u2022"),
                            key.replace("_", " ").title(), lambda k=key: self.nav.go(k), f"m_{key}")
        if not self.modules:
            self.text(62, 330, "No modules are switched on yet.", 14, DIM)
        self.orb_button(950, 52, 18, "\u2699", "", lambda: self.nav.go("settings"), "gear")

        # Orbit guides and the living core
        for r in (100, 142, 178):
            self.circle(740, 285, r, outline=LINE)
        self.frames = self.load("polaris_idle.webp", int(250 * self.s))
        self.core = self.create_image(*self.p(740, 285))
        self.orbits = [self.create_line(0, 0, 1, 1, fill=c, width=2, smooth=True) for c in (PURPLE, CYAN)]
        self.sparks = [self.circle(0, 0, 4, fill=WHITE, outline=CYAN) for _ in self.orbits]

        # Command bar
        self.create_rectangle(*self.p(112, 570), *self.p(900, 622), fill="#080B1C", outline=LINE)
        self.status = self.text(130, 553, self.message, 13, CYAN)
        self.wave = [self.create_line(0, 0, 0, 0, fill=PURPLE, width=2) for _ in range(28)]
        self.orb_button(62, 596, 26, "\u2726", "", self.focus_command, "core")
        self.orb_button(944, 596, 26, "\u25cf", "", lambda: self.say("Voice isn\u2019t connected yet."), "mic")

    def say(self, message):
        self.message = message
        self.itemconfigure(self.status, text=message)

    def focus_command(self):
        self.entry.focus_set()

    def command(self, event=None):
        target = self.nav.resolve(self.entry.get())
        if target:
            self.after_idle(self.nav.go, target)
        else:
            self.say("I\u2019m not sure where you mean. Try a module name.")

    def animate(self):
        self.tick += 1
        if self.size:
            t, now = self.tick, datetime.now()
            hour = now.hour
            part = "morning" if 5 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening"
            self.itemconfigure(self.clock, text=now.strftime("%I:%M %p").lstrip("0"))
            self.itemconfigure(self.day, text=now.strftime("%A, %B %d, %Y"))
            self.itemconfigure(self.greet, text=f"Good {part}, {self.name}.")
            if self.frames:
                self.itemconfigure(self.core, image=self.frames[(t * 2 // 3) % len(self.frames)])
            for i, (orbit, spark) in enumerate(zip(self.orbits, self.sparks)):
                tilt = -0.35 + i * 0.7

                def at(a):
                    x, y = 215 * math.cos(a), (55 + i * 18) * math.sin(a)
                    return self.p(740 + x * math.cos(tilt) - y * math.sin(tilt),
                                  285 + x * math.sin(tilt) + y * math.cos(tilt))

                self.coords(orbit, *(v for k in range(49) for v in at(k * math.tau / 48)))
                x, y = at(t * (.035 if i else -.025))
                r = 4 * self.s
                self.coords(spark, x - r, y - r, x + r, y + r)
            for i, bar in enumerate(self.wave):
                height = 2 + 9 * abs(math.sin(t * .15 + i * .7) * math.sin(i * .25))
                x = 730 + i * 5
                self.coords(bar, *self.p(x, 596 - height), *self.p(x, 596 + height))
        self.job = self.after(40, self.animate)

    def stop(self, event=None):
        if self.job:
            self.after_cancel(self.job)
            self.job = None


# Stand-in for pages that aren't built yet
def placeholder(title):
    def build(window, nav):
        frame = ctk.CTkFrame(window, fg_color=BG, corner_radius=0)
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        ctk.CTkLabel(frame, text=title.upper(), font=("Segoe UI", 32), text_color=WHITE).pack(pady=(200, 8))
        ctk.CTkLabel(frame, text="This module is not built yet.", text_color=DIM).pack()
        ctk.CTkButton(frame, text="\u25c0 HOME", corner_radius=0, fg_color=PURPLE,
                      command=lambda: nav.go("home")).pack(pady=24)
        return frame
    return build