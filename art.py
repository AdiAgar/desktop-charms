"""Vector artwork. Every charm is drawn hanging down from (0, 0) at scale 1."""
import math

from toolkit import cairo, text

TAU = math.tau
# kind: (menu name, width, height, thread colour)
KINDS = {
    "eye": ("Evil eye", 88, 132, (.10, .20, .55)),
    "nimbu": ("Nimbu mirchi", 104, 150, (.12, .12, .12)),
    "bell": ("Temple bell", 92, 112, (.72, .50, .16)),
    "marigold": ("Marigold garland", 62, 168, (.20, .48, .18)),
    "diya": ("Hanging diya", 104, 126, (.72, .50, .16)),
    "chime": ("Wind chime", 96, 160, (.45, .30, .18)),
    "rakshas": ("Nazar battu", 116, 122, (.10, .10, .10)),
    "dream": ("Dreamcatcher", 96, 176, (.48, .32, .22)),
    "picture": ("Your own picture", 112, 112, (.72, .50, .16)),
}


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def radial(x, y, r, *stops):
    g = cairo.RadialGradient(x - r * .35, y - r * .4, r * .05, x, y, r)
    for o, c in stops:
        g.add_color_stop_rgba(o, *(c if len(c) == 4 else (*c, 1)))
    return g


def linear(x0, x1, *stops):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    for o, c in stops:
        g.add_color_stop_rgb(o, *c)
    return g


def disc(c, x, y, r, src):
    c.arc(x, y, r, 0, TAU)
    c.set_source(src) if isinstance(src, cairo.Pattern) else c.set_source_rgba(*src)
    c.fill()


def line(c, col, w, *pts):
    c.set_source_rgba(*col)
    c.set_line_width(w)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.stroke()


def bead(c, x, y, r, col):
    disc(c, x, y, r, radial(x, y, r, (0, mix(col, (1, 1, 1), .75)), (.45, col), (1, mix(col, (0, 0, 0), .45))))


def brass(x0, x1):
    return linear(x0, x1, (0, (.45, .27, .05)), (.22, (.93, .70, .26)), (.36, (1, .93, .62)),
                  (.55, (.86, .60, .17)), (.85, (.55, .34, .07)), (1, (.36, .21, .04)))


def glow(c, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a)
    g.add_color_stop_rgba(1, *col, 0)
    disc(c, x, y, r, g)


def eye(c, s):
    bead(c, 0, 5, 5, (.93, .75, .3))
    cy, r = 50, 40
    disc(c, 0, cy, r, radial(0, cy, r, (0, (.25, .45, .95)), (.55, (.06, .16, .62)), (1, (.02, .05, .30))))
    c.save()
    c.arc(0, cy, r * .69, 0, TAU)
    c.clip()
    disc(c, 0, cy, r * .69, (.98, .99, 1, 1))
    lx, ly = s["look"][0] * 6, s["look"][1] * 6
    disc(c, lx, cy + ly, r * .45, radial(lx, cy + ly, r * .45, (0, (.60, .88, 1)), (1, (.20, .62, .88))))
    disc(c, lx * 1.35, cy + ly * 1.35, r * .22, (.02, .04, .12, 1))
    disc(c, lx * 1.35 - 4, cy + ly * 1.35 - 4, 2.8, (1, 1, 1, .9))
    b = s["blink"]
    if b > .01:                                  # lids close from both sides
        c.set_source_rgb(.08, .20, .66)
        c.rectangle(-r, cy - r, 2 * r, r * b)
        c.rectangle(-r, cy + r * (1 - b), 2 * r, r * b)
        c.fill()
        line(c, (.02, .05, .3, b), 2, (-r, cy), (r, cy))
    c.restore()
    c.save()                                     # glass highlight
    c.translate(-13, cy - 27)
    c.rotate(-.45)
    c.scale(14, 5)
    disc(c, 0, 0, 1, (1, 1, 1, .5))
    c.restore()
    bead(c, 0, 95, 4.5, (.93, .75, .3))
    for i in range(-3, 4):
        x = i * 2.3 + s["lag"] * 9
        line(c, (.08, .22 + .04 * (i % 2), .68, 1), 1.8, (i * .7, 99), (x * .8, 114), (x, 130))


