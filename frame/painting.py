"""Reservoir, an original series of 4K prints for a changing room.

Each seed holds the geography still. Light and pigment can change independently
and each motif has its own random stream, so adding a bird won't move a hill.
Only palette swatches and a small vocabulary of shapes enter the renderer.
"""

from __future__ import annotations

from io import BytesIO
from math import cos, pi, sin
from random import Random
import re

import numpy as np
from PIL import Image, ImageDraw

W, H = 1920, 1080
# zenith, horizon, sun, distant ridge, foothills, water, leaves, ink, clay, plaster
LIGHT = {
    4:  "222d50 b3767b ffedc7 895e72 534765 37516a 263f4b 131f36 bc6655 e6b281",
    6:  "798eac ffce97 fff3cc d19289 936378 527e8f 345356 1c3142 d7764b ffdda6",
    9:  "599cb5 f9dfb4 fff6d0 b09695 768798 398390 516e5b 1b3f49 c7603f ffe1ae",
    13: "307e9f fde9ba fff6d2 b6a599 718699 207e8b 456c59 123a45 c05a35 f8e3ba",
    16: "6b9fa4 fbd698 fff3bb cb8f76 8f7478 3b8084 46634f 1c3942 c25231 ffdb99",
    18: "936784 ffaf71 ffe59f d86155 91465a 715776 454553 20283d d85538 f9ac6f",
    20: "223457 cd6661 ffeabd 935069 524666 39496b 243e4b 151e34 ae5553 d58462",
    22: "101e3a 658195 ffe7af 50617b 364866 254860 203948 0c172b 88434a a27b6a",
}


def mix(a, b, ratio):
    t = max(0, min(1, ratio))
    return tuple(round(i + t * (j - i)) for i, j in zip(a, b))


def inks(hour, swatches):
    def ramp(key):
        return [tuple(bytes.fromhex(code)) for code in LIGHT[key].split()]

    hours = sorted(LIGHT)
    low = max([n for n in hours if n <= hour] or [hours[-1]])
    high = min([n for n in hours if n > hour] or [hours[0]])
    t = ((hour - low) % 24) / ((high - low) % 24)
    colors = [mix(a, b, t) for a, b in zip(ramp(low), ramp(high))]
    samples = [tuple(bytes.fromhex(c[-6:])) for c in swatches
               if isinstance(c, str) and re.fullmatch(r"#?[a-fA-F0-9]{6}", c)]
    # Borrow the hue, preserving the value structure of the print.
    if samples:
        for i, weight in [(0, .28), (1, .18), (3, .33), (5, .25), (6, .23), (8, .62)]:
            base, sample = colors[i], samples[i % len(samples)]
            delta = (sum(base) - sum(sample)) / 3
            dye = [max(0, min(255, ch + delta)) for ch in sample]
            colors[i] = mix(base, dye, weight)
    return colors


