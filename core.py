"""Everything about the charms that is the same on Linux, Windows and Mac."""
import json
import math
import os
import random
import sys
import time

import art
import own
import places
import sound
from toolkit import cairo, text

HEIGHT = 720
GRAVITY, SPRING, PULL = 1800, 220, 90
WEEK = 7 * 86400
WATCHERS = ("eye", "rakshas")  # charms whose eyes follow you
WARNINGS = ["बुरी नज़र वाले, तेरा मुँह काला!", "हाय! Who is staring at this screen?", "Nazar hatao, kaam pe lag jao!",
            "I am watching. Always."]
BLESSINGS = [
    "Good things are on their way.", "Shubh labh! May today add up.", "Your code compiles on the first try.",
    "A calm mind wins the day.", "Someone is thinking well of you.", "Small steps still get there.",
    "Chai first. Then everything else.", "What you seek is a good night's sleep away.",
    "Luck likes people who start.", "Today's obstacle is tomorrow's story.",
]
DEFAULTS = dict(scale=.8, sound=True, breeze=True, hourly=False, rolled=False, through=False, blocked=0, timers=[], charms=[
    dict(kind="nimbu", x=.06, length=70), dict(kind="eye", x=.14, length=110),
    dict(kind="bell", x=.86, length=80), dict(kind="diya", x=.94, length=125)])