def lemon(c, f):
    """An Indian kagzi nimbu: small, round, thin smooth skin, yellow with a green tinge."""
    skin = mix((.56, .42, .16), (.98, .82, .13), f)
    dark = mix((.30, .20, .07), (.74, .54, .03), f)
    green = mix((.35, .27, .12), (.45, .66, .14), f)
    c.rotate(-.22)

    def outline():
        c.move_to(-24.5, 0)
        c.curve_to(-24.5, -14, -13, -23, 0, -23)
        c.curve_to(12, -23, 21, -15, 24, -5)
        c.curve_to(24.8, -2.6, 27.5, -2, 27.5, 0)     # just a tiny tip
        c.curve_to(27.5, 2, 24.8, 2.6, 24, 5)
        c.curve_to(21, 15, 12, 23, 0, 23)
        c.curve_to(-13, 23, -24.5, 14, -24.5, 0)
        c.close_path()

    outline()
    g = cairo.RadialGradient(-6, -9, 2, -1, 0, 29)
    for o, col in ((0, mix(skin, (1, 1, .85), .5)), (.42, skin), (.78, mix(skin, dark, .4)), (1, dark)):
        g.add_color_stop_rgb(o, *col)
    c.set_source(g)
    c.fill()
    c.save()
    outline()
    c.clip()
    glow(c, -27, 3, 27, green, .4)                   # greener near the stem and tip
    glow(c, 27, 0, 11, green, .35)
    glow(c, 6, 24, 20, green, .15)
    for i in range(1, 90):                           # very fine pores
        a, r = i * 2.39996, math.sqrt(i / 90)
        disc(c, math.cos(a) * r * 24, math.sin(a) * r * 22, .5, (*dark, .28))
    for i in range(int((1 - f) * 7)):                # wrinkles as it dries
        x = -16 + i * 5.5
        c.move_to(x, -16 + i % 3 * 3)
        c.curve_to(x + 5, -6, x - 4, 5, x + 2, 15 - i % 2 * 4)
        c.set_source_rgba(*dark, .6)
        c.set_line_width(1.1)
        c.stroke()
    c.restore()
    c.save()                                         # shine: thin skin is glossy
    c.translate(-7, -13)
    c.rotate(-.35)
    c.scale(8, 3.6)
    disc(c, 0, 0, 1, (1, 1, .95, .15 + .55 * f))
    c.restore()
    c.save()                                         # small stem button
    c.translate(-24, 1)
    c.scale(.5, 1)
    disc(c, 0, 0, 4, (*mix(green, (.2, .25, .05), .35), 1))
    c.restore()
    disc(c, -25, 1, 1.5, (*mix((.35, .27, .12), (.62, .55, .28), f), 1))


# Seven chillies, no two alike: where the stem ends, then the body's curve from
# cap to tip (four Bezier points), and its half-thickness.
CHILLIES = [
    ((8, 4), (11, 25), (5, 49), (-27, 51), (-24, 21), 4.6),
    ((-44, 47), (-27, 45), (0, 57), (24, 42), (51, 45), 4.3),
    ((-29, 41), (-18, 51), (-5, 62), (12, 60), (27, 52), 4.4),
    ((43, 50), (31, 60), (10, 74), (-18, 68), (-15, 42), 4.7),
    ((-29, 69), (-12, 72), (9, 80), (31, 75), (57, 69), 4.5),
    ((-22, 73), (-9, 83), (10, 91), (26, 78), (41, 95), 4.2),
    ((46, 81), (28, 89), (9, 98), (-10, 84), (-27, 101), 4.6),
]