class Print:
    def __init__(self, palette, motifs, seed, hour):
        self.image = Image.new("RGB", (2 * W, 2 * H))
        self.pen = ImageDraw.Draw(self.image)
        self.motifs = set(motifs)
        self.seed = seed
        self.hour = hour % 24
        (self.sky, self.haze, self.sun, self.rock, self.hill, self.water,
         self.leaf, self.ink, self.clay, self.cream) = inks(self.hour, palette)
        g = self.rng("light")
        self.night = self.hour < 6 or self.hour >= 20
        self.sx = g.randint(970, 1250) + 38 * sin(pi * (self.hour - 12) / 12)
        self.sy = 305 - 125 * cos((self.hour - (0 if self.night else 12)) * pi / 12)
        self.shine = self.sun if self.night else self.cream

    def rng(self, key):
        return Random(f"reservoir.{self.seed}.{key}")

    def poly(self, color, pts):
        self.pen.polygon([(round(2 * x), round(2 * y)) for x, y in pts], color)

    def oval(self, color, x, y, rx, ry):
        self.pen.ellipse((int(2*(x-rx)), int(2*(y-ry)), int(2*(x+rx)), int(2*(y+ry))), color)

    def stroke(self, color, x, y, dx, dy, width):
        self.pen.line([round(2*x), round(2*y), round(2*(x+dx)), round(2*(y+dy))],
                      color, width=max(1, round(2*width)))

    def skywash(self):
        # Bands keep the gradient affordable even on lower-memory Macs.
        x = (np.arange(2*W, dtype=np.float32)/2 - self.sx)[None, :]
        for y0 in range(0, 1200, 100):
            y = np.arange(y0, y0+100, dtype=np.float32)[:, None] / 2
            amount = (y / 600)**.85
            glow = np.exp(-.5*((x/390)**2 + ((y-self.sy)/310)**2)) * (.19 if self.night else .55)
            field = np.empty((100, 2*W, 3), np.uint8)
            for i, (a, b) in enumerate(zip(self.sky, self.haze)):
                v = a+(b-a)*amount
                field[:, :, i] = v + (self.sun[i]-v)*glow
            self.image.paste(Image.fromarray(field), (0, y0))
        g = self.rng("sky")
        if self.night:
            for _ in range(150):
                radius = g.uniform(.3, 1.55)
                self.oval(mix(self.sky, self.sun, g.random()), g.randrange(W), g.randrange(340), radius, radius)
        radius = g.randint(43, 53) if self.night or "moon" in self.motifs else g.randint(69, 98)
        if "sun" in self.motifs and "moon" not in self.motifs and not self.night:
            radius += 20
        if "moon" in self.motifs:
            diameter = 4*radius
            disc = Image.new("L", (diameter, diameter))
            mask = ImageDraw.Draw(disc)
            mask.ellipse((0, 0, diameter, diameter), 255)
            mask.ellipse((-24, -14, diameter-40, diameter-30), 0)
            self.image.paste(self.sun, (round((self.sx-radius)*2), round((self.sy-radius)*2)), disc)
        else:
            self.oval(self.sun, self.sx, self.sy, radius, radius)
        for _ in range(14 if "clouds" in self.motifs else 7):
            x, y = g.uniform(-120, W), g.uniform(74, 455)
            size = g.uniform(75, 325)
            if abs(x-self.sx) < size and abs(y-self.sy) < radius*.7:
                continue
            light = mix(mix(self.sky, self.haze, y/600), self.shine, .15 if self.night else .43)
            for j in range(30):
                dx = g.gauss(0, size*.35)
                h = max(0, 1-abs(dx)/size)
                dy = .05*dx - h**2 * size * .08 * g.random()
                length = size*g.uniform(.1, .7)
                self.stroke(mix(light, self.haze, j/52), x+dx, y+dy, length,
                            g.uniform(-2, 3), g.uniform(.6, 4.2))

    def ridge(self, key, knots, base, roughness):
        g = self.rng(key)
        x = np.arange(W+1)
        line = np.interp(x, np.linspace(0, W, len(knots)), knots)
        for offset in (350, 139, 52, 19, 7, 3):
            steps = int(W/offset)+2
            line += (offset/350)**.72 * np.interp(
                x, np.linspace(0, W, steps), [g.uniform(-roughness, roughness) for _ in range(steps)])
        self.poly(base, [*zip(x, line), (W, 610), (0, 610)])
        for _ in range(1000):
            i = g.randint(0, W-1)
            slope = line[min(W, i+10)] - line[max(i-10, 0)]
            color = mix(base, self.haze if slope > 0 else self.hill, g.uniform(.02, .21))
            d = g.uniform(5, 115)
            dx = (-d if i < self.sx else d) * g.uniform(.45, 1.15)
            top = line[i]+g.uniform(2, 15)
            self.poly(color, [(i, top), (i+dx*.42, top+d*.32),
                              (i+dx, top+d), (i+dx*.28, top+d*.47)])
        return line

    def cypress(self, g, x, y, h, dark, light):
        reach = h*g.uniform(.05, .095)
        lean = g.uniform(-.025, .025)*h
        self.stroke(dark, x, y, lean, -h*.93, reach*.42)
        for side, color in ((0, dark), (-.45, light)):
            for _ in range(95):
                t = g.uniform(.07, .98)
                w = (sin(pi*t)**.54)*(1.35-.8*t)*reach
                px = x+t*lean + w*(side + g.uniform(-.4, .4)*(1+side))
                self.oval(color, px, y-h*t, w*g.uniform(.27, .7)*(1+side), h*g.uniform(.01, .04))

    def village(self):
        self.ridge("peaks", [369, 276, 350, 476, 414, 340, 273], self.rock, 72)
        self.ridge("canyons", [338, 409, 448, 518, 455, 415, 406],
                   mix(self.rock, self.hill, .55), 39)
        edge = self.ridge("foothills", [421, 472, 524, 550, 494, 443, 392], self.hill, 24)
        g = self.rng("houses")
        dark = mix(self.hill, self.ink, .47)
        for _ in range(520):
            x = g.randrange(W)
            y = edge[x] + g.uniform(5, 104)
            if y > 593:
                continue
            if g.random() < .54:
                for _ in range(5):
                    self.oval(mix(self.hill, dark, g.uniform(.22,.79)), x+g.uniform(-12,12),
                              y+g.uniform(-3,3), g.uniform(3,9), g.uniform(1,5))
            elif g.random() < .76:
                self.stroke(mix(self.cream, self.hill, g.uniform(.1,.8)), x, y, g.uniform(3, 18), 0, g.uniform(1, 6))
                if self.night:
                    self.oval(self.sun, x+2, y, 1.5, 1.3)
            else:
                self.cypress(g, x, y, g.uniform(11, 32), dark, dark)
        x = g.randint(580, 831)
        y = edge[x] + 8
        self.poly(self.cream, [(x-36,y-23),(x+36,y-23),(x+36,y+2),(x-36,y+2)])
        if "castle" in self.motifs:
            for offset, h in [(-30, 42), (0, 68), (30, 49)]:
                a = x+offset
                self.stroke(self.cream, a, y, 0, -h, 16)
                self.stroke(self.rock, a+5, y, 0, -h, 6)
                self.stroke(dark, a, y-h+6, 0, 7, 4)
                self.poly(self.clay, [(a-11,y-h), (a,y-h-26), (a+11,y-h)])
        else:
            # Low stucco observatory up on the ridge.
            for offset, r in [(-30, 7), (0, 14), (30, 7)]:
                self.oval(dark, x+offset, y-23, r, r)
                self.stroke(self.cream, x+offset-r, y-19, 2*r, 0, 9)
            for dx in range(-30, 31, 8):
                self.stroke(dark, x+dx, y-11, 0, 8, 4)
        self.stroke(dark, 0, 596, W, 0, 12)
        if "bird" in self.motifs:
            g = self.rng("flock")
            for i in range(7):
                x = self.sx - 290 + i*41
                y = self.sy - 54 + g.uniform(-34, 34) - i*9
                r = g.uniform(5, 15)
                for sign in [-1, 1]:
                    self.poly(self.ink, [(x,y), (x+sign*r*.5,y-r*.48), (x+sign*r,y-r*.43),
                                         (x+sign*r*.46,y-r*.3), (x,y+2)])

    def reservoir(self):
        g = self.rng("lake")
        shore = mix(self.water, self.haze, .73)
        for y in range(600, 981):
            self.stroke(mix(shore, self.water, ((y-600)/320)**.58), 0, y, W, 0, 1.5)
        for _ in range(4500):
            x, y = g.uniform(0, W), g.uniform(601, 944)
            t = (y-600)/320
            color = mix(shore, self.water, t**.58)
            length = g.uniform(3, 73)*(.3+t)
            shade = self.ink if g.random() < .66 else self.haze
            self.stroke(mix(color, shade, g.uniform(.12,.31)), x, y, length, 0, g.uniform(.4, 3))
        for _ in range(830):
            t = g.random()
            x = self.sx + g.gauss(0, 33 + 104*t)
            self.stroke(mix(self.sun, self.water, g.uniform(.05,.6)), x, 602 + 285*t,
                        g.uniform(1, 53), 0, g.uniform(.6, 3.2))
        if "sails" in self.motifs:
            for x, y, h in [(829, 744, 88), (934, 695, 48), (1278, 651, 26)]:
                self.poly(self.shine, [(x,y-h), (x-2,y-8), (x-h*.39,y-9)])
                self.poly(self.cream, [(x+2,y-h*.79), (x+2,y-8), (x+h*.21,y-10)])
                self.stroke(self.ink, x-h*.4,y,h*.68,0,max(1,h*.06))
                self.stroke(mix(self.cream,self.water,.45), x-h*.25,y+7,h*.27,0,2)

    def thicket(self, g, x, y, size, back=False):
        dark = mix(self.ink, self.hill, .32 if back else .02)
        light = mix(self.leaf, self.haze, .13 if back else .09)
        self.oval(dark, x, y-size*.17, size*.9, size*.31)
        for _ in range(40):
            dx = g.uniform(-.9,.9)*size
            dy = (1-abs(dx)/size)*g.uniform(-.17,-.73)*size
            color = mix(dark, light, g.random()*.42)
            self.oval(color, x+dx, y+dy, g.uniform(.11,.21)*size, g.uniform(.1,.22)*size)
            a, b = x+dx, y+dy-.14*size
            angle = g.uniform(-.24,.34)
            for _ in range(8):
                px, py = a+g.uniform(-.13,.12)*size, b+g.uniform(-.07,.07)*size
                self.stroke(mix(color,light,g.random()**2), px, py,
                            angle*size*.15, -g.uniform(.012,.065)*size, g.uniform(.008,.038)*size)

    def palm(self, g, x, y, height, radius, lean):
        # Bent tapering trunk, then a fan of curved fronds and drooping leaflets.
        for i in range(160):
            t = i/160
            u = x+lean*(t**1.55)
            v = y-height*t
            width = height*(.027-.016*t)
            self.stroke(self.ink, u, v, lean*.008, -height*.009, width)
            self.stroke(mix(self.ink,self.clay,g.uniform(.18,.85)), u+width*.38, v,
                        lean*.008, -height*.009, width*.23)
        x += lean
        y -= height
        self.oval(self.ink, x, y+8, radius*.132, radius*.18)
        for side in [-1, 1]:
            for i in range(14):
                angle = -1.27 + i*.17 + g.uniform(-.16,.16)
                length = radius*g.uniform(.65,1.1)
                color = mix(self.ink, self.leaf, g.uniform(.05,.74))
                px,py = x,y
                for j in range(1, 56):
                    t = j/55
                    cx = x+side*length*t*(cos(angle)+.22*(1-t))
                    cy = y+length*t*(sin(angle)-.58+.87*t)
                    self.stroke(color, px, py, cx-px, cy-py, (1-t)*radius*.037+.6)
                    spread = sin(pi*t)**.73*length*g.uniform(.06,.22)
                    for m in [-1, 1]:
                        dx = side*spread*(.43-m*sin(angle)+g.uniform(-.2,.2))
                        dy = spread*(1.03+m*cos(angle)+g.uniform(-.2,.2))
                        self.stroke(mix(color,self.ink,g.random()*.4), cx,cy,dx,dy,
                                    (.72+1-t)*radius*.016)
                    px,py = cx,cy

    def house(self, x, y, s, g):
        def shape(col, *pts):
            self.poly(col, [(x+px*s, y+py*s) for px,py in pts])
        shade = mix(self.clay,self.hill,.53)
        roof = mix(self.clay,self.ink,.28)
        glass = self.shine if self.night else self.ink
        shape(self.cream, (0,0),(0,-94),(67,-136),(131,-94),(131,0))
        shape(shade, (131,-94),(271,-118),(271,-10),(131,0))
        shape(roof,(67,-136),(216,-151),(287,-117),(131,-91))
        for i in range(40):
            a = i*3.7
            self.stroke(mix(roof,self.clay,g.random()), x+(67+a)*s,y+(-136-.10*a)*s,
                        (66+a*.05)*s,(44-.07*a)*s,2*s)
        shape(self.clay, (-12,-93),(65,-144),(145,-94),(140,-86),(66,-135),(-8,-85))
        shape(self.cream, (174,-119),(174,-157),(191,-157),(191,-122))
        shape(shade,(191,-157),(204,-160),(204,-127),(191,-122))
        shape(roof,(169,-156),(169,-163),(205,-166),(205,-160))
        for dx,dy in [(25,-68),(84,-68),(58,-99),(158,-82),(214,-90)]:
            self.oval(glass,x+(dx+9)*s,y+dy*s,9*s,10*s)
            shape(glass,(dx,dy),(dx+18,dy),(dx+18,dy+23),(dx,dy+23))
            self.stroke(roof,x+(dx-2)*s,y+(dy+24)*s,23*s,0,2*s)
        shape(self.ink,(55,0),(55,-40),(77,-40),(77,0))

    def foreground(self):
        g = self.rng("shore")
        dark = mix(self.hill,self.ink,.56)
        for side in (1, -1):
            def x(d):
                return d if side == 1 else W-d
            reach = g.randint(430,640)
            points = [(x(i), 564+i*.217+g.uniform(-5,6)) for i in range(0,reach,15)]
            self.poly(dark, [*points,(x(0),points[-1][1])])
            for a,b in points:
                self.thicket(g,a,b,g.uniform(13,55),True)
        for x in (1610, 1690, 1730, 1790, 1880):
            self.cypress(g, x, 740, g.uniform(280,470), self.ink, self.leaf)
        self.poly(self.ink, [(0,678),(800,903),(998,951),(W,718),(W,H),(0,H)])
        self.house(1435, 789, .78, g)
        self.house(1658, 810, 1.26, g)
        self.poly(self.ink, [(1247,861),(W,745),(W,870)])
        for x in range(1120,2020,29):
            self.thicket(g,x,923-(x-1120)*.21,g.uniform(54,118))
        self.cypress(g, 1410, 859, 303, self.ink, self.leaf)
        self.cypress(g, 1371, 860, 206, self.ink, self.leaf)
        self.palm(g, 470,850, g.uniform(485,573), g.uniform(99,124), g.uniform(-20,47))
        self.palm(g, 290,831, g.uniform(635,705), g.uniform(122,148), g.uniform(-33,25))
        for x in range(-15,790,31):
            self.thicket(g,x,742+x*.27,g.uniform(48,146))
        if "trees" in self.motifs:
            self.palm(self.rng("trees"), 88,763, 417, 122, -36)
        # A low wall and an ochre path overlook the water.
        self.poly(mix(self.cream,self.rock,.45), [(0,920),(W,920),(W,H),(0,H)])
        self.poly(mix(self.hill,self.clay,.48), [(0,871),(W,871),(W,942),(0,942)])
        self.stroke(self.cream,0,867,W,0,15)
        masonry = self.rng("stone")
        for x in range(-50, W, 170):
            seam = x+masonry.randint(-20,25)
            self.stroke(self.hill,seam,860,3,14,1)
            self.stroke(self.clay,seam,875,0,9,1)
        for _ in range(780):
            x, y = masonry.uniform(0,W), masonry.uniform(875,941)
            self.stroke(mix(self.hill,self.clay,masonry.uniform(.31,.69)), x, y,
                        masonry.uniform(2,42), 0, masonry.uniform(.6,3.6))
        for _ in range(1250):
            x,y = g.uniform(0,W), g.uniform(946,H)
            self.stroke(mix(self.cream,self.rock,g.uniform(.16,.82)),x,y,g.uniform(2,32),0,g.uniform(.3,4))
        self.props()
        self.poly(self.ink, [(0,937),(606,987),(713,H),(0,H)])
        self.poly(self.ink, [(W,931),(1352,966),(1263,H),(W,H)])
        for x in [*range(0,667,52), *range(1360,2020,46)]:
            self.thicket(g, x, 1027+g.uniform(-29,24), g.uniform(93,166))
        for x in [*range(0,677,41), *range(1365,1920,36)]:
            self.thicket(g, x, 1136, g.uniform(115,190))
        flowers = "flowers" in self.motifs
        for _ in range(225 if flowers else 43):
            x = g.choice([g.randrange(0,603),g.randrange(1400,W)])
            y = g.uniform(926,1100)
            h = g.uniform(17,82)
            self.stroke(mix(self.leaf,self.cream,.21),x,y,g.uniform(-17,17),h,1.5)
            color = mix(self.clay,self.cream,g.random()**3)
            r = g.uniform(3,11)
            self.oval(color,x,y,r,r*.68)
            self.oval(color,x+r*.5,y-r*.5,r*.65,r*.4)
            self.oval(self.cream,x+r*.15,y-r*.35,r*.24,r*.23)

        g = self.rng("agave")
        for x, y, height in [(86,1080,198), (586,1113,144), (1638,1085,171), (1833,1140,223)]:
            for i in range(13):
                angle = g.uniform(-1.28,1.28)
                length = height*g.uniform(.58, 1.18)
                a = x + length*sin(angle)
                b = y - length*cos(angle)
                c = x + .38*length*sin(angle)
                d = y - .52*length*cos(angle)
                color = mix(self.ink, self.leaf, g.uniform(.03,.83))
                self.poly(color, [(x,y),(c-18,d),(a,b),(c+18,d),(x+7,y)])
                self.poly(mix(color,self.haze,.11), [(x,y),(c-14,d),(a,b),(c,d)])
                self.stroke(mix(color, self.haze, .28), c-18, d, a-c+18, b-d, 1.8)

    def props(self):
        g = self.rng("books")
        if "dog" in self.motifs:
            # A little dark, alert chihuahua seen in profile.
            x,y = 935,991
            self.oval(self.hill,x,y+2,67,4)
            self.oval(self.ink,x,y-37,42,17)
            self.oval(self.ink,x+27,y-51,16,23)
            self.oval(self.ink,x+34,y-66,18,17)
            self.oval(self.ink,x+49,y-61,13,7)
            self.poly(self.ink,[(x+23,y-71),(x+12,y-97),(x+42,y-77),(x+48,y-93),(x+48,y-68)])
            for xx, foot in [(-31,-39),(-21,-16),(21,19),(30,36)]:
                self.stroke(self.ink,x+xx,y-32,foot-xx,32,6)
                self.oval(self.ink,x+foot+2,y-1,5,3)
            self.oval(self.cream,x+42,y-69,2,2)
            self.stroke(self.clay,x+12,y-52,29,6,5)
            self.pen.arc((2*x-130,2*y-140,2*x-61,2*y-73),60,244,self.ink,width=11)
        if "skateboard" in self.motifs:
            x,y = 1052,1019
            self.oval(self.hill,x,y+1,75,5)
            for dx in [-37,37]:
                self.oval(self.ink,x+dx,y-6,8,8)
            self.poly(self.clay,[(x-72,y-25),(x-48,y-17),(x+48,y-17),(x+72,y-25),
                                (x+55,y-10),(x-55,y-10)])
            self.stroke(self.ink,x-55,y-18,110,0,3)
        if "books" in self.motifs:
            for i,col in enumerate([self.clay,self.ink,self.cream,self.hill]):
                self.stroke(col,820+g.randint(-5,5),858-i*10,64,0,10)
        if "guitar" in self.motifs:
            self.oval(self.clay,1164,912,33,32)
            self.oval(self.clay,1173,878,24,26)
            self.stroke(self.ink,1171,882,26,-100,9)
            self.stroke(self.clay,1193,798,6,-23,16)
            self.oval(self.ink,1170,890,10,10)
            self.stroke(self.ink,1151,917,23,6,4)

    def paper(self):
        """Misregistration, pigment granulation and fine tooth, in strips."""
        g = np.random.default_rng(self.rng("grain").getrandbits(64))
        w, h = self.image.size
        def noise(scale, vertical=1):
            data = g.normal(128,39,(round(h/scale*vertical),round(w/scale)))
            return Image.fromarray(np.clip(data,0,255).astype("uint8"))
        fields = [noise(27), noise(7,2), noise(4), noise(6)]
        # Sample full-field noise in strips for seamless grain.
        for y in range(0,h,120):
            def sample(im):
                box = (0, y*im.height/h, im.width, (y+120)*im.height/h)
                a = im.resize((w,120), Image.Resampling.BILINEAR,box=box)
                return np.asarray(a).astype(np.float32)-128
            block = np.asarray(self.image.crop((0,y,w,y+120))).astype(np.float32)
            tooth = g.standard_normal((120,w),dtype=np.float32)
            scatter = sample(fields[1])
            grain = 5*tooth + .092*sample(fields[0]) + .11*scatter
            xx = np.rint(.019*sample(fields[2]) + .49*tooth).astype(int) + np.arange(w)
            yy = np.rint(.021*sample(fields[3]) + .009*scatter).astype(int) + np.arange(120)[:,None]
            warped = block[yy.clip(0,119),xx.clip(0,w-1)]
            result = np.clip(warped + grain[:,:,None],0,255).astype(np.uint8)
            self.image.paste(Image.fromarray(result),(0,y))


def render(palette: list[str], motifs: list[str], seed: int, hour: int) -> bytes:
    """Make an opaque 3840 by 2160 landscape JPEG, with no source metadata."""
    scene = Print(palette, motifs, seed, hour)
    scene.skywash()
    scene.village()
    scene.reservoir()
    scene.foreground()
    scene.paper()
    data = BytesIO()
    scene.image.save(data, "JPEG", quality=93, subsampling=0)
    return data.getvalue()
