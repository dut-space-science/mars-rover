"""Rebuild symposium.pptx from symposium_original.pptx following symposium_slide_plan.md.

Run:  uv run --with python-pptx --with pillow --with lxml python symposium/build_deck.py

The title slide keeps its DUT building photo (only its text layout is fixed) and the
Thank You slide is untouched. Original slides 2-9 are replaced by slides 2-17.

Colours are all derived from the DUT theme (no red): DUT green with a dark shade and a
light tint, gold with a cream tint, black and white. Gold highlight (or gold text on
dark slides) marks anything the team still has to supply.
"""
from pathlib import Path

from lxml import etree
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.enum.dml import MSO_THEME_COLOR as TC
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.opc.packuri import PackURI
from pptx.util import Emu, Pt

HERE = Path(__file__).parent
SRC = HERE / "symposium_original.pptx"
OUT = HERE / "symposium.pptx"
OWN = HERE / "images" / "own"
STOCK = HERE / "images" / "stock"

# colour = (theme colour, brightness)  -> shades/tints stay tied to the theme
GREEN = (TC.ACCENT_4, 0)
DKGREEN = (TC.ACCENT_4, -0.5)
LTGREEN = (TC.ACCENT_4, 0.75)
GOLD = (TC.ACCENT_2, 0)
CREAM = (TC.ACCENT_2, 0.8)
BLACK = (TC.TEXT_1, 0)
WHITE = (TC.BACKGROUND_1, 0)
SCHEME = {TC.ACCENT_4: "accent4", TC.ACCENT_2: "accent2", TC.TEXT_1: "tx1", TC.BACKGROUND_1: "bg1"}

SW = 12192000
FOOT = 5898845                   # footer band (part of the master) starts here
L, R = 600000, 11592000          # content left / right edge (>= 0.5 in margins)
W = R - L
TOP = 1500000                    # content band starts here on white slides
A = "http://schemas.openxmlformats.org/drawingml/2006/main"

FONT = "Arial"
_f = {}


def paint(cf, c):
    cf.theme_color = c[0]
    if c[1]:
        cf.brightness = c[1]


def clr_xml(c, alpha=None):
    inner = ""
    b = c[1]
    if b < 0:
        inner += f'<a:lumMod val="{int((1 + b) * 100000)}"/>'
    elif b > 0:
        inner += f'<a:lumMod val="{int((1 - b) * 100000)}"/><a:lumOff val="{int(b * 100000)}"/>'
    if alpha is not None:
        inner += f'<a:alpha val="{alpha * 1000}"/>'
    return f'<a:schemeClr val="{SCHEME[c[0]]}">{inner}</a:schemeClr>'


def _font(size, bold):
    key = (size, bold)
    if key not in _f:
        p = "/usr/share/fonts/truetype/msttcorefonts/Arial%s.ttf" % ("_Bold" if bold else "")
        _f[key] = ImageFont.truetype(p, int(size * 10))
    return _f[key]


def _lines(text, size, bold, width_emu):
    avail = width_emu / 12700 * 10
    n = 0
    for para in text.split("\n"):
        cur = ""
        n += 1
        for word in para.split(" "):
            t = (cur + " " + word).strip()
            if _font(size, bold).getlength(t) > avail and cur:
                n += 1
                cur = word
            else:
                cur = t
    return n


def tb(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, shape=None, inset=91440):
    """Text box (or text inside `shape`). paras: dicts with text,size,bold,italic,color,space,align,hl,runs."""
    s = shape or slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Emu(inset)
    tf.margin_top = tf.margin_bottom = Emu(45720)
    need = 0
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = p.get("align", align)
        for text, color in p.get("runs") or [(p["text"], p.get("color", BLACK))]:
            r = para.add_run()
            r.text = text
            f = r.font
            f.name, f.size, f.bold = FONT, Pt(p["size"]), p.get("bold", False)
            f.italic = p.get("italic", False)
            paint(f.color, color)
            if p.get("hl"):   # gold highlight marks text the team still has to supply
                hl = etree.fromstring(f'<a:highlight xmlns:a="{A}"><a:schemeClr val="accent2"/></a:highlight>')
                r._r.rPr.find(f"{{{A}}}latin").addprevious(hl)
        txt = "".join(t for t, _ in p["runs"]) if p.get("runs") else p["text"]
        need += _lines(txt, p["size"], p.get("bold", False), w - 2 * inset) * p["size"] * 12700 * 1.2
        need += p.get("space", 0) * 12700
    if need + 91440 > h * 1.04:
        print(f"  ! overflow ({need/914400:.2f} in needed, {h/914400:.2f} in box): {paras[0].get('text', '')[:40]!r}")
    return s


def P(text="", size=20, **kw):
    return dict(text=text, size=size, **kw)


def todo(text, size=18, dark=False, **kw):
    return dict(text=text, size=size, color=GOLD if dark else BLACK, italic=True, hl=not dark, **kw)


