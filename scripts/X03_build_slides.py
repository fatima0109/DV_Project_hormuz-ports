"""X03 · Build reports/final/slides.pptx (12 slides, 16:9). Light, bright theme, no blue.
If reports/final/img/cover.jpg exists it is used as the title photo; otherwise the corridor map."""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Pt

ROOT = Path(__file__).resolve().parents[1] / 'reports' / 'final'
IMG = ROOT / 'img'
CREAM, INK, SOFT = 'FFF8EE', '2B1D2E', '6E5A66'           # background, text, muted text
CORAL, SUN, BERRY, MINT, PEACH, LILAC = 'FF5A5F', 'FFC23C', 'D8347E', '19B37D', 'FFE3D3', 'F6E6FF'
WHITE = 'FFFFFF'
HEAD, BODY = 'Cambria', 'Trebuchet MS'
W, H, IN = 13.333, 7.5, 914400
prs = Presentation()
prs.slide_width, prs.slide_height = Emu(int(W * IN)), Emu(int(H * IN))


def rgb(h):
    return RGBColor.from_string(h)


def shape(s, kind, x, y, w, h, fill, radius=None):
    sh = s.shapes.add_shape(kind, int(x * IN), int(y * IN), int(w * IN), int(h * IN))
    if radius is not None:
        sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def card(s, x, y, w, h, fill=WHITE, radius=0.1):
    return shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, radius)


def blob(s, x, y, d, fill):
    return shape(s, MSO_SHAPE.OVAL, x, y, d, d, fill)


def slide(bg=CREAM, deco=True):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(bg)
    if deco:  # soft colour circles in the corners
        blob(s, 11.6, -1.1, 2.6, PEACH)
        blob(s, 12.5, 0.9, 0.9, SUN)
        blob(s, -0.8, 6.5, 1.8, LILAC)
    return s


def text(s, x, y, w, h, lines, size=18, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.1, italic=False):
    tb = s.shapes.add_textbox(int(x * IN), int(y * IN), int(w * IN), int(h * IN))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.line_spacing = align, spacing
        r = p.add_run()
        r.text = line
        r.font.size, r.font.name, r.font.bold, r.font.italic = Pt(size), font, bold, italic
        r.font.color.rgb = rgb(color)
    return tb


def picture(s, name, x, y, w, h, pad=0.14, fill=WHITE):
    card(s, x, y, w, h, fill=fill, radius=0.06)
    iw, ih = Image.open(IMG / name).size
    bw, bh = w - 2 * pad, h - 2 * pad
    sc = min(bw / iw, bh / ih)
    pw, ph = iw * sc, ih * sc
    s.shapes.add_picture(str(IMG / name), int((x + pad + (bw - pw) / 2) * IN),
                         int((y + pad + (bh - ph) / 2) * IN), int(pw * IN), int(ph * IN))


def heading(s, kicker, title, color=CORAL):
    pill(s, 0.7, 0.5, len(kicker) * 0.13 + 0.6, kicker, fill=color, size=12)
    text(s, 0.7, 1.05, 11.0, 1.0, title, size=38, font=HEAD, bold=True)


def pill(s, x, y, w, label, fill=CORAL, color=WHITE, size=13):
    card(s, x, y, w, 0.42, fill=fill, radius=0.5)
    text(s, x, y, w, 0.42, label, size=size, color=color, font=BODY, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)


def stat(s, x, y, w, h, big, small, fill, color=WHITE, sub=WHITE):
    card(s, x, y, w, h, fill=fill, radius=0.14)
    text(s, x + 0.35, y + 0.3, w - 0.7, 1.0, big, size=54, color=color, font=HEAD, bold=True)
    text(s, x + 0.35, y + h - 0.9, w - 0.7, 0.7, small, size=16, color=sub)


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t