def chilli(c, spec, f, tint, red=False):
    stem, a, p, q, b, w = spec
    droop = (1 - f) * 6
    b = (b[0], b[1] + droop)
    w *= .62 + .38 * f                               # shrivels as it dries
    n, top, bottom, mid = 26, [], [], []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x, y = (u**3 * a[k] + 3 * u*u * t * p[k] + 3 * u * t*t * q[k] + t**3 * b[k] for k in (0, 1))
        dx, dy = (u*u * (p[k] - a[k]) + 2 * u * t * (q[k] - p[k]) + t*t * (b[k] - q[k]) for k in (0, 1))
        d = math.hypot(dx, dy) or 1
        side = 1 if a[0] > b[0] else -1              # keeps the lit edge on top
        nx, ny = -dy / d * side, dx / d * side
        bumps = 1 + .07 * math.sin(t * 17 + tint * 9) + (1 - f) * .16 * math.sin(t * 41)
        r = w * (.80 + .20 * min(1, t * 6)) * (1 - t**2.6) ** .8 * bumps + .35
        top.append((x + nx * r, y + ny * r))
        bottom.append((x - nx * r, y - ny * r))
        mid.append((x, y, nx, ny, r))
    ripe = (.84, .09, .05) if red else mix((.10, .47, .08), (.25, .62, .13), tint)
    col = mix((.36, .13, .07) if red else (.40, .26, .10), ripe, f)

    def shape(pts, colour):
        c.move_to(*pts[0])
        for pt in pts[1:]:
            c.line_to(*pt)
        c.close_path()
        c.set_source_rgba(*colour)
        c.fill()

    def band(lo, hi):                                # a strip along the body; -1 lower edge, 1 upper
        return ([(x + nx * r * hi, y + ny * r * hi) for x, y, nx, ny, r in mid]
                + [(x + nx * r * lo, y + ny * r * lo) for x, y, nx, ny, r in reversed(mid)])

    c.save()                                         # soft shadow on whatever is behind
    c.translate(.6, 1.8)
    shape(top + bottom[::-1], (0, 0, 0, .20))
    c.restore()
    shape(top + bottom[::-1], (*mix(col, (.15, 0, 0) if red else (0, .10, 0), .45), 1))
    shape(band(-.62, .97), (*col, 1))
    shape(band(-.05, .85), (*mix(col, (1, .55, .35) if red else (.65, .95, .35), .22 * f), 1))
    c.set_line_width(.9)
    for lo, hi in ((3, 10), (12, 17)):               # broken, glossy highlight
        for x, y, nx, ny, r in mid[lo:hi]:
            c.line_to(x + nx * r * .5, y + ny * r * .5)
        c.set_source_rgba(1, 1, .92, .1 + .5 * f)
        c.stroke()
    # stem: thin, bent, a little thicker where it was picked
    stalk = mix((.36, .28, .12), (.38, .60, .17), f)
    x0, y0, x1, y1 = *a, *stem
    bx, by = (x0 + x1) / 2 + (y1 - y0) * .22, (y0 + y1) / 2 - (x1 - x0) * .22
    for colour, width in ((mix(stalk, (0, .1, 0), .5), 2.6), (stalk, 1.7)):
        c.move_to(x0, y0)
        c.curve_to(bx, by, bx, by, x1, y1)
        c.set_source_rgb(*colour)
        c.set_line_width(width)
        c.stroke()
    disc(c, x1, y1, 1.6, (*mix(stalk, (.2, .2, .05), .3), 1))
    ang = math.atan2(p[1] - a[1], p[0] - a[0])       # cap where the stem meets the body
    c.save()
    c.translate(*a)
    c.rotate(ang)
    c.move_to(-3.4, -1)
    c.curve_to(-1.5, -w * .9, 1, -w, 3.4, -w * .9)
    c.curve_to(2.2, -w * .3, 3.8, 0, 2.4, w * .3)
    c.line_to(3.4, w * .9)
    c.curve_to(1, w, -1.5, w * .9, -3.4, 1)
    c.close_path()
    c.set_source_rgb(*mix(stalk, (.6, .75, .3), .12 * f))
    c.fill()
    c.restore()


def nimbu(c, s):
    f = s["fresh"]
    c.save()                                         # charcoal tied under the lemon
    c.translate(5, 142)
    c.rotate(.2)
    for pts, col in ((((-8, -4), (-3, -7), (6, -6), (9, 0), (5, 6), (-5, 6), (-9, 2)), (.09, .09, .10)),
                     (((-8, -4), (-3, -7), (6, -6), (1, -1), (-5, 0)), (.24, .24, .26))):
        for p in pts:
            c.line_to(*p)
        c.close_path()
        c.set_source_rgb(*col)
        c.fill()
    c.restore()
    c.save()
    c.translate(0, 118)
    c.scale(1 + s["squash"] * .22, 1 - s["squash"] * .25)
    lemon(c, f)
    c.restore()
    line(c, (.08, .08, .08, 1), 1.6, (0, 0), (-1.5, 30), (1, 60), (0, 94))
    for i in (1, 0, 2, 4, 3, 5, 6):
        y = 45 + i * 8                               # each one turns on the thread
        c.save()
        c.translate(0, y)
        c.rotate(s["shake"] * .35 * math.sin(s["t"] * 26 + i * 2) + s["lag"] * (.10 + .05 * (i % 3)))
        c.translate(0, -y)
        chilli(c, CHILLIES[i], f, (.35, .7, .15, .5, .85, .3, .6)[i], red=i == 1)   # second from the top is red
        c.restore()


