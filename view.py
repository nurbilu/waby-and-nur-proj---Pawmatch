"""AI-assisted Kivy desktop presentation. The controller owns all decisions."""
from functools import partial

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as rgb

import algorithms as rules
import controller as actions
import model
from data import STATUSES
from portraits import Portrait, INK, CREAM, VIOLET

WHITE = "FFFFFF"
MUTED = "685D74"
LILAC = "EEE9FC"
MINT = "A6E8CC"
CORAL = "FF806E"
SKY = "A9DAFF"
SUN = "FFD565"
ERROR = "962B37"
QUESTIONS = {
    "home": "Where do you live?", "kids": "Children at home?",
    "has_dog": "A dog at home?", "has_cat": "A cat at home?",
    "first_time": "First time adopting?",
    "activity_capacity": "Maximum activity you can support",
    "available_hours": "Daily care you can provide",
    "preferred_social": "Preferred sociability",
    "species": "Who would you like to meet?", "preferred_size": "Preferred size",
}
ANCHORS = {"activity_capacity": "1  Calm walks    /    5  Very active",
           "available_hours": "1  One hour    /    4  Four hours per day",
           "preferred_social": "1  Independent    /    5  Loves company"}


def surface(widget, color, radius=20, inset=0):
    """Give a widget a rounded fill that follows its geometry."""
    with widget.canvas.before:
        paint = Color(*rgb(color))
        shape = RoundedRectangle(radius=[radius])

    def update(*_):
        shape.pos = widget.x + inset, widget.y + inset
        shape.size = max(0, widget.width - 2*inset), max(0, widget.height - 2*inset)

    widget.bind(pos=update, size=update)
    update()
    return paint


def box(*children, horizontal=False, gap=12, pad=0, bg=None, height=None, weight=1):
    """A row or column sized to its contents unless given a fixed height."""
    layout = BoxLayout(orientation="horizontal" if horizontal else "vertical",
                       spacing=gap, padding=pad, size_hint=(weight, None))
    if height is None:
        layout.bind(minimum_height=layout.setter("height"))
    else:
        layout.height = height
    if bg:
        surface(layout, bg)
    for child in children:
        layout.add_widget(child)
    return layout


def row(*children, **style):
    return box(*children, horizontal=True, **style)


def text(value, size=17, color=INK, bold=False, align="left", height=None, weight=1):
    """Wrap at the real column width; never truncate body copy."""
    label = Label(text=value, color=rgb(color), font_size=size, bold=bold, size_hint=(weight, None),
                  halign=align, valign="middle", line_height=1.08)
    label.bind(width=lambda widget, width: setattr(widget, "text_size", (max(32, width), None)))
    if height is None:
        label.bind(texture_size=lambda widget, dims: setattr(widget, "height", dims[1] + 3))
    else:
        label.height = height
    return label


def space(height):
    return Widget(size_hint_y=None, height=height)


def fixed(widget, width):
    widget.size_hint_x = None
    widget.width = width
    return widget


def art(pet, size):
    return Portrait(pet, size_hint=(None, None), size=(size, size))


def aligned_notes(first, second):
    """Reserve the taller explanation's height on both sides as the text wraps."""
    first.pos_hint = second.pos_hint = {"top": 1}
    left, right = row(first, height=1), row(second, height=1)

    def align(*_):
        left.height = right.height = max(first.height, second.height)

    first.bind(height=align)
    second.bind(height=align)
    align()
    return left, right