# 1 Title
s = slide(deco=False)
blob(s, 7.2, -1.6, 7.6, PEACH)
blob(s, 11.9, 5.4, 2.2, SUN)
blob(s, 6.6, 5.9, 1.0, BERRY)
cover = 'cover.jpg' if (IMG / 'cover.jpg').exists() else 'm1_11_map.png'
picture(s, cover, 6.75, 1.0, 6.0, 4.6, pad=0.14)
text(s, 6.9, 5.72, 5.8, 0.3, 'The Strait of Hormuz seen from the International Space Station. Photo: NASA', size=11, color=SOFT, italic=True)
pill(s, 0.8, 1.2, 3.3, 'CS 366  Data Visualization', fill=BERRY, size=12)
text(s, 0.8, 1.9, 6.2, 2.6, ['When the', 'Strait Closed'], size=62, font=HEAD, bold=True, spacing=0.9)
text(s, 0.8, 4.15, 5.6, 1.0, 'Where Gulf shipping went in 2026, and why Pakistan felt it first',
     size=21, color=SOFT, italic=True)
pill(s, 0.8, 5.55, 1.95, 'Saneha Akhtar', fill=CORAL)
pill(s, 2.9, 5.55, 1.45, 'Munazza', fill=SUN, color=INK)
pill(s, 4.5, 5.55, 1.25, 'Fatima', fill=MINT)
notes(s, 'Saneha: One question. When a big sea route shuts, where does the traffic go, and how exposed is Pakistan?')

# 2 Why it matters
s = slide()
heading(s, 'Why it matters', 'A crowded sea lane went quiet')
stat(s, 0.7, 2.4, 3.8, 2.4, '85', 'ships a day crossed Hormuz in 2025', SUN, color=INK, sub=INK)
stat(s, 4.75, 2.4, 3.8, 2.4, '6', 'ships a day after the war began on 28 Feb 2026', CORAL)
stat(s, 8.8, 2.4, 3.8, 2.4, '−93%', 'and it never came back this year', BERRY)
card(s, 0.7, 5.15, 11.9, 1.6, fill=WHITE, radius=0.2)
text(s, 1.1, 5.15, 11.1, 1.6, 'Pakistan buys most of its fuel from the Gulf, and nearly all of it arrives by sea. '
     'So we asked where the ships went, how fast things settled, and how exposed Karachi and Port Qasim are.',
     size=19, anchor=MSO_ANCHOR.MIDDLE, spacing=1.25)
notes(s, 'Saneha: Before the war about 85 ships a day. After, about 6.')

# 3 Data
s = slide()
heading(s, 'Our data', 'Nine open sources, joined into one story', color=MINT)
items = [('202,160', 'port days', '70 ports, 2019 to 2026', CORAL), ('11,552', 'route days', 'four big sea routes', SUN),
         ('213', 'incidents', 'attacks and threats at sea', BERRY), ('2,888', 'oil prices', 'one for every day', MINT),
         ('132', 'disruptions', 'storms, floods and wars', SUN), ('41,025', 'climate rows', 'damage as the planet warms', CORAL)]