def rect(slide, x, y, w, h, fill=None, shape=MSO_SHAPE.RECTANGLE, line=None, line_w=19050):
    s = slide.shapes.add_shape(shape, Emu(x), Emu(y), Emu(w), Emu(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        paint(s.fill.fore_color, fill)
    if line is None:
        s.line.fill.background()
    else:
        paint(s.line.color, line)
        s.line.width = Emu(line_w)
    s.shadow.inherit = False
    return s


def shade(slide, x, y, w, h, stops, vertical=False, theme=BLACK):
    """Gradient/alpha overlay. stops: [(pos 0-100, alpha 0-100), ...] of a theme colour."""
    s = rect(slide, x, y, w, h, theme)
    spPr = s._element.spPr
    for tag in ("solidFill", "noFill"):
        for el in spPr.findall(f"{{{A}}}{tag}"):
            spPr.remove(el)
    gs = "".join(f'<a:gs pos="{p * 1000}">{clr_xml(theme, a)}</a:gs>' for p, a in stops)
    xml = (f'<a:gradFill xmlns:a="{A}" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
           f'<a:lin ang="{5400000 if vertical else 0}" scaled="0"/></a:gradFill>')
    spPr.insert(1, etree.fromstring(xml))   # right after prstGeom
    return s


def set_alpha(shape, pct):
    sc = shape._element.spPr.find(f"{{{A}}}solidFill")[0]
    sc.append(etree.fromstring(f'<a:alpha xmlns:a="{A}" val="{pct * 1000}"/>'))
    return shape


def motif(slide, x, y, u, colors):
    """2x2 cluster of right triangles, echoing the pattern in the DUT footer band."""
    for k, (rot, col) in enumerate(zip((0, 90, 270, 180), colors)):
        t = rect(slide, x + (k % 2) * u, y + (k // 2) * u, u, u, col, MSO_SHAPE.RIGHT_TRIANGLE)
        t.rotation = rot


SECTIONS = ["THE DREAM", "WHY CARS4MARS", "WHAT WE BUILT", "HOW WE DID", "WHAT WE LEARNT", "NEXT PHASE AND THE ASK"]


def tracker(slide, sec, dark, x0=L):
    """Six-segment progress strip + section name, top-left. Drawn last so it sits above photos."""
    on, off, ink = (GOLD, WHITE, WHITE) if dark else (GREEN, BLACK, BLACK)
    for i in range(6):
        b = rect(slide, x0 + i * 340000, 120000, 290000, 55000, on if i + 1 == sec else off)
        if i + 1 != sec:
            set_alpha(b, 35)
    tb(slide, x0 + 6 * 340000 + 40000, 50000, 4500000, 200000,
       [P(SECTIONS[sec - 1], 12, bold=True, color=ink)], anchor=MSO_ANCHOR.MIDDLE, inset=45720)


def num_circle(slide, x, y, d, n, fill=GREEN, color=WHITE, size=20, line=None):
    c = rect(slide, x, y, d, d, fill, MSO_SHAPE.OVAL, line=line, line_w=28575)
    tb(slide, 0, 0, d, d, [P(str(n), size, bold=True, color=color, align=PP_ALIGN.CENTER)],
       anchor=MSO_ANCHOR.MIDDLE, shape=c, inset=0)
    return c


def picture(slide, path, x, y, w, h, focus=(0.5, 0.5)):
    """Place picture covering the box, cropping the overflow around `focus`."""
    iw, ih = Image.open(path).size
    pic = slide.shapes.add_picture(str(path), Emu(x), Emu(y), Emu(w), Emu(h))
    box, img = w / h, iw / ih
    if img > box:
        keep = box / img
        left = min(max(focus[0] - keep / 2, 0), 1 - keep)
        pic.crop_left, pic.crop_right = left, 1 - keep - left
    else:
        keep = img / box
        top = min(max(focus[1] - keep / 2, 0), 1 - keep)
        pic.crop_top, pic.crop_bottom = top, 1 - keep - top
    return pic


TRACK = []


def new_slide(prs, layout, title, notes, size=36, box=None, align=PP_ALIGN.CENTER, color=BLACK,
              rule=True, bg=None, sec=None, dark=False, trk_x=L):
    s = prs.slides.add_slide(layout)
    if sec:
        TRACK.append((s, sec, dark, trk_x))
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx == 1 or (title is None and ph.placeholder_format.idx == 0):
            ph._element.getparent().remove(ph._element)
    if bg is not None:
        s.background.fill.solid()
        paint(s.background.fill.fore_color, bg)
    if title is not None:
        t = s.shapes.title
        x, y, w, h = box or (L, 230000, W, 1000000)
        t.left, t.top, t.width, t.height = Emu(x), Emu(y), Emu(w), Emu(h)
        t.text_frame.text = ""
        t.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        para = t.text_frame.paragraphs[0]
        para.alignment = align
        r = para.add_run()
        r.text = title
        r.font.name, r.font.size, r.font.bold = FONT, Pt(size), True
        paint(r.font.color, color)
        if _lines(title, size, True, w - 182880) * size * 12700 * 0.95 > h:
            print(f"  ! title too tall: {title!r}")
        if rule and box is None:
            rect(s, SW // 2 - 600000, 1250000, 1200000, 45720, GOLD)
    s.notes_slide.notes_text_frame.text = notes
    return s


def title_to_front(slide):
    t = slide.shapes.title
    if t is not None:
        tree = slide.shapes._spTree
        tree.remove(t._element)
        tree.append(t._element)


def fix_title_slide(prs):
    """Slide 1: keep the logos and the building photo, give the three text blocks their own space."""
    s1 = prs.slides[0]
    blocks = sorted((sh for sh in s1.shapes if sh.has_text_frame and sh.name == "Subtitle 2"), key=lambda s: s.top)
    ev, team, date = blocks
    x, w = 325627, 5300000
    for sh, y, h in ((ev, 2350000, 1750000), (team, 4250000, 1000000), (date, 5330000, 460000)):
        sh.left, sh.top, sh.width, sh.height = Emu(x), Emu(y), Emu(w), Emu(h)
        sh.text_frame.auto_size = MSO_AUTO_SIZE.NONE
        sh.text_frame.clear()
    tb(s1, 0, 0, w, 1750000,
       [P(size=26, bold=True, runs=[("5", GREEN), ("TH", GREEN),
                                    (" ANNUAL DUT-DSTI SPACE SCIENCE & CNS SYMPOSIUM PRESENTATIONS", GREEN)])],
       shape=ev, anchor=MSO_ANCHOR.BOTTOM)
    for r in ev.text_frame.paragraphs[0].runs:
        if r.text == "TH":
            r._r.rPr.set("baseline", "30000")
    tb(s1, 0, 0, w, 1000000, [P("EXPLORATORY ROVER TEAM", 30, bold=True)], shape=team)
    tb(s1, 0, 0, w, 460000, [P("Date 29 October 2026", 20, bold=True)], shape=date, anchor=MSO_ANCHOR.MIDDLE)
    rect(s1, x + 91440, 4150000, 1200000, 45720, GOLD)


def build():
    prs = Presentation(SRC)
    ids = prs.slides._sldIdLst
    all_ids = list(ids)
    layout = prs.slides[1].slide_layout
    thank_you = all_ids[-1]
    fix_title_slide(prs)
    # new slides are numbered slide3..; move Thank You out of the way (was slide10.xml)
    prs.part.related_part(thank_you.rId).partname = PackURI("/ppt/slides/slide100.xml")
    for sid in all_ids[1:-1]:          # drop old slides 2-9, keep 1 and Thank You
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    first_new = len(ids)

    # ---- 2 The dream: full-bleed Mars under a dark overlay ------------------
    s = new_slide(prs, layout, "We want to explore where humans can't yet.",
                  "State the dream in one or two sentences.\n"
                  "Joke: Curiosity killed the cat, satisfaction brought it back, and it came back with nine lives.\n"
                  "Optional: every rebuild and every failed test cost us one of those lives.\n"
                  "Close: We have started this journey. This is where we are.\n"
                  "OPEN ITEM: the NASA 'hitch a ride' line was left out until the team clarifies what it meant.\n"
                  "Image credit: NASA/JPL-Caltech/MSSS, Curiosity Rocknest panorama (public domain).",
                  size=34, color=WHITE, rule=False, box=(L, 520000, W, 1100000), sec=1, dark=True)
    picture(s, STOCK / "mars-rocknest-crop.jpg", 0, 0, SW, FOOT, focus=(0.5, 0.5))
    shade(s, 0, 0, SW, FOOT, [(0, 80), (50, 68), (100, 85)], vertical=True)
    motif(s, SW - L - 760000, 330000, 380000, (GREEN, GOLD, WHITE, GREEN))
    tb(s, L, 2150000, W, 1300000,
       [P(size=50, bold=True, align=PP_ALIGN.CENTER,
          runs=[("Moon", WHITE), (" · ", GOLD), ("Mars", WHITE), (" · ", GOLD), ("The Unknown", WHITE)])],
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, 4350000, W, 700000,
       [P("Curiosity killed the cat. Satisfaction brought it back, with nine lives.", 24, italic=True,
          color=WHITE, align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 3 We know ourselves: split screen ----------------------------------
    s = new_slide(prs, layout, "We know ourselves.",
                  "Be honest: students can drift into perfecting things.\n"
                  "Do not say 'lazy' to sponsors. Say: we know our weaknesses, so we built structure around them.\n"
                  "Land it: so we borrowed a deadline from someone else.",
                  color=WHITE, sec=2, dark=True, rule=False, box=(L, 230000, 5000000, 1000000), align=PP_ALIGN.LEFT)
    rect(s, 0, 0, SW // 2, FOOT, BLACK)
    rect(s, SW // 2, 0, SW - SW // 2, FOOT, GREEN)
    motif(s, SW - L - 760000, 330000, 380000, (DKGREEN, GOLD, WHITE, DKGREEN))
    colw = 4900000
    tb(s, L, 1550000, colw, 450000, [P("OUR WEAKNESSES", 20, bold=True, color=GOLD)], anchor=MSO_ANCHOR.MIDDLE)
    for i, t in enumerate(("Perfectionism", "Scope creep", "Slipping deadlines")):
        yy = 2150000 + i * 900000
        rect(s, L + 90000, yy + 240000, 170000, 170000, GOLD)
        tb(s, L + 420000, yy, colw - 420000, 650000, [P(t, 28, bold=True, color=WHITE)], anchor=MSO_ANCHOR.MIDDLE)
    x2 = SW // 2 + 550000
    tb(s, x2, 1550000, colw, 450000, [P("WHAT THE COMPETITION GAVE US", 20, bold=True, color=GOLD)],
       anchor=MSO_ANCHOR.MIDDLE)
    for i, t in enumerate(("Fixed deadlines", "Fixed scope", "Exposure and recognition", "A working MVP")):
        yy = 2150000 + i * 900000
        rect(s, x2 + 90000, yy + 240000, 170000, 170000, GOLD)
        tb(s, x2 + 420000, yy, colw - 420000, 650000, [P(t, 26, bold=True, color=WHITE)], anchor=MSO_ANCHOR.MIDDLE)
    rect(s, SW // 2 - 330000, 3050000, 660000, 660000, GOLD, MSO_SHAPE.OVAL, line=WHITE, line_w=38100)
    rect(s, SW // 2 - 190000, 3250000, 380000, 260000, BLACK, MSO_SHAPE.RIGHT_ARROW)

    # ---- 4 The competition is the checklist ---------------------------------
    s = new_slide(prs, layout, "The criteria are what any exploration rover must do.",
                  "Walk both stages quickly.\n"
                  "Key line: driving remotely, detecting objects and navigating on its own are what an exploration "
                  "platform needs. They are also what a mine needs.\n"
                  "Mention that the Launch Stage reports forced real planning and scope control.", size=32, sec=2)
    pw, ph_ = 4900000, 3950000
    py = TOP + 20000
    rect(s, L, py, pw, ph_, GREEN)
    tb(s, L + 250000, py + 200000, pw - 500000, 400000, [P("STAGE 1 · ONLINE", 18, bold=True, color=CREAM)])
    tb(s, L + 250000, py + 600000, pw - 500000, 800000, [P("Launch", 44, bold=True, color=WHITE)],
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L + 250000, py + 1550000, pw - 500000, 2200000,
       [P(t, 22, color=WHITE, space=10) for t in ("Project Strategy Report", "Final Design Report",
                                                  "Rover Demonstration Video", "Final Online Presentation")])
    x2 = R - pw
    rect(s, x2, py, pw, ph_, BLACK)
    tb(s, x2 + 250000, py + 200000, pw - 500000, 400000, [P("STAGE 2 · IN PERSON", 18, bold=True, color=GOLD)])
    tb(s, x2 + 250000, py + 600000, 2000000, 800000, [P("Mars", 44, bold=True, color=WHITE)],
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x2 + 2150000, py + 600000, pw - 2400000, 800000,
       [P("19 SEPT", 40, bold=True, color=GOLD, align=PP_ALIGN.RIGHT)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x2 + 250000, py + 1400000, pw - 500000, 400000, [P("SANSA, Hartebeesthoek", 20, color=GOLD)])
    tb(s, x2 + 250000, py + 1900000, pw - 500000, 1900000,
       [P("Mission 1: Traversal", 22, bold=True, color=WHITE),
        P("Remote driving over a Mars-like course", 18, color=WHITE, space=16),
        P("Mission 2: AI and Autonomous", 22, bold=True, color=WHITE),
        P("Detect objects, navigate on its own", 18, color=WHITE)])
    rect(s, SW // 2 - 360000, py + ph_ // 2 - 300000, 720000, 600000, GOLD, MSO_SHAPE.RIGHT_ARROW)

    # ---- 5 Team (optional): hub-and-spoke diagram ---------------------------
    s = new_slide(prs, layout, "A mission team in miniature.",
                  "OPTIONAL slide. Say 'multidisciplinary' once and move on.\n"
                  "Four disciplines, one rover: each one owns a part of the machine and of the story.\n"
                  "Only part of the team is presenting today.", sec=3)
    hx, hy, hd = SW // 2, TOP + 2150000, 1900000
    nd = 1250000
    nodes = [("Mechanical", "Chassis and suspension", DKGREEN, WHITE, MSO_SHAPE.GEAR_6, -1, -1),
             ("Power and Electronics", "Motor control and sensors", GOLD, BLACK, MSO_SHAPE.LIGHTNING_BOLT, -1, 1),
             ("Software / AI", "Vision and autonomy", LTGREEN, BLACK, None, 1, -1),
             ("Marketing and Documentation", "Stakeholders and reports", BLACK, WHITE, MSO_SHAPE.FOLDED_CORNER, 1, 1)]
    pos = []
    for name, phrase, col, ink, icon, sx, sy in nodes:
        nx, ny = hx + sx * 2150000, hy + sy * 1400000
        pos.append((nx, ny))
        ln = s.shapes.add_connector(1, Emu(hx), Emu(hy), Emu(nx), Emu(ny))
        paint(ln.line.color, col if col != LTGREEN else GREEN)
        ln.line.width = Emu(57150)
    hub = rect(s, hx - hd // 2, hy - hd // 2, hd, hd, GREEN, MSO_SHAPE.OVAL, line=WHITE, line_w=57150)
    tb(s, 0, 0, hd, hd, [P("One", 22, bold=True, color=WHITE, align=PP_ALIGN.CENTER),
                         P("rover", 22, bold=True, color=WHITE, align=PP_ALIGN.CENTER)],
       anchor=MSO_ANCHOR.MIDDLE, shape=hub, inset=0)
    for (name, phrase, col, ink, icon, sx, sy), (nx, ny) in zip(nodes, pos):
        c = rect(s, nx - nd // 2, ny - nd // 2, nd, nd, col, MSO_SHAPE.OVAL, line=WHITE, line_w=57150)
        if icon is not None:
            rect(s, nx - 270000, ny - 270000, 540000, 540000, ink, icon)
        else:
            tb(s, 0, 0, nd, nd, [P("AI", 32, bold=True, color=ink, align=PP_ALIGN.CENTER)],
               anchor=MSO_ANCHOR.MIDDLE, shape=c, inset=0)
        bw = 3000000
        if sx < 0:
            tb(s, nx - nd // 2 - 150000 - bw, ny - 480000, bw, 960000,
               [P(name, 22, bold=True, align=PP_ALIGN.RIGHT), P(phrase, 18, align=PP_ALIGN.RIGHT)],
               anchor=MSO_ANCHOR.MIDDLE)
        else:
            tb(s, nx + nd // 2 + 150000, ny - 480000, bw, 960000,
               [P(name, 22, bold=True), P(phrase, 18)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 6 Proof of concept --------------------------------------------------
    s = new_slide(prs, layout, "Here it is.",
                  "Walk the call-outs in the order a judge would test them: moves, communicates, sees, carries.\n"
                  "Claim only what was demonstrated.\n"
                  "Mining reading, briefly: the operator stays at a distance from the hazard.\n"
                  "Photo markers 1 and 4 sit on visible parts; the camera and detection are not visible in this photo.",
                  size=44, box=(4800000, 230000, R - 4800000, 900000), align=PP_ALIGN.LEFT, sec=3, trk_x=4800000)
    pw = 4400000
    picture(s, OWN / "rover-chassis-table.jpeg", 0, 0, pw, FOOT, focus=(0.5, 0.5))
    num_circle(s, int(.28 * pw) - 210000, int(.53 * FOOT) - 210000, 420000, 1, line=WHITE)    # wheel
    num_circle(s, int(.47 * pw) - 210000, int(.27 * FOOT) - 210000, 420000, 4, line=WHITE)    # container
    items = [("6-wheel independent drive", "Rocker-bogie inspired"),
             ("80 m wireless control", "With live camera"),
             ("AI object detection", "Hammer · tennis ball · traffic cone"),
             ("Onboard container", "For transporting objects")]
    for i, (a_, b_) in enumerate(items):
        yy = 1350000 + i * 1000000
        num_circle(s, 4900000, yy + 170000, 520000, i + 1)
        tb(s, 5600000, yy, R - 5600000, 860000, [P(a_, 26, bold=True), P(b_, 20)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 7 In-house (optional) -----------------------------------------------
    s = new_slide(prs, layout, "Designed, built and repaired by us.",
                  "OPTIONAL slide. Sets up the 'nine lives' idea: every rebuild and repair made the rover better.", sec=3)
    gap = 180000
    tw = (W - 2 * gap) // 3
    tiles = [("electronics-bench.jpeg", "Wiring and electronics", (0.5, 0.42)),
             ("rover-chassis-table.jpeg", "Chassis build", (0.5, 0.40)),
             ("rover-on-floor.jpeg", "Bench testing", (0.45, 0.28))]
    for i, (f, lab, foc) in enumerate(tiles):
        xx = L + i * (tw + gap)
        picture(s, OWN / f, xx, TOP, tw, 3100000, focus=foc)
        shade(s, xx, TOP + 3100000 - 750000, tw, 750000, [(0, 0), (100, 80)], vertical=True)
        tb(s, xx + 100000, TOP + 3100000 - 480000, tw - 200000, 440000, [P(lab, 20, bold=True, color=WHITE)],
           anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, TOP + 3350000, W, 700000,
       [P(size=34, bold=True, align=PP_ALIGN.CENTER,
          runs=[("Modular", GREEN), (" · ", GOLD), ("Repairable", GREEN), (" · ", GOLD),
                ("Fabricated in-house", GREEN)])], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 8 What we demonstrated: competition-day photo ------------------------
    s = new_slide(prs, layout, "What we demonstrated.",
                  "We competed in person at Cars4Mars 2026 (SANSA, Hartebeesthoek, 19 September).\n"
                  "Everything on this slide is a capability the team has stated and built: wireless drive with a live "
                  "camera up to 80 m, and detection of a hammer, tennis ball and traffic cone, plus colour detection "
                  "for the balloons. It says what the rover can do, not which mission tasks were completed.\n"
                  "Do not call it a victory and do not apologise. If you want to say what was and was not completed, "
                  "say it out loud, plainly, and name the cause in one sentence.\n"
                  "Closing line: from a working prototype to a reliable rover. That is Phase 1.\n"
                  "Photo: the team at the Cars4Mars stall on competition day.",
                  sec=4, box=(L, 230000, 6900000, 1000000), align=PP_ALIGN.LEFT, rule=False)
    px = 7900000
    picture(s, OWN / "team-at-stall.jpeg", px, 0, SW - px, FOOT, focus=(0.5, 0.58))
    lw = 7000000
    tb(s, L, TOP - 50000, lw, 420000, [P("Cars4Mars 2026 · SANSA, 19 September", 22, bold=True)],
       anchor=MSO_ANCHOR.MIDDLE)
    missions = [("Mission 1 · Traversal", ["Wireless drive from a web control app", "Live camera feed, up to 80 m"]),
                ("Mission 2 · AI and Autonomous", ["Detects a hammer, tennis ball and traffic cone",
                                                   "Colour detection on the live camera stream"])]
    for i, (name, bullets) in enumerate(missions):
        yy = TOP + 480000 + i * 1650000
        rect(s, L, yy, 60000, 1500000, DKGREEN)
        tb(s, L + 200000, yy, lw - 200000, 460000, [P(name, 24, bold=True)], anchor=MSO_ANCHOR.MIDDLE)
        for j, t in enumerate(bullets):
            ry = yy + 500000 + j * 480000
            rect(s, L + 220000, ry + 130000, 170000, 170000, GREEN, MSO_SHAPE.OVAL)
            tb(s, L + 500000, ry, lw - 600000, 440000, [P(t, 20)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, TOP + 3850000, lw, 420000,
       [P("From a working prototype to a reliable rover.", 22, italic=True, bold=True, color=GREEN)],
       anchor=MSO_ANCHOR.MIDDLE)

    # ---- 9 Lessons, from the real build log -----------------------------------
    s = new_slide(prs, layout, "A promising design must be backed by reliable execution.",
                  "Each lesson comes from something visible in the build, not from competition day:\n"
                  "1. Reliability: the Pi runs its services under a supervisor with autostart, and a WiFi watchdog "
                  "(netconman) keeps the link up.\n"
                  "2. Integration and testing: the control app's layout only broke on a real phone (nav overflow, page "
                  "under the URL bar), and the Pi and Pico firmware needed a written serial protocol (rover_link).\n"
                  "3. Scope: the joystick was dropped for discrete drive buttons with a speed setting, and the detection "
                  "settings were simplified.\n"
                  "Team: check these against what actually happened and swap in a competition-day incident if you have one.",
                  size=32, sec=5)
    gap = 250000
    cw = (W - 2 * gap) // 3
    lessons = [("System reliability",
                "Services restart on their own and a WiFi watchdog keeps the link up, so one fault does not end a run."),
               ("Integration and testing",
                "The control app only broke on a real phone, and software and firmware agreed a written serial protocol."),
               ("Scope and project management",
                "We dropped the joystick for simple drive buttons and trimmed detection settings to ship on time.")]
    for i, (head, body) in enumerate(lessons):
        xx = L + i * (cw + gap)
        rect(s, xx, TOP, cw, 3800000, CREAM)
        rect(s, xx, TOP, cw, 70000, GREEN)
        tb(s, xx + 150000, TOP + 150000, cw - 300000, 800000, [P(f"0{i + 1}", 48, bold=True, color=GREEN)],
           anchor=MSO_ANCHOR.MIDDLE, inset=0)
        tb(s, xx + 150000, TOP + 1000000, cw - 300000, 850000, [P(head, 24, bold=True)], inset=0)
        tb(s, xx + 150000, TOP + 1900000, cw - 300000, 1900000, [P(body, 18)], inset=0)
    tb(s, L, TOP + 3860000, W, 420000, [P("Which brings us to what is next.", 24, bold=True, color=GREEN,
                                           align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 10 Bridge: why a mine? ------------------------------------------------
    s = new_slide(prs, layout, "Different planet, same problem.",
                  "This is the bridge from the lessons to the ask. Why a mine?\n"
                  "A Mars rover has to explore terrain nobody has mapped, be driven from far away, and spot things on "
                  "its own. A mine has the same three problems: tunnels and pit walls that are unsurveyed, hazards a "
                  "person should not stand next to, and areas that are slow or unsafe to reach.\n"
                  "Say plainly: we are a student prototype with potential for inspection and surveying, not a proven "
                  "mining solution. That is why Phase 1 is about reliability and testing.\n"
                  "You are speaking to mining sponsors, so this is where their world meets our rover.", sec=6)
    bw = 4800000
    tb(s, L, TOP - 20000, bw, 420000, [P("ON MARS", 20, bold=True, color=GREEN, align=PP_ALIGN.CENTER)],
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, R - bw, TOP - 20000, bw, 420000, [P("IN A MINE", 20, bold=True, color=BLACK, align=PP_ALIGN.CENTER)],
       anchor=MSO_ANCHOR.MIDDLE)
    pairs = [("Unknown, unmapped terrain", "Unsurveyed tunnels and pit walls"),
             ("Operator far from the rover", "Operator stays outside the hazard"),
             ("Detect objects, navigate alone", "Spot hazards without sending a person")]
    for i, (a_, b_) in enumerate(pairs):
        yy = TOP + 450000 + i * 1180000
        l_ = rect(s, L, yy, bw, 1000000, DKGREEN)
        tb(s, 0, 0, bw, 1000000, [P(a_, 22, bold=True, color=WHITE, align=PP_ALIGN.CENTER)],
           anchor=MSO_ANCHOR.MIDDLE, shape=l_)
        rect(s, SW // 2 - 450000, yy + 250000, 900000, 500000, GREEN, MSO_SHAPE.RIGHT_ARROW)
        r_ = rect(s, R - bw, yy, bw, 1000000, GOLD)
        tb(s, 0, 0, bw, 1000000, [P(b_, 22, bold=True, color=BLACK, align=PP_ALIGN.CENTER)],
           anchor=MSO_ANCHOR.MIDDLE, shape=r_)
    tb(s, L, TOP + 4050000, W, 300000,
       [P("A student-built prototype today, with potential for inspection and surveying.", 16, italic=True,
          align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 11 The problem: full-bleed mine ---------------------------------------
    s = new_slide(prs, layout, "Where people should not have to go.",
                  "Ask the room: how much of your inspection work still needs a person in a hazardous space?\n"
                  "The figure: 42 fatalities in South African mining in 2024, the lowest on record (Department of "
                  "Mineral and Petroleum Resources, released 23 January 2025). Say 'lowest on record, and still 42'; "
                  "do not claim the rover would have prevented any of them.\n"
                  "Source: https://www.sanews.gov.za/node/72920\n"
                  "The three examples are general inspection and survey tasks; confirm them with a mining contact.\n"
                  "Image: Sishen Mine, South Africa. Graeme Williams / Media Club, CC BY-SA 2.0, via Wikimedia Commons.",
                  size=40, color=WHITE, box=(L, 450000, 6500000, 1500000), align=PP_ALIGN.LEFT, sec=6, dark=True)
    picture(s, STOCK / "mine-sishen-open-pit.jpg", 0, 0, SW, FOOT, focus=(0.5, 0.55))
    shade(s, 0, 0, SW, FOOT, [(0, 92), (50, 75), (82, 15), (100, 0)])
    rect(s, L + 90000, 2050000, 1200000, 45720, GOLD)
    ex = ["Tunnels and stopes that need inspection", "Pit walls and stockpiles to survey",
          "Ground that is unstable or unsafe to enter"]
    for i, t in enumerate(ex):
        yy = 2250000 + i * 560000
        rect(s, L + 90000, yy + 190000, 150000, 150000, GOLD)
        tb(s, L + 380000, yy, 6000000, 530000, [P(t, 22, color=WHITE)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, 4000000, 1750000, 1200000, [P("42", 80, bold=True, color=GOLD)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L + 1800000, 4050000, 4500000, 1100000,
       [P("lives lost on South African mines in 2024: the lowest on record, and still 42.", 20, color=WHITE)],
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, 5250000, 6300000, 330000,
       [P("Source: Dept of Mineral and Petroleum Resources, 2024 statistics (SAnews)", 14, color=WHITE)])

    # ---- 12 Rover 2.0 (dark): embedded animation ------------------------------------
    s = new_slide(prs, layout, "Rover 2.0: designed, ready to build.",
                  "Click the video to play it. Let it run with no narration for the first 10 seconds, then talk through it.\n"
                  "The full CAD animation is embedded (2 min 6 s). Stop it when you have made your points; the slide is not meant to run the whole time.\n"
                  "Call-outs match what the animation shows: six sprung wheels, a sampling arm with sample containers on "
                  "deck, a sensor mast with cameras and a dish antenna, and deployable solar panels.\n"
                  "Point out two or three design decisions that came from competition lessons; this links slide 8 to the fix.\n"
                  "Say once: designed, not yet built.\n"
                  "Logistics: the video is embedded; also bring symposium/video/rover2_showcase.mp4 on a USB stick and test playback on the "
                  "presentation laptop.\n"
                  "Specs (mass, dimensions, range, payload, runtime) are not on the slide; add them if the CAD gives final numbers.",
                  color=WHITE, bg=BLACK, sec=6, dark=True)
    motif(s, SW - L - 760000, 330000, 380000, (GREEN, GOLD, WHITE, GREEN))
    vw = 6900000
    vh = vw * 9 // 16
    s.shapes.add_movie(str(HERE / "video" / "rover2_showcase.mp4"), Emu(L), Emu(TOP), Emu(vw), Emu(vh),
                       poster_frame_image=str(HERE / "video" / "rover2_poster.png"), mime_type="video/mp4")
    tag = rect(s, L, TOP, 2300000, 460000, GREEN)
    tb(s, 0, 0, 2300000, 460000, [P("Design concept", 18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)],
       anchor=MSO_ANCHOR.MIDDLE, shape=tag)
    cx = L + vw + 300000
    feats = [("Six sprung wheels", "Rough-terrain drive"),
             ("Sampling arm", "Sample containers on deck"),
             ("Sensor mast", "Cameras and dish antenna"),
             ("Solar panels", "For longer missions")]
    for i, (a_, b_) in enumerate(feats):
        yy = TOP + i * 930000
        num_circle(s, cx, yy + 190000, 480000, i + 1, fill=GOLD, color=BLACK)
        tb(s, cx + 600000, yy, R - cx - 600000, 860000,
           [P(a_, 24, bold=True, color=WHITE), P(b_, 18, color=WHITE)], anchor=MSO_ANCHOR.MIDDLE, inset=45720)

    # ---- 13 Three phases: ascending steps ----------------------------------------
    s = new_slide(prs, layout, "Three phases, each earning the next.",
                  "Each phase is funded and validated before the next.\n"
                  "Say 'inspection, surveying and future sampling', not 'mining'.\n"
                  "Sponsors can fund Phase 1 as a low-risk, clearly measurable step.\n"
                  "Add measurable targets (range, uptime, detection accuracy, field-test hours) once the team has agreed them.\n"
                  "Confirm the Phase 3 sampling claims with your supervisors.", sec=6)
    gap = 120000
    cw = (W - 2 * gap) // 3
    base = 5150000
    phases = [("PHASE 1", "Build and validate", GREEN, WHITE, 3150000,
               ["Build Rover 2.0 in stages", "Reliable drive and power", "Stronger remote control",
                "Better AI and navigation", "Realistic field testing"]),
              ("PHASE 2", "Remote inspection and surveying", DKGREEN, WHITE, 3450000,
               ["Mapping and sensing (AI / SLAM)", "Extended missions"]),
              ("PHASE 3", "Sampling", GOLD, BLACK, 3750000, ["Sampling tools", "Composition sensor"])]
    for i, (lab, name, fill, fc, hh, bullets) in enumerate(phases):
        xx = L + i * (cw + gap)
        top = base - hh
        rect(s, xx, top, cw, hh, fill)
        tb(s, xx + 120000, top + 100000, cw - 240000, 320000,
           [P(lab, 16, bold=True, color=BLACK if fill == GOLD else GOLD)])
        tb(s, xx + 120000, top + 400000, cw - 240000, 860000, [P(name, 24, bold=True, color=fc)])
        paras = [P(b, 18, color=fc, space=6) for b in bullets]
        tb(s, xx + 120000, top + 1300000, cw - 240000, hh - 1350000, paras)
    tb(s, L, 5250000, W, 480000,
       [P("Each phase ends with a field test before the next begins.", 20, bold=True, color=GREEN,
          align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 14 Roadmap ----------------------------------------------------------------
    s = new_slide(prs, layout, "The path from here.",
                  "Keep the mining claim small and honest.\n"
                  "Mention the deadline discipline from slide 3.\n"
                  "Dates and the pilot-trial site are left off on purpose until the team and a sponsor agree them.", sec=6)
    ly = TOP + 250000
    x0, x1 = L + 900000, R - 900000
    rect(s, x0, ly - 20000, x1 - x0, 40000, BLACK)
    seg = (x1 - x0) / 3
    for i, lab in enumerate(["Phase 1", "Phase 2", "Phase 3", "Field trials"]):
        cx = int(x0 + i * seg)
        rect(s, cx - 170000, ly - 170000, 340000, 340000, GOLD if i < 3 else GREEN, MSO_SHAPE.OVAL, line=BLACK)
        tb(s, cx - 900000, ly + 230000, 1800000, 420000, [P(lab, 22, bold=True, align=PP_ALIGN.CENTER)])
    d, dist, cyy = 2350000, 1550000, TOP + 1150000
    cxl, cxr = SW // 2 - dist // 2, SW // 2 + dist // 2
    left = rect(s, cxl - d // 2, cyy, d, d, GOLD, MSO_SHAPE.OVAL)
    right = rect(s, cxr - d // 2, cyy, d, d, GREEN, MSO_SHAPE.OVAL)
    set_alpha(left, 85)
    set_alpha(right, 85)
    tb(s, cxl - d // 2, cyy, d - 800000, d,
       [P("Space", 30, bold=True, color=BLACK, align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE, inset=0)
    tb(s, cxr - d // 2 + 800000, cyy, d - 800000, d,
       [P("Earth", 30, bold=True, color=WHITE, align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE, inset=0)
    tb(s, SW // 2 - 450000, cyy + d // 2 - 330000, 900000, 660000,
       [P("Shared", 14, bold=True, color=WHITE, align=PP_ALIGN.CENTER),
        P("core", 14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE, inset=0)
    tb(s, L, cyy + 500000, cxl - d // 2 - L - 150000, 1100000,
       [P("Exploration and prospecting", 22, bold=True, align=PP_ALIGN.RIGHT)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, cxr + d // 2 + 150000, cyy + 500000, R - cxr - d // 2 - 150000, 1100000,
       [P("Remote inspection and surveying", 22, bold=True)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, cyy + d + 20000, W, 380000,
       [P("Rugged mobility · autonomy · remote operation · sensing", 18, bold=True, color=GREEN,
          align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, L, cyy + d + 400000, W, 330000,
       [P("A student-built prototype. Pilot data will validate the next claims.", 16, italic=True,
          align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 15 What support builds first ------------------------------------------------
    s = new_slide(prs, layout, "What support builds first.",
                  "This is the practical ask: working tools and space, not cash.\n"
                  "Tie each item to something visible in the project: the electronics bench photo (soldering, meter, "
                  "wiring), the 3D-printed chassis and wheels, and the Pi and Pico stack that needs cameras and sensors.\n"
                  "Team: confirm this list is what you really need before presenting.",
                  box=(L, 230000, 7000000, 1000000), align=PP_ALIGN.LEFT, sec=6)
    px = 8300000
    rect(s, px, 0, SW - px, FOOT, DKGREEN)
    motif(s, px + 500000, 450000, 450000, (GREEN, GOLD, WHITE, GREEN))
    tb(s, px + 400000, 1900000, SW - px - 700000, 1700000, [P("In-kind support moves the build", 30, bold=True, color=WHITE)])
    rect(s, px + 490000, 3650000, 1200000, 45720, GOLD)
    tb(s, px + 400000, 3800000, SW - px - 700000, 1600000,
       [P("Tools, space and materials keep Rover 2.0 on schedule.", 20, color=WHITE)])
    needs = [("Working tools", "Soldering, measuring and hand tools"),
             ("Lab and workshop space", "A bench, storage and a charging area"),
             ("3D printing", "A printer and filament for parts and spares"),
             ("Compute and sensors", "Cameras, boards and sensors for Rover 2.0"),
             ("A test ground", "Rough terrain to drive and detect on")]
    for i, (a_, b_) in enumerate(needs):
        yy = TOP - 80000 + i * 840000
        num_circle(s, L, yy + 110000, 560000, i + 1, fill=GREEN, size=24)
        tb(s, L + 750000, yy, px - L - 950000, 780000, [P(a_, 24, bold=True), P(b_, 18)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 16 Student research that shapes Rover 2.0 -----------------------------
    s = new_slide(prs, layout, "Research that grows with the rover.",
                  "This replaces the 'what you get in return' slide. The point is shared work, not a pitch at someone.\n"
                  "Each strand is a student research project that already lines up with a planned part of Rover 2.0:\n"
                  "robotic arm -> Phase 3 sampling; map navigation -> Phase 2 mapping and autonomy; smart energy "
                  "management -> solar and battery power for longer missions; local server (Sovren) -> data collection "
                  "during inspections; RF communication -> a longer, more reliable control link (currently 80 m), with "
                  "our lecturers' expertise.\n"
                  "Say that anyone who works in one of these areas is welcome to talk to us.", sec=6)
    strands = [("Robotic arm", "Sampling arm for Phase 3", GREEN, WHITE),
               ("Map navigation", "Mapping and autonomy for Phase 2", DKGREEN, WHITE),
               ("Smart energy management", "Longer missions on solar and battery power", GOLD, BLACK),
               ("Local server (Sovren)", "Data collected and kept on our own network", BLACK, WHITE),
               ("RF communication", "A stronger control link, with our lecturers' expertise", LTGREEN, BLACK)]
    lw_ = 4700000
    for i, (a_, b_, fill, ink) in enumerate(strands):
        yy = TOP - 50000 + i * 830000
        box = rect(s, L, yy, lw_, 700000, fill)
        tb(s, 0, 0, lw_, 700000, [P(a_, 24, bold=True, color=ink)], anchor=MSO_ANCHOR.MIDDLE, shape=box, inset=200000)
        rect(s, L + lw_ + 250000, yy + 190000, 700000, 320000, GOLD, MSO_SHAPE.RIGHT_ARROW)
        tb(s, L + lw_ + 1050000, yy, R - L - lw_ - 1050000, 700000, [P(b_, 20, bold=True)], anchor=MSO_ANCHOR.MIDDLE)

    # ---- 17 Close -------------------------------------------------------------------------
    s = new_slide(prs, layout, None,
                  "Say the line, pause, thank the sponsors, take questions.\n"
                  "Contact details come from the centre banner in the stall photo; check the email address before presenting.",
                  sec=6, dark=True)
    pw = 7400000
    rect(s, 0, 0, pw, FOOT, GREEN)
    picture(s, STOCK / "mars-rocknest-crop.jpg", pw, 0, SW - pw, FOOT, focus=(0.28, 0.5))
    motif(s, pw - 380000 * 2 - 350000, 330000, 380000, (DKGREEN, GOLD, WHITE, DKGREEN))
    rect(s, L, 900000, 1200000, 45720, GOLD)
    tb(s, L - 91440, 1050000, pw - L - 400000, 2700000,
       [P("Let us build South Africa's next rover, and the tools for safer exploration, together.", 36, bold=True,
          color=WHITE)])
    tb(s, L - 91440, 4150000, pw - L - 400000, 1100000,
       [P("DUT Space Science and CNS Research Centre", 22, bold=True, color=WHITE, space=6),
        P("SpaceScienceCentre@dut.ac.za", 22, color=GOLD)])

    for sl, sec, dark, tx in TRACK:
        tracker(sl, sec, dark, tx)
    for sl in list(prs.slides)[first_new:]:
        title_to_front(sl)

    ids.remove(thank_you)
    ids.append(thank_you)
    prs.save(OUT)
    print("saved", OUT, "slides:", len(prs.slides))


if __name__ == "__main__":
    build()
