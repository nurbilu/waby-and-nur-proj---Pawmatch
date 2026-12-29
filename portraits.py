"""AI-assisted original vector illustrations. Coordinates use a 120-unit square."""
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle, Triangle
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as rgba

INK = "30223F"
CREAM = "FFF8ED"
PINK = "FF9589"
VIOLET = "6341C6"


class Portrait(Widget):
    """Scale a pet, a pair of friends or the brand mark into the current bounds."""

    def __init__(self, pet=None, friend=None, **kwargs):
        super().__init__(**kwargs)
        self.pet = pet
        self.friend = friend
        self.bind(pos=self.draw, size=self.draw)
        self.draw()

    def draw(self, *_):
        """Rebuild only the drawing, never the pet record."""
        self.canvas.clear()
        if min(self.size) <= 0:
            return
        with self.canvas:
            if not self.pet:
                self.scale = min(self.size) / 120
                self.cx, self.cy = self.center
                self.oval(60, 60, 59, 59, VIOLET)
                self.heart(60, 45, 1.05, "FFFFFF")
                for x, y in ((23, 67), (45, 87), (75, 87), (97, 67)):
                    self.oval(x, y, 9, 12, "FFD565")
            elif self.friend:
                unit = min(self.width / 164, self.height / 154)
                self.scale = unit
                self.cx, self.cy = self.center_x + 20 * unit, self.center_y + 17 * unit
                self.face(self.pet)
                self.scale = unit * .77
                self.cx, self.cy = self.center_x - 34 * unit, self.center_y - 30 * unit
                self.face(self.friend)
                self.scale = unit
                self.cx, self.cy = self.center
                self.heart(13, 110, .55, "FF806E")
                self.spark(113, 12, 11, VIOLET)
                self.spark(132, 26, 5, "FF806E")
                self.spark(-9, 81, 7, "FFD565")
            else:
                self.scale = min(self.size) / 120
                self.cx, self.cy = self.center
                self.face(self.pet)

    def xy(self, x, y):
        return self.cx + (x - 60) * self.scale, self.cy + (y - 60) * self.scale

    def oval(self, x, y, rx, ry, color):
        Color(*rgba(color))
        Ellipse(pos=self.xy(x - rx, y - ry), size=(rx * 2 * self.scale, ry * 2 * self.scale))

    def triangle(self, a, b, c, color):
        Color(*rgba(color))
        Triangle(points=(*self.xy(*a), *self.xy(*b), *self.xy(*c)))

    def stroke(self, coords, width=1, color=INK):
        Color(*rgba(color))
        points = []
        for x, y in coords:
            points.extend(self.xy(x, y))
        Line(bezier=points, width=max(.5, width * self.scale), cap="round")

    def heart(self, x, y, size, color):
        for direction in (-1, 1):
            self.oval(x + direction * 11 * size, y + 4 * size, 14 * size, 14 * size, color)
        self.triangle((x - 23 * size, y - 3 * size), (x + 23 * size, y - 3 * size),
                      (x, y - 24 * size), color)

    def spark(self, x, y, r, color):
        for side in (-1, 1):
            self.triangle((x - r * .28, y), (x + r * .28, y), (x, y + side * r), color)
            self.triangle((x, y - r * .28), (x, y + r * .28), (x + side * r, y), color)

    def face(self, pet):
        bg, coat, mark, ears, pattern, spacing, collar = pet["portrait"]
        cat = pet["species"] == "Cat"
        self.oval(60, 60, 58, 58, bg)
        self.oval(60, 26, 33, 24, coat)
        self.oval(60, 19, 20, 17, CREAM)
        Color(*rgba(collar))
        RoundedRectangle(pos=self.xy(32, 24), size=(56*self.scale, 10*self.scale),
                         radius=[5*self.scale])
        self.oval(60, 22, 6, 6, INK)
        self.oval(60, 22, 5, 5, "FFD565")
        self.heart(60, 22, .12, INK)
        for side in (-1, 1):
            if cat or ears == "point":
                tip = 60 + side * (47 if ears == "wide" else 37)
                high = 105 if ears == "wide" else 116
                self.triangle((tip, high), (60 + side * 43, 62), (60, 87), mark)
                self.triangle((tip - side * 5, high - 10), (60 + side * 37, 73),
                              (60 + side * 17, 85), PINK)
            elif ears == "round":
                self.oval(60 + side * 35, 89, 20, 20, mark)
                self.oval(60 + side * 35, 89, 12, 12, PINK)
            else:
                self.oval(60 + side * 37, 70, 20, 29, mark)
                self.oval(60 + side * 44, 59, 14, 20, mark)
        self.oval(60, 65, 45 if cat else 41, 36 if cat else 39, coat)
        if pattern == "blaze":
            self.oval(60, 64, 12, 34, CREAM)
        elif pattern == "patch":
            self.oval(60 - spacing, 73, 18, 22, mark)
        elif pattern == "stripes":
            for x in (47, 60, 73):
                self.triangle((x - 5, 97), (x + 5, 97), (x, 79), mark)
        for side in (-1, 1):
            eye = 60 + side * spacing
            if pattern in ("brows", "blaze"):
                self.stroke([(eye - 4, 81), (eye, 84), (eye + 4, 82)], 1.8, mark)
            self.oval(eye, 68, 6.4 if cat else 5.7, 8, INK)
            self.oval(eye - 1.6, 71, 2.2, 2.5, "FFFFFF")
            self.oval(eye + 2, 65, 1, 1, "FFFFFF")
            self.oval(eye + side * 7, 56, 6, 3, PINK)
            self.oval(60 + side * 8, 49, 14 if cat else 16, 11 if cat else 14, CREAM)
            if cat:
                for y in (46, 52):
                    self.stroke([(60 + side * 19, y), (60 + side * 36, y + 1),
                                 (60 + side * 52, y + (4 if y == 52 else -5))], .8)
        if not cat and ears != "round":
            self.oval(60, 42, 7, 7, INK)
            self.oval(60, 39, 5, 6, PINK)
            self.stroke([(60, 43), (60, 40), (60, 39)], .6, "D85A68")
        for side in (-1, 1):
            self.stroke([(60, 52), (60, 44), (60 + side * 8, 42), (60 + side * 12, 48)], 1.1)
        self.oval(60, 55, 5 if cat else 9, 4 if cat else 6, INK)
        if cat:
            self.oval(60, 56, 3.8, 2, PINK)
        else:
            self.oval(57, 57, 3, 1.3, "977E90")