class PawMatchApp(App):
    title = "PawMatch  |  Adoption studio"

    def __init__(self, state, **kwargs):
        super().__init__(**kwargs)
        self.state = state
        self.errors = {}
        self.notice = ""
        self.query = ""
        self.selected = None
        self.dialog = None
        self.controls = []
        self.focused = None
        self.resize = Clock.create_trigger(self.reflow, .14)

    def build(self):
        """Create the persistent header and scrolling page, binding input once."""
        Window.clearcolor = rgb(CREAM)
        self.shell = BoxLayout(orientation="vertical")
        self.scroll = None
        Window.bind(on_key_down=self.key_down, size=self.resize)
        self.render()
        return self.shell

    def on_stop(self):
        Window.unbind(on_key_down=self.key_down, size=self.resize)

    def reflow(self, *_):
        if not self.dialog:
            self.render(keep=True)

    def button(self, caption, callback, style="soft", width=None, height=46, font=16):
        """Create a pointer and keyboard target, with focus and press feedback."""
        fill, ink = {"primary": (VIOLET, WHITE), "soft": (LILAC, VIOLET),
                     "plain": (CREAM, INK), "light": ("F5F1EC", INK),
                     "active": (MINT, INK), "alert": (CORAL, INK)}[style]
        btn = Button(text=caption, bold=True, font_size=font, size_hint_y=None, height=height,
                     color=rgb(ink), background_normal="", background_down="",
                     background_color=(0, 0, 0, 0), halign="center", valign="middle")
        if width:
            fixed(btn, width)
        btn.bind(size=lambda b, dims: setattr(b, "text_size", (dims[0]-8, dims[1])))
        border = VIOLET if style == "active" else fill
        btn.ring = surface(btn, border, 15)
        btn.normal_ring = border
        paint = surface(btn, fill, 12, 3)
        btn.bind(state=lambda b, status: setattr(paint, "rgba", rgb(fill if status == "normal" else
                                                                    "473099" if ink == WHITE else "D8CDFB")))
        btn.bind(on_release=lambda *_: callback())
        self.controls.append(btn)
        return btn

    def focus(self, target):
        if isinstance(self.focused, Button):
            self.focused.ring.rgba = rgb(self.focused.normal_ring)
        self.focused = target
        if isinstance(target, Button):
            target.ring.rgba = rgb("BD4118")
        elif isinstance(target, TextInput):
            target.focus = True
        if target and not self.dialog and target in self.body.walk(restrict=True):
            Clock.schedule_once(partial(self.reveal, target), .08)

    def reveal(self, target, _dt):
        if target is self.focused and self.body.height > self.scroll.height and not self.dialog:
            self.scroll.scroll_to(target, padding=12, animate=False)

    def key_down(self, window, key, scan, char, modifiers):
        """Tab or Shift+Tab moves focus. Enter/Space activates; Esc goes back."""
        if key == 27:
            if self.dialog:
                self.dialog.dismiss()
            else:
                self.act(actions.go_back)
            return True
        if key == 9 and self.controls:
            delta = -1 if "shift" in modifiers else 1
            index = self.controls.index(self.focused) if self.focused in self.controls else (-1 if delta == 1 else 0)
            self.focus(self.controls[(index + delta) % len(self.controls)])
            return True
        if key in (13, 32, 271) and isinstance(self.focused, Button):
            self.focused.trigger_action(duration=0)
            return True
        if not self.dialog and key in (273, 274, 280, 281):
            change = 64 if key in (273, 274) else self.scroll.height * .8
            if key in (274, 281):
                change *= -1
            self.scroll.scroll_y = min(1, max(0, self.scroll.scroll_y + change / max(1, self.body.height - self.scroll.height)))
            return True
        return False

    def act(self, action, *args, keep=False):
        """Translate controller feedback into one refresh per action."""
        previous = self.state["screen"]
        result = action(self.state, *args)
        self.errors = result if isinstance(result, dict) else {}
        self.notice = result if isinstance(result, str) else ""
        if action == actions.reset_demo:
            self.selected, self.query = None, ""
        if action == actions.change_status and not self.notice:
            self.notice = "Status updated. Current matches refreshed."
        self.render(keep=keep and previous == self.state["screen"] and not self.notice)

    def link(self, caption, screen, *args, style="soft", width=None):
        return self.button(caption, partial(self.act, actions.navigate, screen, *args), style, width)

    def render(self, keep=False):
        """Rebuild from current state; preserve scroll for in-place actions."""
        position = self.scroll.scroll_y if keep and self.scroll else 1
        self.controls = []
        self.focused = None
        self.shell.clear_widgets()
        # Each page gets independent scroll bounds, even during a quick sequence of edits.
        self.scroll = ScrollView(do_scroll_x=False, bar_width=7, bar_color=rgb(VIOLET),
                                 always_overscroll=False, scroll_type=["bars", "content"])
        self.compact = Window.width < 900
        self.margin = 20 if self.compact else 32
        self.body = box(pad=[self.margin, 16, self.margin, 32], gap=16)
        self.shell.add_widget(self.header())
        self.shell.add_widget(self.scroll)
        self.scroll.add_widget(self.body)
        if self.notice:
            self.body.add_widget(box(text(self.notice, 16, INK, True), pad=14, bg=SUN))
        pages = {"home": self.home, "quiz": self.quiz, "results": self.results,
                 "details": self.details, "comparison": self.comparison,
                 "saved": self.saved, "shelter": self.shelter}
        pages[self.state["screen"]]()
        self.scroll.scroll_y = position

    def header(self):
        mark = Portrait(size_hint=(None, None), size=(46, 46))
        brand = self.button("PawMatch", partial(self.act, actions.navigate, "home"), "plain",
                            115 if self.compact else 147, font=21 if self.compact else 27)
        bar = row(mark, brand, Widget(), gap=4, height=82, pad=[self.margin, 18])
        if self.state["submitted"] is not None:
            bar.add_widget(self.link("Results", "results", style="plain", width=78))
        count = len(self.state["saved_ids"])
        bar.add_widget(self.link(f"Saved ({count})", "saved", style="plain", width=90))
        bar.add_widget(self.link("Shelter Demo", "shelter", width=120))
        bar.add_widget(self.button("Reset Demo", self.reset, "plain", 108))
        return bar

    def home(self):
        height = max(300, min(Window.height - 196, Window.width * .47))
        size = min(68, int(Window.width * .054))
        hero = Portrait(self.state["pets"][0], next(p for p in self.state["pets"] if p["species"] == "Cat"),
                        size_hint=(1.07, None), height=height)
        intro = box(text("Who fits", size, INK, True),
                    text("your everyday?", size, VIOLET, True), space(8),
                    text("Meet up to three pets and discover what to ask the shelter.", 19, MUTED),
                    space(16), self.button("Find my match", partial(self.act, actions.edit_answers),
                                           "primary", 220, 56, 19),
                    space(max(0, (height - 295)/2)), gap=4, pad=[12, 0])
        self.body.add_widget(row(intro, hero, gap=8))
        self.body.add_widget(text("Fictional profiles and teaching scores only. No adoption decisions or personal data.",
                                  15, MUTED, align="center"))

    def choose(self, key, value):
        self.state["draft"][key] = value
        self.errors.pop(key, None)
        self.render(keep=True)
        self.focus(self.chosen[key])

    def quiz(self):
        state = self.state
        self.chosen = {}
        step = state["step"]
        progress = row(gap=8)
        for index, title in enumerate(("Home", "Routine", "Preferences")):
            progress.add_widget(box(text(f"{index+1}   {title}", 16, WHITE if index == step else INK,
                                         True, "center"), bg=VIOLET if index == step else LILAC, pad=10))
        self.body.add_widget(progress)
        self.body.add_widget(text(("Tell us about your home", "What fits your day?", "Who catches your eye?")[step],
                                  30, INK, True))
        for key in model.STEPS[step]:
            labels = box(text(QUESTIONS[key], 17, INK, True), gap=3, weight=.85)
            if key in ANCHORS:
                labels.add_widget(text(ANCHORS[key], 14, MUTED))
            if key in self.errors:
                labels.add_widget(text(self.errors[key], 15, ERROR, True))
            options = row(gap=5, weight=1.25)
            for value in model.CHOICES[key]:
                selected = state["draft"].get(key) == value
                name = ("Yes" if value else "No") if type(value) is bool else str(value)
                if key == "available_hours":
                    name += " h"
                button = self.button(name, partial(self.choose, key, value),
                                     "active" if selected else "light", font=15)
                if selected:
                    self.chosen[key] = button
                if key == "species" and value != "Either":
                    pet = next(p for p in state["pets"] if p["species"] == value)
                    options.add_widget(art(pet, 44))
                options.add_widget(button)
            self.body.add_widget(row(labels, options, bg="FFE3DC" if key in self.errors else WHITE,
                                     pad=[16, 10], gap=8))
        back = self.button("Back", partial(self.act, actions.go_back), width=106)
        if step == 2:
            self.body.add_widget(box(text("Review your answers", 17, INK, True),
                                     text(actions.review_answers(state["draft"]), 16), bg="DFF7ED", pad=16))
            submit = self.button("Find my matches", partial(self.act, actions.submit_profile,
                                                           state["draft"]), "primary", 205)
        else:
            submit = self.button("Next", partial(self.act, actions.advance), "primary", 150)
        self.body.add_widget(row(back, Widget(), submit))

    def save_button(self, pet_id):
        saved = pet_id in self.state["saved_ids"]
        return self.button("Remove saved" if saved else "Save",
                           partial(self.act, actions.save_or_remove, pet_id, keep=True),
                           "active" if saved else "soft", font=15)

    def compare_button(self, pet_id):
        selected = pet_id in self.state["compare_ids"]
        return self.button("Uncompare" if selected else "Compare",
                           partial(self.act, actions.toggle_compare, pet_id, keep=True),
                           "active" if selected else "soft", font=15)

    def compare_link(self):
        count = len(self.state["compare_ids"])
        return self.button(f"Compare ({count}/2)", partial(self.act, actions.open_comparison),
                           "primary" if count == 2 else "soft", 155)

    def evidence(self, item):
        info = rules.explain_match(self.state["submitted"], item["pet"], item["components"])
        content = box(gap=5)
        for fact in info["facts"]:
            content.add_widget(text(fact, 16))
        for warning in info["warnings"]:
            content.add_widget(text(warning, 16, ERROR, True))
        content.add_widget(text("Ask: " + info["question"], 16, VIOLET, True))
        return content

    def result_card(self, item, featured, notes=None):
        pet = item["pet"]
        key = pet["id"]
        title = box(text(pet["name"], 32 if featured else 25, INK, True),
                    text(self.caption(pet), 15, MUTED),
                    text(f"{item['components']['total']} / 100 points", 21, VIOLET, True), gap=3)
        buttons = row(self.link("Details", "details", key, style="primary"),
                      self.save_button(key), self.compare_button(key), gap=6)
        if featured:
            return row(art(pet, 164 if self.compact else 226),
                       box(title, self.evidence(item), buttons), pad=20, gap=22, bg="FFF0C4")
        return box(row(art(pet, 94), title), notes or self.evidence(item), buttons, pad=18, bg=WHITE)

    def results(self):
        matches = self.state["matches"]
        title = "Your shortlist" if matches else "No matches yet"
        self.body.add_widget(row(text(title, 30, INK, True),
                                 self.button("Edit answers" if matches else "Edit preferences",
                                             partial(self.act, actions.edit_answers), width=165),
                                 self.compare_link() if matches else Widget(size_hint_x=None, width=1)))
        if matches:
            self.body.add_widget(self.result_card(matches[0], True))
            if len(matches) > 1:
                others = box(horizontal=not self.compact, gap=16)
                notes = [self.evidence(item) for item in matches[1:]]
                if len(notes) == 2 and not self.compact:
                    notes = aligned_notes(*notes)
                for item, note in zip(matches[1:], notes):
                    others.add_widget(self.result_card(item, False, note))
                self.body.add_widget(others)
        else:
            self.body.add_widget(box(text("No available pet meets every required condition.", 22, INK, True),
                                     text("Review your species preference or try again when availability changes. "
                                          "Keep your household answers accurate."), pad=22, bg=WHITE))
        counts = self.state["exclusion_counts"]
        if counts:
            reasons = "    /    ".join(f"{key} ({value})" for key, value in counts.items())
            self.body.add_widget(text("Excluded records can have more than one reason:\n" + reasons, 15, MUTED))
        self.body.add_widget(text("Teaching points, not a prediction. A lower score can still be worth discussing.",
                                  15, MUTED))

    @staticmethod
    def caption(pet):
        return f"{pet['species']}   /   {pet['age_years']} yr   /   {pet['size']}"

    def bars(self, item):
        bars = box(gap=7)
        for label, points, maximum, color in zip(rules.FEATURES, item["components"]["points"],
                                                  rules.MAX_POINTS, (VIOLET, CORAL, "36A98A", "448CCB")):
            bars.add_widget(text(f"{label}    {points}/{maximum}", 15, INK, True))
            bar = row(height=10, gap=0)
            surface(bar, LILAC, 5)
            if points:
                fill = Widget(size_hint_x=points/maximum)
                surface(fill, color, 5)
                bar.add_widget(fill)
                if points < maximum:
                    bar.add_widget(Widget(size_hint_x=1 - points/maximum))
            bars.add_widget(bar)
        return bars

    def facts(self, pet):
        fit = "    /    ".join(label + ": " + rules.compatibility(pet.get(field))
                               for label, _, _, field in rules.RULES)
        return box(text(pet["bio"]), text(f"Activity {pet['activity']}/5    /    Care {pet['care_hours']} h/day"
                                         f"    /    Sociability {pet['social']}/5", 16, INK, True),
                   text(fit, 15, MUTED), gap=8)

    def details(self):
        key = self.state["detail_id"]
        pet = model.get_pet_by_id(self.state["pets"], key)
        item = actions.match_for(self.state, key)
        nav = row(self.button("Back", partial(self.act, actions.go_back), width=96),
                  Widget(), fixed(self.save_button(key), 136))
        if item:
            nav.add_widget(fixed(self.compare_button(key), 128))
            nav.add_widget(self.compare_link())
        self.body.add_widget(nav)
        title = pet["name"] + "   /   " + pet["status"]
        self.body.add_widget(row(art(pet, 156), box(text(title, 27, INK, True),
                                 text(self.caption(pet), 16, MUTED), self.facts(pet)), pad=20, bg=WHITE))
        if not item:
            self.body.add_widget(text("Saved profile only. Not in your current recommendations.", 18, VIOLET, True))
            return
        owner = self.state["submitted"]
        info = rules.explain_match(owner, pet, item["components"])
        self.body.add_widget(row(box(text(f"{item['components']['total']} / 100 points", 24, INK, True),
                                     self.bars(item), weight=.75),
                                 box(self.evidence(item),
                                     text(f"Your preferences: social {owner['preferred_social']}/5, "
                                          f"size {owner['preferred_size']}.", 16),
                                     text("    /    ".join(info["fit"]), 15, MUTED)), pad=20, bg=WHITE, gap=24))

    def comparison(self):
        first, second = [actions.match_for(self.state, key) for key in self.state["compare_ids"]]
        self.body.add_widget(row(text("Side by side", 30, INK, True), self.link("Back to results", "results", width=162)))
        pair = row(gap=16)
        notes = aligned_notes(self.evidence(first), self.evidence(second))
        for item, note in zip((first, second), notes):
            pet = item["pet"]
            panel = box(row(art(pet, 72), box(text(pet["name"], 25, INK, True),
                                text(f"{item['components']['total']} / 100 points", 17, VIOLET, True))),
                        note, self.bars(item), self.save_button(pet["id"]), pad=16, bg=WHITE)
            panel.pos_hint = {"top": 1}
            pair.add_widget(panel)
        self.body.add_widget(pair)
        rows = rules.build_comparison(self.state["submitted"], first, second)
        table = box(gap=3, pad=14, bg=WHITE)
        headings = ["Feature", "You / max", first["pet"]["name"], second["pet"]["name"]]
        for index, values in enumerate([headings] + rows):
            cells = row(pad=8, bg=LILAC if index % 2 == 0 else WHITE)
            for value in values:
                cells.add_widget(text(value, 16, INK, index == 0 or index == len(rows)))
            table.add_widget(cells)
        self.body.add_widget(table)
        self.body.add_widget(text("Use the differences to prepare questions, not to predict adoption success.", 16, MUTED))

    def saved(self):
        self.body.add_widget(text("Saved pets", 32, INK, True))
        if not self.state["saved_ids"]:
            self.body.add_widget(row(art(self.state["pets"][1], 160),
                box(text("No bookmarks yet", 24, INK, True),
                    text("Save a pet to revisit its profile. Bookmarks never change your ranking."),
                    self.button("Find my match", partial(self.act, actions.edit_answers), "primary", 190)),
                pad=24, bg=WHITE))
        for key in self.state["saved_ids"]:
            pet = model.get_pet_by_id(self.state["pets"], key)
            note = "Current match" if actions.match_for(self.state, key) else "Bookmark only"
            self.body.add_widget(row(art(pet, 80), box(text(pet["name"], 22, INK, True),
                                     text(pet["status"] + "   /   " + note, 16, MUTED)),
                                     self.link("Profile", "details", key, width=102),
                                     fixed(self.save_button(key), 132), pad=16, bg=WHITE))

    def search(self, field):
        self.query = field.text
        self.selected = None
        self.render()

    def select_pet(self, pet):
        self.selected = pet["id"]
        self.render()

    def shelter(self):
        self.body.add_widget(text("Shelter Demo", 30, INK, True))
        self.body.add_widget(text("Local simulation only. Select a profile to inspect or change availability.", 16, MUTED))
        field = TextInput(text=self.query, multiline=False, hint_text="Search by name or ID",
                          font_size=18, size_hint_y=None, height=48, padding=[14, 11],
                          foreground_color=rgb(INK), cursor_color=rgb(VIOLET), write_tab=False)
        field.bind(on_text_validate=self.search)
        field.bind(focus=lambda widget, value: self.focus(widget) if value else None)
        self.controls.append(field)
        self.body.add_widget(row(field, self.button("Search", partial(self.search, field), "primary", 118)))
        pet = model.get_pet_by_id(self.state["pets"], self.selected)
        if pet:
            choices = row()
            for status in STATUSES:
                if status == pet["status"]:
                    choices.add_widget(box(text(status, 16, INK, True, "center"), pad=11, bg=MINT))
                else:
                    choices.add_widget(self.button(status, partial(self.status_dialog, pet, status)))
            self.body.add_widget(row(art(pet, 130), box(text(pet["name"] + "   /   " + self.caption(pet), 21, INK, True),
                                     self.facts(pet), choices), bg=WHITE, pad=16))
        pets = actions.search_pets(self.state, self.query)
        if not pets:
            self.body.add_widget(text("No records found. Clear the search and try again.", 18, ERROR))
        for pet in pets:
            color = {"Available": MINT, "On hold": SUN, "Adopted": SKY}[pet["status"]]
            self.body.add_widget(row(art(pet, 52), text(pet["id"] + "   " + pet["name"], 18, INK, True, height=48),
                                     fixed(box(text(pet["status"], 15, INK, True, "center"), pad=10, bg=color), 124),
                                     self.button("Inspect", partial(self.select_pet, pet), width=110),
                                     pad=[14, 9], bg=WHITE))

    def reset(self):
        self.confirm("Reset Demo?", "Clear all answers, results and bookmarks and restore the original pets?",
                     "Reset Demo", partial(self.act, actions.reset_demo, True))

    def status_dialog(self, pet, status):
        self.confirm("Change availability?", f"{pet['name']}: {pet['status']} to {status}. "
                     "This also updates the adopter's results.", "Change status",
                     partial(self.act, actions.change_status, pet["id"], status, True))

    def confirm(self, title, message, caption, callback):
        """Isolate modal focus. Dismissal alone never calls a mutating action."""
        previous = self.controls
        self.focus(None)
        self.controls = []
        modal = ModalView(size_hint=(None, None), size=(480, 240), auto_dismiss=False,
                          background_color=(0, 0, 0, 0), overlay_color=(.13, .08, .2, .5))
        self.dialog = modal

        def close(*_):
            self.dialog = None
            self.controls = previous
            self.focused = None

        def approve():
            modal.dismiss(animation=False)
            callback()

        modal.bind(on_dismiss=close)
        cancel = self.button("Cancel", modal.dismiss)
        modal.add_widget(box(text(title, 25, INK, True), text(message),
                             row(cancel, self.button(caption, approve, "alert")), bg=WHITE, pad=24, gap=18))
        modal.open(animation=False)
        self.focus(cancel)
