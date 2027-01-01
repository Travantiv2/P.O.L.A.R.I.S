# One list of every page, so clicks, typed commands and Polaris all navigate the same way
import re


class Navigator:
    def __init__(self, window):
        self.window, self.pages, self.current, self.frame = window, {}, None, None

    def register(self, name, builder, description, aliases=()):
        self.pages[name] = {"builder": builder, "description": description,
                            "aliases": (name.replace("_", " "), *aliases)}

    def go(self, name):
        if name not in self.pages:
            return False
        if self.frame is not None:
            self.frame.destroy()
        self.current = name
        self.frame = self.pages[name]["builder"](self.window, self)
        return True

    # What Polaris can read to know where it is and where it can go
    def describe(self):
        return {"current": self.current,
                "pages": {name: page["description"] for name, page in self.pages.items()}}

    # Turns "open my budget" into "budgeting". Returns None when unsure
    def resolve(self, text):
        text = text.lower()
        found = [name for name, page in self.pages.items()
                 if any(re.search(rf"\b{re.escape(a)}\b", text) for a in page["aliases"])]
        return found[0] if len(found) == 1 else None