def bell(c, s):
    c.set_source(brass(-9, 9))
    c.set_line_width(5)
    c.arc(0, 9, 7, 0, TAU)
    c.stroke()
    c.save()                                     # clapper sits behind the rim
    c.translate(0, 30)
    c.rotate(s["clap"])
    line(c, (.35, .21, .05, 1), 3, (0, 0), (0, 62))
    bead(c, 0, 67, 8, (.72, .47, .13))
    c.restore()
    c.move_to(-9, 17)
    c.curve_to(-32, 20, -27, 50, -31, 66)
    c.curve_to(-33, 78, -40, 82, -44, 88)
    c.line_to(44, 88)
    c.curve_to(40, 82, 33, 78, 31, 66)
    c.curve_to(27, 50, 32, 20, 9, 17)
    c.close_path()
    c.set_source(brass(-42, 42))
    c.fill()
    c.save()
    c.translate(0, 88)
    c.scale(1, .13)
    disc(c, 0, 0, 44, (.55, .34, .07, 1))
    disc(c, 0, -4, 38, (.20, .11, .02, 1))
    c.restore()
    for y, w in ((33, 26), (37, 26.5), (68, 32), (73, 34)):
        line(c, (.36, .20, .03, .65), 1.4, (-w, y), (w, y))
    for i in range(-2, 3):
        disc(c, i * 9.5, 53, 2.6, (.45, .26, .04, .75))
        disc(c, i * 9.5 - .6, 52.4, 1.1, (1, .92, .6, .9))


def flower(c, x, y, r, col, rot=0):
    for ring, n, shade in ((1, 13, -.28), (.76, 11, 0), (.5, 8, .18), (.25, 5, .32)):
        cc = mix(col, (.55, .12, 0), -shade) if shade < 0 else mix(col, (1, .95, .4), shade)
        c.set_source_rgb(*cc)
        for i in range(n):
            a = rot + i / n * TAU + ring
            c.arc(x + math.cos(a) * r * ring * .74, y + math.sin(a) * r * ring * .74, r * .28, 0, TAU)
            c.close_path()
        c.fill()


def marigold(c, s):
    line(c, (.2, .45, .15, 1), 2, (0, 0), (0, 165))
    y = 0
    for i, r in enumerate((17, 19, 21, 19, 16)):
        y += r + (2 if i else 0)
        for side in (-1, 1):
            c.save()
            c.translate(0, y + r * .7)
            c.rotate(side * .35)
            c.scale(side, 1)
            c.move_to(0, 0)
            c.curve_to(10, -9, 22, -7, 30, 0)
            c.curve_to(20, 7, 10, 6, 0, 0)
            c.set_source_rgb(.16, .48, .16)
            c.fill()
            c.restore()
        full = 1 if i != s["bare"] else 1 - .4 * s["shed"]
        flower(c, 0, y, r * full, (1, .52, .03) if i % 2 == 0 else (1, .78, .08), i * .7 + s["shed"])
        y += r * .72