for i, (n, a, b, c) in enumerate(items):
    x, y = 0.7 + (i % 3) * 4.0, 2.3 + (i // 3) * 2.25
    card(s, x, y, 3.8, 2.05, fill=WHITE, radius=0.14)
    card(s, x + 0.35, y + 0.35, 0.18, 1.35, fill=c, radius=0.5)
    text(s, x + 0.75, y + 0.25, 2.9, 0.8, n, size=36, font=HEAD, bold=True)
    text(s, x + 0.75, y + 1.0, 2.9, 0.4, a, size=17, color=c if c != SUN else 'C98A00', bold=True)
    text(s, x + 0.75, y + 1.4, 2.9, 0.4, b, size=14, color=SOFT)
notes(s, 'Saneha: ship tracking, ports, oil prices, attack reports, disasters and climate risk.')

# 4 Cleaning
s = slide()
heading(s, 'Cleaning in Tableau Prep', 'Three messy problems we fixed', color=BERRY)
picture(s, 'prep_brent.png', 0.7, 2.2, 7.3, 4.6)
for i, (t, d, c) in enumerate([('Gaps in the oil price', 'Weekends filled with the last known price, and flagged', SUN),
                               ('Facts locked in PDFs', '213 incidents copied out of reports, every date checked', CORAL),
                               ('Jammed ship signals', 'Every Hormuz day after the shock marked as low confidence', MINT)]):
    y = 2.2 + i * 1.57
    card(s, 8.3, y, 4.3, 1.42, fill=WHITE, radius=0.18)
    blob(s, 8.55, y + 0.42, 0.55, c)
    text(s, 9.3, y + 0.22, 3.2, 0.5, t, size=18, font=HEAD, bold=True)
    text(s, 9.3, y + 0.7, 3.2, 0.7, d, size=14, color=SOFT)
notes(s, 'Fatima and Munazza: every rule written down, approved, and checked against a Python copy.')

# 5 Merge
s = slide()
heading(s, 'Joining the tables', 'Count first, then join')
card(s, 0.7, 2.3, 5.8, 4.5, fill=WHITE, radius=0.1)
text(s, 1.1, 2.6, 5.0, 0.5, 'The right way', size=22, color=MINT, font=HEAD, bold=True)
text(s, 1.1, 3.3, 5.0, 3.3, ['Count incidents per day first', 'Rows stay at exactly 202,160',
                             '1,528,563 port calls, same as the raw file', 'All 39 checks passed'],
     size=18, spacing=1.6)
card(s, 6.85, 2.3, 5.8, 4.5, fill=CORAL, radius=0.1)
text(s, 7.25, 2.6, 5.0, 0.5, 'The wrong way', size=22, color=WHITE, font=HEAD, bold=True)
text(s, 7.25, 3.2, 5.0, 1.3, '+42,027', size=66, color=SUN, font=HEAD, bold=True)
text(s, 7.25, 4.6, 5.0, 2.0, 'fake port calls appear if you join the raw incident list straight in. '
     'That is 208,530 rows instead of 202,160.', size=18, color=WHITE, spacing=1.3)
notes(s, 'Saneha: this is why we count before we join.')

# 6 Who it is for
s = slide()
heading(s, 'Who it is for', 'Four people, four decisions', color=MINT)
for i, (who, q, d, c) in enumerate([('Port planners', 'Which routes still work, and for how long?', 'D1 + D2', CORAL),
                                    ('Insurers', 'How long does the risk last, and where?', 'D3', SUN),
                                    ('Fuel companies', 'How fast does the oil price react?', 'D1 + D3', BERRY),
                                    ('Government', 'How exposed is Pakistan right now?', 'D2', MINT)]):
    x = 0.7 + i * 3.02
    card(s, x, 2.3, 2.85, 4.4, fill=c, radius=0.12)
    tc = INK if c == SUN else WHITE
    text(s, x + 0.3, 2.6, 2.3, 0.9, who, size=24, color=tc, font=HEAD, bold=True)
    text(s, x + 0.3, 3.6, 2.3, 1.8, q, size=18, color=tc, spacing=1.25)
    pill(s, x + 0.3, 5.9, 1.3, d, fill=WHITE, color=INK)
notes(s, 'Munazza: each dashboard answers one of these decisions.')

# 7-9 Dashboards
for name, kick, title, who, c in [('dash_D1.png', 'Dashboard 1', 'Where did Gulf shipping go?', 'Saneha', CORAL),
                                  ('dash_D2.png', 'Dashboard 2', 'How exposed is Pakistan?', 'Munazza', SUN),
                                  ('dash_D3.png', 'Dashboard 3', 'What moved with the collapse?', 'Fatima', MINT)]:
    s = slide(deco=False)
    blob(s, 11.4, -1.3, 2.8, PEACH)
    pill(s, 0.7, 0.4, 2.6, kick + '  ·  live demo', fill=c, color=INK if c == SUN else WHITE, size=12)
    text(s, 0.7, 0.9, 10, 0.8, title, size=32, font=HEAD, bold=True)
    picture(s, name, 0.7, 1.75, 11.9, 5.45, pad=0.14)
    notes(s, f'{who}: demo this dashboard live. This slide is the backup if the demo fails.')

# 10 Insights
s = slide()
heading(s, 'What we found', 'Five things the dashboards make clear', color=BERRY)
ins = [('−93%', 'Hormuz traffic collapsed, and no other route picked it up', CORAL),
       ('3.3', 'ships a day by late 2026. The lane never reopened', SUN),
       ('99.6%', 'of Pakistan’s sea imports pass through just Karachi and Port Qasim', BERRY),
       ('$138', 'oil peaked on 7 April, then calmed while ships stayed away', MINT),
       ('94', 'of the 213 attacks and threats happened inside the Strait itself', CORAL)]
for i, (n, d, c) in enumerate(ins):
    y = 2.2 + i * 0.98
    card(s, 0.7, y, 11.9, 0.84, fill=WHITE, radius=0.35)
    card(s, 0.7, y, 2.4, 0.84, fill=c, radius=0.35)
    text(s, 0.7, y, 2.4, 0.84, n, size=28, color=INK if c == SUN else WHITE, font=HEAD, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.4, y, 9.0, 0.84, d, size=19, anchor=MSO_ANCHOR.MIDDLE)
notes(s, 'Fatima: we also tested one idea that turned out wrong. Not every 2026 day was lower than every 2025 day, '
         'but the middle half of days never overlapped.')

# 11 Recommendations
s = slide()
heading(s, 'What to do', 'Plan for months, not weeks', color=MINT)
for i, (who, d, c) in enumerate([('Planners', 'Make sure Karachi and Port Qasim can cover for each other. Do not count on other sea routes.', CORAL),
                                 ('Insurers', 'Use different recovery times for war and for weather, and reprice at every new phase of the crisis.', SUN),
                                 ('Fuel companies', 'Protect yourself hardest in the first two months after a closure, when prices jump most.', BERRY)]):
    x = 0.7 + i * 4.0
    card(s, x, 2.4, 3.8, 4.3, fill=WHITE, radius=0.12)
    card(s, x, 2.4, 3.8, 0.9, fill=c, radius=0.3)
    text(s, x + 0.35, 2.4, 3.1, 0.9, who, size=24, color=INK if c == SUN else WHITE, font=HEAD, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.35, 3.6, 3.1, 2.9, d, size=18, spacing=1.35)
notes(s, 'Munazza: one clear action for each user.')

# 12 Limits and thanks
s = slide()
heading(s, 'Honest limits', 'What our data can and cannot tell you', color=CORAL)
for i, (d, c) in enumerate([('Ship tracking is weak in a war zone, so low counts are flagged, never called zero', CORAL),
                            ('We show links between things, not proof of what caused them', SUN),
                            ('Climate figures come from a model, not from real losses', BERRY),
                            ('Our data stops on 27 November 2026', MINT)]):
    y = 2.3 + i * 1.0
    card(s, 0.7, y, 7.7, 0.82, fill=WHITE, radius=0.4)
    blob(s, 0.92, y + 0.2, 0.42, c)
    text(s, 1.6, y, 6.6, 0.82, d, size=17, anchor=MSO_ANCHOR.MIDDLE)
card(s, 8.8, 2.3, 3.8, 3.8, fill=CORAL, radius=0.14)
blob(s, 11.7, 1.95, 1.0, SUN)
text(s, 8.8, 2.3, 3.8, 3.8, ['Thank you', 'Questions?'], size=34, color=WHITE, font=HEAD, bold=True,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=1.3)
notes(s, 'Saneha: close with the limits and invite questions.')

out = ROOT / 'slides.pptx'
prs.save(out)
print(out, len(prs.slides), 'slides, cover', cover)