class Charm:
    def __init__(self, data, width):
        self.kind = data["kind"]
        self.name, self.w, self.h, self.thread = art.KINDS[self.kind]
        self.length = data.get("length", 90)
        self.own = dict(data.get("own") or {})  # what its owner chose
        self.hung = data.get("hung") or time.time()
        self.lit = data.get("lit", True)
        self.ax = data["x"] * width
        self.x, self.y = self.ax, 10.0
        self.vx = self.vy = self.ang = self.va = 0.0
        self.clap = self.vclap = 0.0
        self.hold = None                 # where the pointer is pulling the charm to
        self.last_ring = 0
        self.old = None                  # area painted last frame
        self.bubble, self.bubble_t = "", 0
        self.rings = []
        self.s = dict(look=[0, 0], blink=0, lag=0, fresh=1, squash=0, shake=0, t=random.random() * 9, clap=0,
                      shed=0, bare=2, roar=0, lit=float(self.lit), tubes=[], glow=0)
        self.blinking = 0
        self.tube_v = []
        self.dress()

    def dress(self):
        """Applies what the owner chose."""
        if self.kind == "chime":
            o = self.own = own.design(self.own)
            self.s.update(tubes=[0.0] * o["tubes"], colour=own.COLOURS[o["colour"]][1], tag=o["tag"])
            self.tube_v = [0.0] * o["tubes"]
        elif self.kind == "picture":
            image = None
            try:
                image = text.load_picture(own.path(self.own["picture"]))
                self.w, self.h = self.own["w"], self.own["h"] + 10
            except Exception as e:             # shown as an empty frame
                print("Could not show a picture:", e, file=sys.stderr)
            self.s.update(image=image, w=self.w, h=self.h - 10, frame=self.own.get("frame", True))

    def dump(self, width):
        d = dict(kind=self.kind, x=self.ax / width, length=self.length, hung=self.hung, lit=self.lit)
        return dict(d, own=self.own) if self.own else d

    def center(self, scale, along=.5):
        d = self.h * scale * along
        return self.x - math.sin(self.ang) * d, self.y + math.cos(self.ang) * d

    def hit(self, px, py, scale):
        dx, dy = px - self.x, py - self.y
        along = -dx * math.sin(self.ang) + dy * math.cos(self.ang)
        across = dx * math.cos(self.ang) + dy * math.sin(self.ang)
        return -8 < along < self.h * scale + 4 and abs(across) < self.w * scale / 2 + 4

    def step(self, dt, wind):
        s = self.s
        if self.hold:
            tx, ty = self.hold
            self.ax += (tx - self.ax) * (1 - math.exp(-12 * dt))
            dx, dy = tx - self.ax, max(4, ty)
            d, top = math.hypot(dx, dy), self.length + PULL
            if d > top:
                dx, dy = dx * top / d, dy * top / d
            ease = 1 - math.exp(-30 * dt)
            nx, ny = self.x + (self.ax + dx - self.x) * ease, self.y + (dy - self.y) * ease
            for attr, v in (("vx", (nx - self.x) / dt), ("vy", (ny - self.y) / dt)):
                old = getattr(self, attr)
                setattr(self, attr, old + (max(-1800, min(1800, v)) - old) * .3)
            self.x, self.y = nx, ny
        else:
            dx, dy = self.x - self.ax, self.y
            d = math.hypot(dx, dy) or 1
            ux, uy = dx / d, dy / d
            fx, fy = wind - self.vx * .7, GRAVITY - self.vy * .7
            stretch = d - self.length
            if stretch > 0:              # a thread pulls but never pushes
                f = SPRING * stretch + 7 * (self.vx * ux + self.vy * uy)
                fx -= f * ux
                fy -= f * uy
            self.vx += fx * dt
            self.vy += fy * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y < 2:
                self.y, self.vy = 2, abs(self.vy) * .3
        slack = math.hypot(self.x - self.ax, self.y) < self.length * .9
        target = 0 if slack else math.atan2(self.ax - self.x, max(self.y, 1))
        target = max(-1.3, min(1.3, target))
        self.va += (110 * (target - self.ang) - 7 * self.va) * dt
        self.ang += self.va * dt
        # loose parts trail behind the body
        s["lag"] += (max(-1.2, min(1.2, self.va * .16 + self.vx * .0012)) - s["lag"]) * min(1, 9 * dt)
        self.vclap += (-60 * (self.clap + self.ang * .8) - 1.6 * self.vclap - self.va * 5) * dt
        self.clap += self.vclap * dt
        if abs(self.clap) > .42:
            self.clap = math.copysign(.42, self.clap)
            self.vclap *= -.5
            self.struck = abs(self.vclap)
        s["clap"] = self.clap
        for i in range(len(self.tube_v)):
            self.tube_v[i] += (-130 * s["tubes"][i] - 2.6 * self.tube_v[i]) * dt
            s["tubes"][i] += self.tube_v[i] * dt

    struck = 0

    def animate(self, dt):
        s = self.s
        s["t"] += dt
        for k, rate in (("shake", 1.6), ("squash", 4), ("shed", .5), ("glow", .6), ("roar", .7)):
            s[k] = max(0, s[k] - rate * dt)
        s["lit"] += ((1 if self.lit else 0) - s["lit"]) * min(1, 8 * dt)
        self.blinking = max(0, self.blinking - dt)
        s["blink"] = math.sin(self.blinking / .28 * math.pi) if self.blinking else 0
        s["fresh"] = max(0, min(1, 1.15 - (time.time() - self.hung) / WEEK))
        self.bubble_t = max(0, self.bubble_t - dt)
        self.rings = [(age + dt, col) for age, col in self.rings if age + dt < 1.1]

    def busy(self):
        s = self.s
        return bool(self.hold or self.rings or self.bubble_t or self.blinking or s["shake"] or s["squash"]
                    or s["shed"] or s["glow"] or s["roar"] or abs(s["lit"] - self.lit) > .02
                    or self.speed > 1.5 or abs(self.va) > .015 or abs(self.vclap) > .03
                    or any(abs(v) > .02 for v in self.tube_v))

    def say(self, text, secs=3.5):
        self.bubble, self.bubble_t = text, secs

    def bounds(self, scale, width):
        cx, cy = self.center(scale)
        r = math.hypot(self.w, self.h) * scale / 2 + 14
        if self.rings:
            r = max(r, 135 * scale)
        x0, x1 = min(self.ax - 12, cx - r), max(self.ax + 12, cx + r)
        y1 = cy + r
        if self.bubble_t:
            x0, x1, y1 = min(x0, cx - 290), max(x1, cx + 290), y1 + 80
            if cx < 290:
                x1 = max(x1, 300)
            if cx > width - 290:
                x0 = min(x0, width - 300)
        return int(x0), 0, int(x1 - x0) + 2, int(y1) + 2

    def draw(self, c, scale, width):
        # thread
        slack = max(0, self.length - math.hypot(self.x - self.ax, self.y))
        mx = (self.ax + self.x) / 2 - self.s["lag"] * 8 + slack * .35
        my = self.y / 2 + slack * .5
        for col, w in (((0, 0, 0, .35), 3.2), ((*self.thread, 1), 2)):
            c.set_source_rgba(*col)
            c.set_line_width(w)
            c.move_to(self.ax, 0)
            c.curve_to(self.ax, my * .6, mx, my, self.x, self.y + 2)
            c.stroke()
        art.bead(c, self.ax, 3, 5, (.93, .72, .28))
        cx, cy = self.center(scale)
        for age, col in self.rings:
            c.set_source_rgba(*col, .6 * (1 - age / 1.1))
            c.set_line_width(3)
            c.arc(cx, cy, (35 + age * 85) * scale, 0, math.tau)
            c.stroke()
        c.save()
        c.translate(self.x, self.y)
        c.rotate(self.ang)
        c.scale(scale, scale)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        art.DRAW[self.kind](c, self.s)
        c.restore()
        if self.bubble_t:
            self.draw_bubble(c, cx, self.center(scale, 1)[1] + 16, width)

    def draw_bubble(self, c, cx, y, width):
        a = min(1, self.bubble_t * 3)
        lay, w, h = text.layout(self.bubble, 260)
        w, h = w + 26, h + 16
        x = max(6, min(width - w - 6, cx - w / 2))
        tip = max(x + 16, min(x + w - 16, cx))
        c.new_path()
        for ox, oy, ang in ((w - 11, 11, -90), (w - 11, h - 11, 0), (11, h - 11, 90), (11, 11, 180)):
            c.arc(x + ox, y + oy, 11, math.radians(ang), math.radians(ang + 90))
        c.line_to(tip - 7, y)
        c.line_to(tip, y - 8)
        c.line_to(tip + 7, y)
        c.close_path()
        c.set_source_rgba(.13, .10, .16, .94 * a)
        c.fill_preserve()
        c.set_source_rgba(.95, .75, .35, .8 * a)
        c.set_line_width(1.2)
        c.stroke()
        c.set_source_rgba(1, .97, .9, a)
        text.show(c, lay, x + 13, y + 8)