def diya(c, s):
    for x in (-40, 0, 40):
        line(c, (.78, .56, .20, 1), 1.6, (0, 3), (x, 88))
    bead(c, 0, 5, 5, (.90, .66, .22))
    if s["lit"] > .02:
        a, fl = s["lit"], math.sin(s["t"] * 11) * .5 + math.sin(s["t"] * 17.3) * .5
        glow(c, 0, 74, 48 + fl * 3, (1, .62, .15), .5 * a)
        c.save()
        c.translate(0, 90)
        c.rotate(-s["lag"] * .5 + fl * .05)
        c.scale(a, a * (1 + fl * .07))
        for w, h, col in ((9.5, 40, (1, .45, .05, .92)), (6.5, 29, (1, .78, .15, 1)), (3.5, 17, (1, .98, .8, 1))):
            c.move_to(0, -h)
            c.curve_to(w * .5, -h * .6, w * 1.4, -h * .25, 0, 0)
            c.curve_to(-w * 1.4, -h * .25, -w * .5, -h * .6, 0, -h)
            c.set_source_rgba(*col)
            c.fill()
        c.restore()
    line(c, (.95, .9, .8, 1), 3, (0, 86), (0, 95))
    c.move_to(-46, 88)
    c.curve_to(-38, 122, 38, 122, 46, 88)
    c.close_path()
    c.set_source(linear(-46, 46, (0, (.42, .15, .06)), (.3, (.90, .44, .20)), (.6, (.74, .29, .12)), (1, (.36, .11, .04))))
    c.fill()
    c.save()
    c.translate(0, 88)
    c.scale(1, .16)
    disc(c, 0, 0, 46, (.93, .50, .24, 1))
    disc(c, 0, 0, 38, (.40, .20, .05, 1))
    c.restore()
    line(c, (.95, .9, .8, 1), 3, (0, 82), (0, 88))
    for i in range(-3, 4):
        disc(c, i * 9, 103 - abs(i) * 1.7, 2.3, (1, .85, .35, 1))
    c.set_source(brass(-10, 10))
    c.rectangle(-10, 113, 20, 5)
    c.fill()


def plate(c, x, y, w, h, r):
    """The outline of a box with round corners."""
    c.new_path()
    for px, py, a in ((x + w - r, y + r, -TAU / 4), (x + w - r, y + h - r, 0), (x + r, y + h - r, TAU / 4), (x + r, y + r, TAU / 2)):
        c.arc(px, py, r, a, a + TAU / 4)
    c.close_path()


def picture(c, s):
    """Your own picture. One without clear parts gets round corners and a brass frame."""
    w, h, top = s["w"], s["h"], 10
    c.save()
    k = 1 + .08 * math.sin(s["squash"] * 9) * s["squash"]
    c.translate(0, top)
    c.scale(k, 2 - k)
    if s["frame"] or not s["image"]:
        c.save()
        plate(c, -w / 2, 0, w, h, 9)
        c.clip_preserve()
        c.set_source_rgba(.16, .13, .20, 1)
        c.fill()
        if s["image"]:
            text.draw_picture(c, s["image"], -w / 2, 0, w, h)
        c.restore()
        plate(c, -w / 2, 0, w, h, 9)
        c.set_source(brass(-w / 2, w / 2))
        c.set_line_width(4)
        c.stroke()
    else:
        text.draw_picture(c, s["image"], -w / 2, 0, w, h)
    c.restore()
    c.set_source_rgba(.72, .50, .16, 1)
    c.set_line_width(2)
    c.arc(0, 5, 4, 0, TAU)
    c.stroke()


def chime(c, s):
    for x in (-34, 34):
        line(c, (.4, .28, .18, 1), 1.5, (0, 2), (x, 28))
    line(c, (.4, .28, .18, 1), 1.3, (0, 0), (0, 142))
    n, col, tag = len(s["tubes"]), s["colour"], s["tag"]
    half = min(4.2, 64 / (n - 1) * .36)
    for i in range(n):
        along = i / (n - 1)
        x, h = -32 + along * 64, 66 + 14 * (1 - abs(2 * along - 1)) + (5 if along > .5 else 0)
        metal = col[i % len(col)] if isinstance(col[0], tuple) else col
        c.save()
        c.translate(x, 33)
        c.rotate(s["tubes"][i] + s["lag"] * .3)
        line(c, (.35, .25, .15, 1), 1, (0, 0), (0, 10))
        c.rectangle(-half, 9, 2 * half, h)
        c.set_source(linear(-half, half, (0, mix(metal, (0, 0, 0), .42)), (.35, mix(metal, (1, 1, 1), .88)),
                            (.6, metal), (1, mix(metal, (0, 0, 0), .55))))
        c.fill()
        c.restore()
    c.save()
    c.translate(0, 30)
    c.scale(1, .2)
    disc(c, 0, 14, 44, (.30, .17, .08, 1))
    disc(c, 0, 0, 44, (.62, .38, .19, 1))
    c.restore()
    c.save()
    c.translate(s["lag"] * 14, 118)
    bead(c, 0, 0, 7, (.60, .36, .18))
    if tag:                                    # a wooden tag with your words, in place of the small sail
        plate(c, -36, 13, 72, 25, 6)
        c.set_source(linear(-36, 36, (0, (.80, .55, .30)), (.4, (.93, .72, .45)), (1, (.70, .45, .23))))
        c.fill_preserve()
        c.set_source_rgba(.38, .22, .10, 1)
        c.set_line_width(1.4)
        c.stroke()
        c.translate(0, 25.5)
        text.fit(c, tag, 62, 15, (.26, .13, .05))
        c.new_path()
        c.restore()
        return
    c.move_to(0, 12)
    c.line_to(9, 26)
    c.line_to(0, 41)
    c.line_to(-9, 26)
    c.close_path()
    c.set_source_rgb(.18, .62, .62)
    c.fill()
    c.restore()


