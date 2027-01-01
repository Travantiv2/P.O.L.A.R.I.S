# Inputs that can't be filled in wrongly
import calendar
from datetime import date

import customtkinter as ctk

BG, LINE, PURPLE, CYAN = "#03040C", "#27306A", "#6D3FE0", "#7FE3FF"


def button(parent, text, command, width=40, **options):
    style = {"fg_color": BG, "hover_color": PURPLE, "corner_radius": 0, "height": 30, **options}
    return ctk.CTkButton(parent, text=text, width=width, command=command, **style)


# Click through year, month, then day. Future dates are disabled
class DatePicker(ctk.CTkFrame):
    def __init__(self, parent, value=""):
        super().__init__(parent, fg_color="transparent")
        try:
            self.value = date.fromisoformat(value)
        except ValueError:
            self.value = None
        self.year = self.value.year if self.value else 2000
        self.month = self.value.month if self.value else 1
        self.field = button(self, "", self.toggle, border_width=1, border_color=LINE)
        self.field.pack(fill="x")
        self.panel = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.label()

    def label(self):
        text = self.value.strftime("%d %B %Y") if self.value else "Select date"
        self.field.configure(text=f"\u25a6  {text}")

    def get(self):
        return self.value.isoformat() if self.value else ""

    def toggle(self):
        if self.panel.winfo_ismapped():
            self.panel.pack_forget()
        else:
            self.panel.pack(fill="x", pady=4)
            self.years(self.year - self.year % 12)

    def clear_panel(self):
        for child in self.panel.winfo_children():
            child.destroy()

    def grid_of(self, items, columns, top=0):
        for i, (text, command, allowed) in enumerate(items):
            button(self.panel, text, command, state="normal" if allowed else "disabled").grid(
                row=top + i // columns, column=i % columns, padx=1, pady=1)

    def years(self, start):
        self.clear_panel()
        now = date.today().year
        button(self.panel, "\u25c0", lambda: self.years(start - 12)).grid(row=0, column=0)
        button(self.panel, "\u25b6", lambda: self.years(start + 12),
               state="normal" if start + 12 <= now else "disabled").grid(row=0, column=3)
        self.grid_of([(str(y), lambda y=y: self.months(y), y <= now)
                      for y in range(start, start + 12)], 4, 1)
        button(self.panel, "Clear", self.clear).grid(row=4, column=0, columnspan=4)

    def months(self, year):
        self.year = year
        self.clear_panel()
        today = date.today()
        self.grid_of([(calendar.month_abbr[m], lambda m=m: self.days(m),
                       (year, m) <= (today.year, today.month)) for m in range(1, 13)], 4)

    def days(self, month):
        self.month = month
        self.clear_panel()
        length = calendar.monthrange(self.year, month)[1]
        self.grid_of([(str(d), lambda d=d: self.pick(d), date(self.year, month, d) <= date.today())
                      for d in range(1, length + 1)], 7)

    def pick(self, day):
        self.value = date(self.year, self.month, day)
        self.label()
        self.panel.pack_forget()

    def clear(self):
        self.value = None
        self.label()
        self.panel.pack_forget()


# Dropdowns only. get() always returns 24-hour "HH:MM"
class TimePicker(ctk.CTkFrame):
    def __init__(self, parent, value, twelve_hour):
        super().__init__(parent, fg_color="transparent")
        hour, minute = map(int, value.split(":"))
        self.twelve = twelve_hour
        hours = [str(h) for h in range(1, 13)] if twelve_hour else [f"{h:02}" for h in range(24)]
        minutes = sorted({f"{m:02}" for m in range(0, 60, 5)} | {f"{minute:02}"})
        self.hour = self.menu(hours, str(hour % 12 or 12) if twelve_hour else f"{hour:02}")
        self.minute = self.menu(minutes, f"{minute:02}")
        self.half = self.menu(["AM", "PM"], "PM" if hour >= 12 else "AM") if twelve_hour else None

    def menu(self, values, value):
        widget = ctk.CTkOptionMenu(self, values=values, width=80, corner_radius=0, fg_color=LINE,
                                   button_color=LINE, button_hover_color=PURPLE)
        widget.set(value)
        widget.pack(side="left", padx=(0, 6))
        return widget

    def get(self):
        hour = int(self.hour.get())
        if self.half:
            hour = hour % 12 + (12 if self.half.get() == "PM" else 0)
        return f"{hour:02}:{self.minute.get()}"