Charm.touched = 0
Charm.speed = 0
Charm.was_busy = False


class Show:
    """The charms, how they move and what they do. A window class adds:
    place, redraw, redraw_area, set_input, later, cancel, cursor, notify, ask_file, ask_text and quit."""

    def load(self):
        self.cfg = json.loads(json.dumps(DEFAULTS))
        try:
            with open(places.CONFIG, encoding="utf-8") as f:
                self.cfg.update(json.load(f))
        except FileNotFoundError:
            pass
        except (ValueError, OSError) as e:
            print("Ignoring unreadable settings:", e, file=sys.stderr)
        self.particles, self.p_old = [], None
        self.roll = 1.0 if self.cfg["rolled"] else 0.0
        self.tab = False                       # True while only the small pull-tab is on screen
        self.press = None
        self.pointer = None
        self.gust, self.gust_dir, self.next_gust = 0, 1, time.time() + 6
        self.next_blink = time.time() + 3
        self.hour = time.localtime().tm_hour
        self.shape_key = None
        self.source = 0
        self.clock = 0
        self.last = time.monotonic()
        self.width, self.h = 1920, HEIGHT
        self.place()
        valid = [d for d in self.cfg["charms"] if d.get("kind") in art.KINDS]
        self.charms = [Charm(d, self.width) for d in valid or DEFAULTS["charms"]]

    def begin(self):
        for c in self.charms:
            if c.kind == "nimbu" and time.time() - c.hung > WEEK:
                c.say("This nimbu mirchi has dried out. Double-click to hang a fresh one.", 8)
        self.wake()

    def command(self, args, first):
        if "--gust" in args:
            self.blow()
        elif "--ring" in args:
            self.toll(1)
        elif "--click-through" in args:
            self.set_through(not self.cfg["through"])
        elif not first:                       # launching again rolls the charms up or down
            self.set_rolled(not self.cfg["rolled"])

    def screen_changed(self):
        old = self.width
        self.place()
        for c in self.charms:
            c.ax *= self.width / old
            c.x *= self.width / old
        self.shape_key = None
        self.redraw()
        self.wake()

    def tab_at(self, width):
        return int(max(0, min(width - 44, self.charms[0].ax - 22)))

    def update_shape(self):
        sc = self.cfg["scale"]
        if self.tab:
            key, rects = "tab", [(0, 0, 44, 30)]
        elif self.roll > .02:
            key, rects = "none", []
        elif self.cfg["through"]:            # only the bead on the edge takes clicks
            rects = [(round(c.ax) - 11, 0, 22, 14) for c in self.charms]
            key = ("through", *rects)
        else:
            rects = []
            for c in self.charms:            # three slices follow the tilt closely
                for i in range(3):
                    x, y = c.center(sc, (i + .5) / 3)
                    hw, hh = c.w * sc / 2, c.h * sc / 6 + 3
                    rects.append((round((x - hw) / 4) * 4, round((y - hh) / 4) * 4, int(2 * hw), int(2 * hh) + 4))
            key = tuple(rects)
        if key != self.shape_key:
            self.shape_key = key
            self.set_input(rects)

    def save(self):
        self.cfg["charms"] = [c.dump(self.width) for c in self.charms]
        try:
            places.write(places.CONFIG, json.dumps(self.cfg, indent=1))
        except OSError as e:
            print("Could not save settings:", e, file=sys.stderr)

    # ---- animation ----------------------------------------------------
    def wake(self):
        if self.source:
            self.cancel(self.source)
        self.last = time.monotonic()
        self.source = self.later(8, self.tick)

    def tick(self):
        self.source = 0
        now = time.monotonic()
        dt = min(.05, max(.001, now - self.last))
        self.last = now
        self.events()
        busy = self.advance(dt)
        if self.tab:
            delay = 500
        elif busy:
            delay = 14
        elif any(c.kind == "diya" and c.lit for c in self.charms):
            delay = 70                         # just the flame
        else:
            delay = 200
        if self.source:                        # an event above already called wake()
            self.cancel(self.source)
        self.source = self.later(delay, self.tick)

    def events(self):
        now = time.time()
        due = [t for t in self.cfg["timers"] if t[0] <= now]
        if due:
            self.cfg["timers"] = [t for t in self.cfg["timers"] if t[0] > now]
            self.save()
            for _, label in due:
                self.alarm(f"Time's up: {label}")
        hour = time.localtime().tm_hour
        if hour != self.hour:
            self.hour = hour
            if self.cfg["hourly"] and not self.tab:
                self.toll(hour % 12 or 12)
        if now > self.next_gust:
            self.next_gust = now + random.uniform(18, 40)
            if self.cfg["breeze"] and not self.tab:
                self.gust, self.gust_dir = random.uniform(.25, .5), random.choice((-1, 1))
        if now > self.next_blink:
            self.next_blink = now + random.uniform(3, 8)
            for c in self.charms:
                if c.kind in WATCHERS and not self.tab:
                    c.blinking = .28
                    if not self.pointer:
                        c.s["look"] = [random.uniform(-.8, .8), random.uniform(-.4, .6)]

    def advance(self, dt):
        if self.tab:
            return False
        goal = 1.0 if self.cfg["rolled"] else 0.0
        rolling = abs(goal - self.roll) > .001
        if rolling:
            self.roll += (goal - self.roll) * min(1, 7 * dt) + math.copysign(.1 * dt, goal - self.roll)
            if abs(goal - self.roll) < .01:
                self.roll = goal
            self.redraw()
            self.shape_key = None if self.roll == goal else self.shape_key
        if self.roll == 1:
            self.tab, self.shape_key = True, None
            self.place()
            self.update_shape()
            self.redraw()
            return False
        sc = self.cfg["scale"]
        self.clock += dt
        self.gust = max(0, self.gust - dt * .16)
        n = max(1, math.ceil(dt / .006))
        before = [(c.x, c.y) for c in self.charms]
        for _ in range(n):
            h = dt / n
            for i, c in enumerate(self.charms):
                wind = self.gust * self.gust_dir * 620 * (.55 + .45 * math.sin(self.clock * 2.6 - c.ax * .004))
                c.step(h, wind)
            self.collide(sc)
        for c, (x, y) in zip(self.charms, before):
            # real movement: charms leaning on each other keep some velocity while standing still
            c.speed = math.hypot(c.x - x, c.y - y) / dt
        look = self.pointer
        held = next((c for c in self.charms if c.hold), None)
        if held:
            look = held.center(sc)
        rects = []
        any_busy = rolling or bool(self.particles) or self.gust > 0
        for c in self.charms:
            c.animate(dt)
            if c.kind in WATCHERS and look and held is not c:
                ex, ey = c.center(sc, .38)
                dx, dy = look[0] - ex, look[1] - ey
                d = max(math.hypot(dx, dy), 30)
                for k, v in enumerate((dx / d, dy / d)):
                    c.s["look"][k] += (v - c.s["look"][k]) * min(1, 10 * dt)
                any_busy = True
            if c.struck:
                v, c.struck = c.struck, 0
                # breeze alone should not nag you with ringing
                if c.kind == "bell" and v > 1.2 and (c.hold or time.time() - c.touched < 6):
                    self.ring(c, min(.8, v / 9), push=False)
            busy = c.busy()
            any_busy |= busy
            if busy or self.gust > 0 or (look and c.kind in WATCHERS) or (c.kind == "diya" and c.lit) or c.old is None \
                    or c.was_busy:
                new = c.bounds(sc, self.width)
                rects += [new, c.old or new]
                c.old = new
            c.was_busy = busy
        for p in self.particles:
            p["life"] -= dt
            p["vy"] += p["g"] * dt
            p["x"] += (p["vx"] + (math.sin(p["life"] * 6) * 30 if p["kind"] == "petal" else 0)) * dt
            p["y"] += p["vy"] * dt
            p["rot"] += p["spin"] * dt
        self.particles = [p for p in self.particles if p["life"] > 0 and p["y"] < self.h]
        pr = None
        if self.particles:
            xs, ys = [p["x"] for p in self.particles], [p["y"] for p in self.particles]
            pr = (int(min(xs)) - 14, int(min(ys)) - 14, int(max(xs) - min(xs)) + 28, int(max(ys) - min(ys)) + 28)
        rects += [r for r in (pr, self.p_old) if r]
        self.p_old = pr
        if not rolling:
            for r in rects:
                self.redraw_area(*r)
        self.update_shape()
        return any_busy

    def collide(self, sc):
        for i, a in enumerate(self.charms):
            for b in self.charms[i + 1:]:
                (x1, y1), (x2, y2) = a.center(sc), b.center(sc)
                dx = x2 - x1
                gap = (a.w + b.w) * sc / 2 * .85 - abs(dx)
                if gap <= 0 or abs(y2 - y1) > (a.h + b.h) * sc / 2 * .85:
                    continue
                side = 1 if dx >= 0 else -1
                hit = (a.vx - b.vx) * side
                for c, sign in ((a, -side), (b, side)):
                    if not c.hold:
                        c.x += sign * gap * .06
                        if hit > 0:
                            c.vx += sign * hit * .45
                if hit > 90:
                    for c in (a, b):
                        if c.kind == "bell":
                            self.ring(c, min(.7, hit / 700), push=False)
                        elif c.kind == "chime":
                            self.strum(c, min(.7, hit / 700))

    # ---- drawing ------------------------------------------------------
    def paint(self, c, x0, x1):
        if self.tab:
            art.line(c, (.72, .5, .16, 1), 2, (22, 0), (22, 14))
            art.bead(c, 22, 17, 8, (.10, .25, .75))
            art.disc(c, 22, 17, 4, (1, 1, 1, 1))
            art.disc(c, 22, 17, 2, (.03, .05, .15, 1))
            return
        c.translate(0, -self.roll * self.h)
        sc = self.cfg["scale"]
        order = sorted(self.charms, key=lambda q: (bool(q.hold), q.bubble_t > 0))
        for q in order:
            bx, _, bw, _ = q.bounds(sc, self.width)
            if bx < x1 and bx + bw > x0:
                q.draw(c, sc, self.width)
        for p in self.particles:
            art.particle(c, p)

    # ---- charm actions --------------------------------------------------
    def play(self, name, vol=.7):
        if self.cfg["sound"]:
            sound.play(name, vol)

    def burst(self, x, y, n, kind, cols, speed=120, g=300, r=4, life=1.4):
        for _ in range(n if len(self.particles) < 250 else 0):
            a, v = random.uniform(0, math.tau), random.uniform(.3, 1) * speed
            self.particles.append(dict(x=x, y=y, vx=math.cos(a) * v, vy=math.sin(a) * v, g=g, kind=kind,
                                       r=r * random.uniform(.6, 1.2), life=life * random.uniform(.6, 1.1),
                                       rot=a, spin=random.uniform(-5, 5), col=random.choice(cols)))

    def ring(self, c, vol=.7, push=True):
        if time.time() - c.last_ring < .22:
            return
        c.last_ring = time.time()
        c.rings.append((0, (1, .82, .35)))
        if push:
            side = random.choice((-1, 1))
            c.vx += side * 170
            c.vclap -= side * 7
        self.play("bell", vol)

    def play_own(self, c, vol=.7):
        """Plays the charm's own sound. False if it has none, or it can't be played."""
        path = own.path(c.own.get("sound"))
        if not path or path in sound.FAILED:
            return False
        if self.cfg["sound"]:
            sound.play_own(path, vol)
        return True

    def strum(self, c, vol=.6, tune=False):
        if time.time() - c.last_ring < .3:
            return
        c.last_ring = time.time()
        _, notes, order = own.TUNES[c.own["tune"]]
        tubes = len(c.tube_v)
        # low tubes on the left; with few tubes, notes past the last one wrap round
        order = [i % tubes for i in order] if tune and order else random.sample(range(tubes), min(4, tubes))
        mine = self.play_own(c, vol)
        for n, i in enumerate(order):
            def hit(i=i):
                if i < len(c.tube_v):          # the design may have changed meanwhile
                    c.tube_v[i] += random.choice((-1, 1)) * 2.2
                if not mine:
                    self.play(sound.note_name(notes[i]), vol)
                self.wake()
            self.later(1 + n * (190 if tune and c.own["tune"] != "breeze" else 130), hit)

    def activate(self, c, double=False):
        sc = self.cfg["scale"]
        c.touched = time.time()
        x, y = c.center(sc)
        if c.kind == "eye":
            self.cfg["blocked"] += 1
            c.blinking = .28
            c.rings += [(0, (.35, .65, 1)), (-.2, (.8, .92, 1))]
            c.say(f"Buri nazar blocked × {self.cfg['blocked']}")
            c.vy += 120
            self.play("ward", .5)
        elif c.kind == "nimbu":
            if double:
                self.refresh(c)
                return
            c.s["shake"] = c.s["squash"] = 1
            self.burst(*c.center(sc, .78), 9, "drop", [(1, .93, .35), (.95, .85, .2)], 90, 700, 3.4, .9)
            left = math.ceil((c.hung + WEEK - time.time()) / 86400)
            c.say(f"Fresh for {left} more day{'s' * (left != 1)}" if left > 0 else "Dried out. Double-click for a fresh one.")
            self.play("pop")
        elif c.kind == "bell":
            self.ring(c)
        elif c.kind == "marigold":
            c.s["shed"], c.s["bare"] = 1, random.randrange(5)
            self.burst(x, y, 20, "petal", [(1, .55, .05), (1, .75, .1), (.95, .4, .02)], 110, 95, 6, 3)
            c.vx += random.choice((-90, 90))
            self.play("whoosh", .35)
        elif c.kind == "diya":
            c.lit = not c.lit
            fx, fy = c.center(sc, .6)
            if c.lit:
                self.burst(fx, fy, 12, "star", [(1, .8, .3), (1, .6, .15)], 90, 40, 4, 1)
            else:
                self.burst(fx, fy, 7, "drop", [(.65, .65, .68)], 18, -90, 5, 1.1)
            self.play("pop" if c.lit else "whoosh", .4)
        elif c.kind == "chime":
            c.vx += random.choice((-110, 110))
            self.strum(c, tune=True)
        elif c.kind == "rakshas":
            c.s["roar"] = 1
            c.va += random.choice((-5, 5))
            c.rings.append((0, (1, .3, .1)))
            c.say(random.choice(WARNINGS))
            self.play("roar", .7)
        elif c.kind == "dream":
            c.s["glow"] = 1
            self.burst(x, c.center(sc, .27)[1], 14, "star", [(.8, .9, 1), (1, .95, .7), (.75, .7, 1)], 110, 25, 6, 1.8)
            c.say(random.choice(BLESSINGS), 4.5)
            self.play("magic", .45)
        elif c.kind == "picture":
            c.s["squash"] = 1
            c.va += random.choice((-4, 4))
            self.burst(x, y, 12, "star", [(1, .85, .35), (1, .95, .7), (.95, .6, .75)], 130, 60, 5, 1.2)
            if c.own.get("tag"):
                c.say(c.own["tag"])
            if not self.play_own(c):
                self.play("pop", .5)
        self.save()
        self.wake()

    # ---- your own things --------------------------------------------------
    def redesign(self, c, **changes):
        c.own.update(changes)
        c.dress()
        self.save()
        self.redraw()
        self.wake()

    def try_design(self, c, **changes):
        self.redesign(c, **changes)
        sound.prepare(sound.note_name(n) for n in own.TUNES[c.own["tune"]][1])
        c.last_ring = 0
        self.strum(c, tune=True)

    def hang_chime(self):
        c = self.add_charm("chime", own=own.surprise({}))
        c.say("A new chime! Right-click it to design your own.", 6)

    def hang_picture(self):
        def chosen(source):
            got = own.keep_picture(source)
            if not got:
                self.charms[0].say("I couldn't open that picture. Try a PNG or JPG.", 5)
                self.wake()
                return
            c = self.add_charm("picture", own=got)
            c.say("Right-click me to give me words or a sound.", 5)
        self.ask_file("Choose a picture to hang", "Pictures", own.PICTURES, chosen)

    def choose_sound(self, c):
        def chosen(source):
            name = own.keep_sound(source)
            if c not in self.charms or not name:
                own.forget(name)
                (c if c in self.charms else self.charms[0]).say(
                    "I can't use that sound. Try a WAV or MP3 under 30 MB.", 5)
                self.wake()
                return
            old = c.own.get("sound")
            self.redesign(c, sound=name)
            own.forget(old)
            c.say("This is my sound now!" if self.cfg["sound"] else "Saved. Turn on Sound in the menu to hear it.")
            self.play_own(c)
            self.later(1500, check)

        def check():
            if own.path(c.own.get("sound")) in sound.FAILED:
                c.say("I can't play that sound. Try a WAV file.", 5)
                self.wake()
        self.ask_file("Choose a sound", "Sounds", own.SOUNDS, chosen)

    def drop_sound(self, c):
        old = c.own.pop("sound", None)
        self.redesign(c)
        own.forget(old)

    def write_tag(self, c):
        chime = c.kind == "chime"
        self.ask_text("Name on the tag" if chime else "What should it say when clicked?", c.own.get("tag", ""),
                      lambda words: self.redesign(c, tag=" ".join(words.split())[:14 if chime else 120]))

    def refresh(self, c):
        c.hung = time.time()
        c.y, c.vy = 6, 0
        c.say("Fresh nimbu mirchi hung. Good for a week!")
        self.play("ward", .4)
        self.save()
        self.wake()

    def blow(self):
        self.gust, self.gust_dir = 1.0, random.choice((-1, 1))
        self.play("whoosh", .6)
        for c in self.charms:
            c.touched = time.time()
            if c.kind == "chime":
                self.strum(c, .5)
            if c.kind == "marigold":
                self.burst(*c.center(self.cfg["scale"]), 10, "petal", [(1, .55, .05), (1, .75, .1)], 130, 95, 6, 3)
        self.wake()

    def toll(self, n):
        bell = next((c for c in self.charms if c.kind == "bell"), None)

        def strike(left=n):
            if bell in self.charms:
                bell.touched = 0
                self.ring(bell, .6)
            else:
                self.play("bell", .6)
            self.wake()
            if left > 1:
                self.later(1100, lambda: strike(left - 1))
        strike()

    def alarm(self, text):
        self.set_rolled(False)
        who = next((c for c in self.charms if c.kind == "bell"), self.charms[0])
        who.say(text, 12)
        self.toll(3)
        self.notify(text)

    def set_through(self, on, c=None):
        self.cfg["through"] = on
        self.pointer = None
        (c or self.charms[0]).say("Clicks now pass through. Click the gold bead at the top to undo." if on
                                  else "Charms are clickable again.", 5 if on else 2.5)
        self.save()
        self.wake()

    def set_rolled(self, rolled):
        self.cfg["rolled"] = rolled
        if not rolled and self.tab:
            self.tab, self.shape_key = False, None
            self.place()
        self.save()
        self.redraw()
        self.wake()

    # ---- input ----------------------------------------------------------
    def at(self, x, y):
        if self.cfg["through"]:
            return next((c for c in reversed(self.charms) if abs(x - c.ax) <= 12 and y <= 15), None)
        sc = self.cfg["scale"]
        return next((c for c in reversed(self.charms) if c.hit(x, y, sc)), None)

    def pressed(self, x, y):
        if self.tab:
            self.set_rolled(False)
            return
        c = self.at(x, y)
        if c:
            self.press = dict(c=c, x=x, y=y, ox=(c.ax if self.cfg["through"] else c.x) - x, oy=c.y - y,
                              moved=False, double=False)

    def moved(self, x, y):
        self.pointer = (x, y)
        p = self.press
        if p:
            if not p["moved"] and math.hypot(x - p["x"], y - p["y"]) > 6:
                p["moved"] = True
                self.cursor("grabbing")
            if p["moved"]:
                edge = p["c"].w * self.cfg["scale"] / 2 + 4
                p["c"].hold = (max(edge, min(self.width - edge, x + p["ox"])), y + p["oy"])
                p["c"].touched = time.time()
        else:
            self.cursor("grab" if self.tab or self.at(x, y) else None)
        if not self.tab and time.monotonic() - self.last > .03:
            self.wake()

    def released(self):
        p, self.press = self.press, None
        if not p:
            return
        p["c"].hold = None
        self.cursor("grab")
        if p["moved"]:
            self.save()
            self.wake()
        elif self.cfg["through"]:
            self.set_through(False, p["c"])
        else:
            self.activate(p["c"], p["double"])

    def scrolled(self, x, y, dy):
        c = not self.tab and self.at(x, y)
        if c:
            c.length = max(25, min(320, c.length + dy * 14))
            self.save()
            self.wake()

    # ---- menu -------------------------------------------------------------
    def own_items(self, c):
        """Menu entries for what the owner of this charm can choose."""
        def pick(options, now, fn):
            return [(("● " if key == now else "    ") + label, lambda key=key: fn(key)) for key, label in options]
        o, items = c.own, []
        if c.kind == "chime":
            items.append(("Design this chime", [
                ("Tubes", pick([(n, str(n)) for n in own.TUBES], o["tubes"], lambda v: self.try_design(c, tubes=v))),
                ("Colour", pick([(k, v[0]) for k, v in own.COLOURS.items()], o["colour"],
                                lambda v: self.redesign(c, colour=v))),
                ("Tune", pick([(k, v[0]) for k, v in own.TUNES.items()], o["tune"], lambda v: self.try_design(c, tune=v))),
                ("Name on the tag…", lambda: self.write_tag(c)),
                ("Surprise me", lambda: self.try_design(c, **own.surprise({})))]))
        elif c.kind == "picture":
            items.append(("What it says…", lambda: self.write_tag(c)))
        if c.kind in ("chime", "picture"):
            items.append(("Choose your own sound…", lambda: self.choose_sound(c)))
            if o.get("sound"):
                items.append(("Use the usual sound", lambda: self.drop_sound(c)))
        return items

    def menu_items(self, c, about=True):
        """None is a separator, (label, function) an entry, (label, bool, function) a tick box and
        (label, list) a submenu. An entry without a function is a heading.
        Without `about`, entries for this one charm are left out."""
        cfg = self.cfg

        def setting(key):
            def apply(v):
                cfg[key] = v
                self.save()
            return apply

        def resize(v):
            cfg["scale"] = v
            self.redraw()
            for q in self.charms:
                q.old = None
            self.save()
            self.wake()

        items = [(c.name, None)] if about else []
        if about and c.kind == "nimbu":
            items.append(("Hang a fresh one", lambda: self.refresh(c)))
        if about:
            items += self.own_items(c)
        if about and len(self.charms) > 1:
            items.append(("Remove this charm", lambda: self.remove_charm(c)))
        items += [
            ("Add a charm", [(info[0], lambda k=kind: self.add_charm(k)) for kind, info in art.KINDS.items() if kind != "picture"]),
            ("Hang your own", [("Wind chime", self.hang_chime), ("Picture…", self.hang_picture)]),
            ("Size", [(("● " if abs(cfg["scale"] - v) < .01 else "    ") + label, lambda v=v: resize(v))
                      for label, v in (("Small", .6), ("Medium", .8), ("Large", 1.05), ("Extra large", 1.35))]),
            None,
            ("Ring me in", [(f"{m} minute{'s' * (m > 1)}", lambda m=m: self.add_timer(c, m))
                            for m in (1, 5, 15, 25, 45, 60)])]
        items += [(f"Cancel {t[1]} timer (rings {time.strftime('%H:%M', time.localtime(t[0]))})",
                   lambda t=t: self.drop_timer(t)) for t in cfg["timers"]]
        items += [
            ("Blow a gust of wind", self.blow),
            None,
            ("Click-through", cfg["through"], lambda v: self.set_through(v, c)),
            ("Sound", cfg["sound"], setting("sound")),
            ("Gentle breeze", cfg["breeze"], setting("breeze")),
            ("Ring the hour", cfg["hourly"], setting("hourly")),
            ("Start at login", places.starts_at_login(), places.start_at_login),
            None,
            ("Roll up", lambda: self.set_rolled(True)),
            ("Quit", self.quit)]
        return items

    def add_charm(self, kind, **data):
        # hang it in the middle of the widest free gap
        xs = sorted([0, self.width] + [c.ax for c in self.charms])
        gap, left = max((b - a, a) for a, b in zip(xs, xs[1:]))
        c = Charm(dict(data, kind=kind, x=(left + gap / 2) / self.width, length=random.randint(70, 130)), self.width)
        self.charms.append(c)
        self.save()
        self.wake()
        return c

    def remove_charm(self, c):
        self.charms.remove(c)
        own.forget(c.own.get("sound"))
        own.forget(c.own.get("picture"))
        self.redraw()
        self.save()
        self.wake()

    def add_timer(self, c, mins):
        self.cfg["timers"].append([time.time() + mins * 60, f"{mins} min"])
        c.say(f"I'll ring at {time.strftime('%H:%M', time.localtime(time.time() + mins * 60))}")
        self.save()
        self.wake()

    def drop_timer(self, t):
        if t in self.cfg["timers"]:            # it may have rung while the menu was open
            self.cfg["timers"].remove(t)
            self.save()