def feather(c, x, y, h, rot, col):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    line(c, (.5, .34, .22, 1), 1.2, (0, 0), (0, 14))
    bead(c, 0, 9, 3.6, (.16, .66, .66))
    c.move_to(0, 12)
    c.curve_to(11, 20, 9, h * .8, 0, h)
    c.curve_to(-9, h * .8, -11, 20, 0, 12)
    c.set_source(linear(-9, 9, (0, mix(col, (1, 1, 1), .5)), (1, col)))
    c.fill()
    line(c, (.3, .22, .18, .7), 1, (0, 12), (0, h))
    for i in range(4):
        line(c, (.3, .22, .18, .3), .8, (-6, 24 + i * 7), (0, 29 + i * 7), (6, 24 + i * 7))
    c.restore()


def dream(c, s):
    cy, r = 47, 40
    g = s["glow"]
    if g > .01:
        glow(c, 0, cy, 47, (.65, .75, 1), .75 * g)
    for x, y, h, k in ((-27, 76, 58, 1.2), (27, 76, 58, .8), (0, 86, 80, 1)):
        feather(c, x, y, h, s["lag"] * k * .6, (.24, .50, .58) if x else (.80, .43, .32))
    pts = [(math.cos(i / 10 * TAU) * r, cy + math.sin(i / 10 * TAU) * r) for i in range(10)]
    c.set_line_width(1.1)
    c.set_source_rgba(*mix((.93, .90, .84), (.75, .88, 1), g), .95)
    for _ in range(4):
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.close_path()
        c.stroke()
        # next ring: midpoints pulled inwards and twisted, like a real web
        pts = [((a[0] + b[0]) * .39, cy + (a[1] + b[1] - 2 * cy) * .39) for a, b in zip(pts, pts[1:] + pts[:1])]
    c.set_line_width(6)
    c.set_source(linear(-r, r, (0, (.50, .30, .17)), (.4, (.78, .53, .33)), (1, (.38, .22, .12))))
    c.arc(0, cy, r, 0, TAU)
    c.stroke()
    for i in range(24):
        a = i / 24 * TAU
        x, y = math.cos(a), math.sin(a)
        line(c, (.28, .15, .08, .55), 1, (x * (r - 3), cy + y * (r - 3)), (x * (r + 3), cy + y * (r + 3)))
    bead(c, 0, cy, 5, (.16, .66, .66))
    bead(c, 14, cy - 13, 3, (.85, .32, .25))


INK, ORANGE, RED, WHITE = (.05, .04, .04), (.88, .34, .06), (.80, .08, .06), (.98, .97, .93)


def shape(c, start, *curves, fill=None, stroke=INK, width=5):
    c.move_to(*start)
    for p in curves:
        c.curve_to(*p) if len(p) == 6 else c.line_to(*p)
    c.close_path()
    if fill:
        c.set_source_rgb(*fill)
        c.fill_preserve()
    if stroke:
        c.set_source_rgb(*stroke)
        c.set_line_width(width)
        c.stroke()
    c.new_path()


def rakshas(c, s):
    """The demon mask hung on homes and trucks. Drawn around x = 0 in the poster's own pixels."""
    roar = s["roar"]
    wag = math.sin(s["t"] * 22) * roar
    bead(c, 0, 4, 4.5, (.93, .75, .3))
    c.translate(0, 4)
    c.scale(.34, .34)
    c.set_line_join(cairo.LINE_JOIN_ROUND)

    def both(draw):
        for side in (-1, 1):
            c.save()
            c.scale(side, 1)
            draw(side)
            c.restore()

    def hair(side):
        c.move_to(0, 12)
        n = 34
        for i in range(n + 1):                       # shaggy outer edge
            t = i / n
            u = 1 - t
            x = 3 * u*u*t * 105 + 3 * u*t*t * 168 + t**3 * 150
            y = u**3 * 12 + 3 * u*u*t * 8 + 3 * u*t*t * 120 + t**3 * 290
            c.line_to(x, y)
            c.line_to(x + 9 + 7 * t + (i % 3) * 2, y + 6 + 9 * t)
        for i in range(9):                           # ragged ends
            c.line_to(150 - i * 9, 322 - (i % 3) * 7)
            c.line_to(146 - i * 9, 286)
        c.line_to(60, 200)
        c.line_to(0, 200)
        c.close_path()
        c.set_source_rgb(*INK)
        c.fill()
    both(hair)

    def ear(side):
        shape(c, (98, 150), (112, 126, 140, 130, 136, 165), (134, 195, 126, 215, 116, 236), (104, 236), fill=ORANGE)
        shape(c, (108, 160), (116, 144, 129, 150, 125, 170), (122, 190, 118, 200, 112, 212), fill=RED, width=3)
        shape(c, (103, 236), (124, 234), (134, 262), (104, 266), fill=WHITE, width=4)
        shape(c, (107, 240), (121, 239), (124, 250), (107, 252), fill=RED, stroke=None)
    both(ear)

    shape(c, (0, 72), (72, 72, 108, 108, 108, 165), (108, 235, 78, 322, 0, 326),
          (-78, 322, -108, 235, -108, 165), (-108, 108, -72, 72, 0, 72), fill=ORANGE)

    def fringe(side):
        c.move_to(0, 66)
        c.line_to(0, 84)
        for i in range(12):
            x = i * 9.2
            y = 84 + (x / 100) ** 2.4 * 48
            c.line_to(x + 2, y + 9 + i % 2 * 5)
            c.line_to(x + 8, y - 5)
        c.line_to(112, 118)
        c.line_to(90, 60)
        c.close_path()
        c.set_source_rgb(*INK)
        c.fill()
    both(fringe)

    def horn(side):
        c.move_to(56, 66)
        c.curve_to(78, 52, 88, 30, 90, 2)
        c.curve_to(118, 26, 122, 58, 102, 84)
        c.curve_to(88, 72, 72, 66, 56, 66)
        c.close_path()
        c.set_source_rgb(.93, .42, .10)
        c.fill_preserve()
        c.save()
        c.clip_preserve()
        for y in (24, 50):
            c.set_line_width(11)
            path = c.copy_path()
            c.new_path()
            c.move_to(66, y)
            c.line_to(126, y + 14)
            c.set_source_rgb(*RED)
            c.stroke()
            c.append_path(path)
        c.restore()
        c.set_source_rgb(*INK)
        c.set_line_width(5)
        c.stroke()
    both(horn)

    # tilak
    c.set_line_width(9)
    c.set_source_rgb(*WHITE)
    c.move_to(-15, 78)
    c.curve_to(-15, 122, 15, 122, 15, 78)
    c.stroke()
    shape(c, (0, 74), (9, 84, 7, 96, 0, 100), (-7, 96, -9, 84, 0, 74), fill=RED, width=2.5)

    def eye_part(side):
        lift = roar * 7
        shape(c, (14, 136 - lift), (32, 104 - lift, 68, 98 - lift, 100, 130 - lift),
              (72, 116 - lift, 40, 118 - lift, 14, 136 - lift), fill=INK, width=4)
        shape(c, (40, 166), (62, 160, 82, 162, 92, 174), (76, 182, 54, 180, 40, 166), fill=RED, stroke=None)
        c.save()
        c.translate(50, 146)
        c.scale(1, 1 + roar * .35)
        lid = 13 * (1 - s["blink"])
        shape(c, (-29, 3), (-12, -lid * 1.5, 14, -lid * 1.5, 31, -1), (14, lid * 1.3, -12, lid * 1.3, -29, 3),
              fill=WHITE, stroke=None)
        c.move_to(-29, 3)
        c.curve_to(-12, -lid * 1.5, 14, -lid * 1.5, 31, -1)
        c.curve_to(14, lid * 1.3, -12, lid * 1.3, -29, 3)
        c.save()
        c.clip()
        px, py = s["look"][0] * 9 * side, s["look"][1] * 4
        disc(c, px, py, 11.5, (*INK, 1))
        for i in range(8):                           # the hypnotic dotted pupils
            a = i / 8 * TAU + s["t"] * roar * 6
            disc(c, px + math.cos(a) * 6.8, py + math.sin(a) * 6.8, 1.7, (*WHITE, 1))
        disc(c, px, py, 2, (*WHITE, 1))
        c.restore()
        c.move_to(-29, 3)
        c.curve_to(-12, -lid * 1.5, 14, -lid * 1.5, 31, -1)
        c.curve_to(14, lid * 1.3, -12, lid * 1.3, -29, 3)
        c.set_source_rgb(*INK)
        c.set_line_width(5)
        c.stroke()
        c.restore()
    both(eye_part)

    # tongue, behind the teeth
    c.save()
    c.translate(0, 236)
    c.rotate(wag * .16)
    c.scale(1, 1 + roar * .16)
    shape(c, (-48, 0), (-62, 50, -40, 96, 0, 97), (40, 96, 62, 50, 48, 0), fill=RED, width=6)
    c.translate(0, 54)
    text.fit(c, "हाय", 80, 46, WHITE)
    c.new_path()
    c.restore()

    def mouth(side):
        shape(c, (0, 222), (34, 222, 60, 226, 84, 238), (62, 244, 40, 240, 0, 238), fill=RED, width=4)
        shape(c, (2, 230), (25, 230), (24, 246, 20, 252, 13, 252), (6, 252, 2, 246, 2, 230), fill=WHITE, width=3.5)
        shape(c, (27, 230), (46, 231), (45, 243, 41, 248, 36, 247), (30, 246, 27, 240, 27, 230), fill=WHITE, width=3.5)
        shape(c, (48, 232), (62, 262, 104, 280, 126, 242), (120, 296, 58, 290, 48, 232), fill=WHITE, width=4)
    both(mouth)

    def nose(side):
        shape(c, (13, 194), (16, 184, 28, 184, 31, 193), (26, 197, 18, 198, 13, 194), fill=INK, stroke=None)
        c.move_to(12, 158)
        c.curve_to(14, 172, 40, 168, 41, 188)
        c.curve_to(40, 200, 30, 202, 22, 201)
        c.set_source_rgb(*INK)
        c.set_line_width(4)
        c.stroke()
        c.save()                                     # moustache, twitching on a roar
        c.translate(0, 206)
        c.rotate(-roar * .10 + wag * .05 * side)
        shape(c, (0, 0), (22, -10, 40, 2, 62, -6), (80, -12, 88, -22, 104, -30),
              (108, -2, 88, 18, 58, 19), (34, 21, 16, 20, 0, 12), fill=INK, width=3)
        for i in range(6):
            line(c, (.45, .20, .08, .8), 1.6, (14 + i * 13, 8 - i), (24 + i * 13, 5 - i * 2.4))
        c.restore()
    both(nose)


DRAW = dict(rakshas=rakshas, eye=eye, nimbu=nimbu, bell=bell, marigold=marigold, diya=diya, chime=chime, dream=dream,
            picture=picture)


def particle(c, p):
    a = min(1, p["life"] * 2)
    c.save()
    c.translate(p["x"], p["y"])
    c.rotate(p["rot"])
    c.set_source_rgba(*p["col"], a)
    if p["kind"] == "petal":
        c.scale(1, .55)
        c.arc(0, 0, p["r"], 0, TAU)
    elif p["kind"] == "star":
        for i in range(8):
            r = p["r"] if i % 2 == 0 else p["r"] * .32
            c.line_to(math.cos(i * TAU / 8) * r, math.sin(i * TAU / 8) * r)
        c.close_path()
    else:
        c.arc(0, 0, p["r"], 0, TAU)
    c.fill()
    c.restore()
