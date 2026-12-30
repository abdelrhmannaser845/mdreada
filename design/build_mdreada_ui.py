import json
import os
import subprocess
import sys

CLI_PATH = r"C:\Program Files\FigCraft\figcraft-cli.exe"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
LOGO_DIR = os.path.join(PROJECT_DIR, "brand", "mdreada Alcala Identity", "logo")
OUT_FIGCRAFT = os.path.join(BASE_DIR, "mdreada-ui.figcraft")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")

LOGO_LIGHT = os.path.join(LOGO_DIR, "mdreada-logo.png")
LOGO_DARK = os.path.join(LOGO_DIR, "mdreada-logo-on-dark.png")
MARK_LIGHT = os.path.join(LOGO_DIR, "mdreada-mark.png")
MARK_DARK = os.path.join(LOGO_DIR, "mdreada-mark-on-dark.png")
MARK_MONO_WHITE = os.path.join(LOGO_DIR, "mdreada-mark-mono-white.png")
APP_ICON = os.path.join(LOGO_DIR, "mdreada-app-icon.png")

# Alcalá Identity Palette
C = {
    "vitela": "#F1E6CC",
    "vitela_elevated": "#F7EFE0",
    "vitela_chrome": "#E8DBBD",
    "vitela_sidebar": "#EAE0C8",
    "vitela_rail": "#EFE4CA",
    "vitela_editor": "#EFE5CE",
    "vitela_hairline": "#D4C4A3",
    "tinta": "#2B2118",
    "rubrica": "#A32D1C",
    "oro": "#D9A93F",
    "coral": "#E8705A",
    "sepia": "#6B5A45",
    "dark_ground": "#1F1812",
    "dark_chrome": "#17120D",
    "dark_card": "#2A2119",
    "dark_hairline": "#382D22",
    "dark_muted": "#A69680",
    "code_mint": "#9EC49F",
}

FONT_SERIF = "Georgia"
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"


class FigCraftBuilder:
    def __init__(self):
        self.commands = []
        self.next_id = 2

    def _alloc(self):
        nid = self.next_id
        self.next_id += 1
        return nid

    def frame(self, name, x, y, w, h, bg, stroke=None, stroke_w=1, clip=True):
        props = {
            "fills": [{"type": "solid", "color": bg}],
            "clip": clip,
        }
        if stroke:
            props["strokes"] = [{"type": "solid", "color": stroke, "weight": stroke_w}]
        self.commands.append({
            "command": "frame.create",
            "params": {
                "name": name,
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "props": props,
            },
        })
        return self._alloc()

    def rect(self, parent, x, y, w, h, fill=None, stroke=None, stroke_w=1, radius=0, opacity=None, name="Rect"):
        props = {}
        if fill is not None:
            props["fills"] = [{"type": "solid", "color": fill}]
        else:
            props["fills"] = []
        if stroke is not None:
            props["strokes"] = [{"type": "solid", "color": stroke, "weight": stroke_w}]
        if radius:
            props["cornerRadius"] = radius
        if opacity is not None:
            props["opacity"] = opacity
        self.commands.append({
            "command": "shape.rectangle",
            "params": {
                "name": name,
                "parent": parent,
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "props": props,
            },
        })
        return self._alloc()

    def shadow_card(self, parent, x, y, w, h, fill, stroke, stroke_w=2, radius=6, offset=6, shadow_color="#2B2118", name="Card"):
        self.rect(parent, x + offset, y + offset, w, h, fill=shadow_color, radius=radius, name=f"{name}_Shadow")
        return self.rect(parent, x, y, w, h, fill=fill, stroke=stroke, stroke_w=stroke_w, radius=radius, name=name)

    def ellipse(self, parent, x, y, w, h, fill, stroke=None, stroke_w=1, name="Dot"):
        props = {"fills": [{"type": "solid", "color": fill}]}
        if stroke:
            props["strokes"] = [{"type": "solid", "color": stroke, "weight": stroke_w}]
        self.commands.append({
            "command": "shape.ellipse",
            "params": {
                "name": name,
                "parent": parent,
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "props": props,
            },
        })
        return self._alloc()

    def line(self, parent, x, y, length, color, weight=1, rotation=0, name="Divider"):
        self.commands.append({
            "command": "shape.line",
            "params": {
                "name": name,
                "parent": parent,
                "x": x,
                "y": y,
                "width": length,
                "props": {
                    "strokes": [{"type": "solid", "color": color, "weight": weight}],
                    "rotation": rotation,
                },
            },
        })
        return self._alloc()

    def text(self, parent, txt, x, y, size=14, weight=400, color="#2B2118", family=FONT_SANS, width=None, italic=False, letter_spacing=None, name=None):
        props = {
            "fontSize": size,
            "fontWeight": weight,
            "fontFamily": family,
            "fills": [{"type": "solid", "color": color}],
        }
        if italic:
            props["fontStyle"] = "italic"
        if letter_spacing:
            props["letterSpacing"] = letter_spacing
        params = {
            "text": str(txt),
            "parent": parent,
            "x": x,
            "y": y,
            "props": props,
        }
        if width is not None:
            params["width"] = width
        if name is not None:
            params["name"] = name
        self.commands.append({
            "command": "text.create",
            "params": params,
        })
        return self._alloc()

    def image(self, parent, path, x, y, w, h, mode="fit", name="BrandImage"):
        self.commands.append({
            "command": "image.place",
            "params": {
                "path": path,
                "parent": parent,
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "mode": mode,
                "name": name,
            },
        })
        return self._alloc()


def build_top_bar(b, f, dark=False, active_mode="Read", tabs=None):
    bg = C["dark_chrome"] if dark else C["vitela_chrome"]
    hair = C["dark_hairline"] if dark else C["vitela_hairline"]
    ink = C["vitela"] if dark else C["tinta"]
    muted = C["dark_muted"] if dark else C["sepia"]
    accent = C["coral"] if dark else C["rubrica"]
    active_tab_bg = C["dark_ground"] if dark else C["vitela"]
    pill_bg = C["dark_card"] if dark else C["vitela_elevated"]

    b.rect(f, 0, 0, 1440, 48, fill=bg, name="TopBar")
    b.line(f, 0, 48, 1440, hair, weight=1, name="TopBar_BottomRule")

    # Window traffic dots
    b.ellipse(f, 18, 19, 10, 10, fill=accent, name="WinDot_Close")
    b.ellipse(f, 34, 19, 10, 10, fill=C["oro"], name="WinDot_Min")
    b.ellipse(f, 50, 19, 10, 10, fill=muted, name="WinDot_Max")

    # Brand mark
    mark_path = MARK_DARK if dark else MARK_LIGHT
    b.image(f, mark_path, 76, 14, 25, 20, name="TopBar_Mark")

    # Tabs
    if tabs is None:
        tabs = [("alcala-guide.md", True), ("README.md", False), ("notes.md", False)]
    tx = 120
    for label, is_active in tabs:
        tw = max(124, len(label) * 8 + 44)
        if is_active:
            b.rect(f, tx, 8, tw, 40, fill=active_tab_bg, radius=6, name=f"Tab_Active_{label}")
            b.rect(f, tx, 8, tw, 3, fill=accent, name=f"Tab_Accent_{label}")
            b.text(f, label, tx + 16, 20, size=12, weight=600, color=ink, family=FONT_MONO)
            b.text(f, "x", tx + tw - 20, 19, size=11, weight=600, color=muted, family=FONT_SANS)
        else:
            b.text(f, label, tx + 14, 20, size=12, weight=400, color=muted, family=FONT_MONO)
        tx += tw + 8

    # Plus tab button
    b.rect(f, tx + 2, 14, 24, 22, fill=pill_bg, stroke=hair, stroke_w=1, radius=4, name="Tab_Add")
    b.text(f, "+", tx + 10, 16, size=13, weight=600, color=muted, family=FONT_SANS)

    # Right segmented mode control: Read | Split | Raw
    seg_x = 1094
    b.rect(f, seg_x, 10, 174, 28, fill=pill_bg, stroke=hair, stroke_w=1, radius=6, name="Mode_Segmented")
    modes = [("Read", 0, 56), ("Split", 58, 56), ("Raw", 116, 54)]
    for m_label, mx, mw in modes:
        if m_label == active_mode:
            b.rect(f, seg_x + 2 + mx, 12, mw, 24, fill=accent, radius=4, name=f"Mode_{m_label}_Active")
            m_color = C["vitela"] if not dark else C["dark_chrome"]
            b.text(f, m_label, seg_x + 2 + mx + 14, 17, size=11, weight=700, color=m_color, family=FONT_SANS)
        else:
            b.text(f, m_label, seg_x + 2 + mx + 14, 17, size=11, weight=600, color=muted, family=FONT_SANS)

    # Cmd+K search pill
    b.rect(f, 1280, 10, 96, 28, fill=pill_bg, stroke=hair, stroke_w=1, radius=6, name="Search_Pill")
    b.text(f, "Search", 1290, 17, size=11, weight=500, color=muted, family=FONT_SANS)
    b.rect(f, 1336, 14, 34, 20, fill=bg, stroke=hair, stroke_w=1, radius=4, name="Search_Kbd")
    b.text(f, "Ctrl+K", 1340, 18, size=9, weight=700, color=ink, family=FONT_MONO)

    # Theme pill
    b.rect(f, 1386, 10, 38, 28, fill=pill_bg, stroke=hair, stroke_w=1, radius=6, name="Theme_Btn")
    b.text(f, "T" if dark else "D", 1401, 16, size=12, weight=700, color=accent, family=FONT_SERIF)


def build_sidebar(b, f, dark=False, active_file="alcala-guide.md"):
    bg = C["dark_chrome"] if dark else C["vitela_sidebar"]
    hair = C["dark_hairline"] if dark else C["vitela_hairline"]
    ink = C["vitela"] if dark else C["tinta"]
    muted = C["dark_muted"] if dark else C["sepia"]
    accent = C["coral"] if dark else C["rubrica"]
    active_bg = C["dark_card"] if dark else C["vitela_elevated"]

    b.rect(f, 0, 49, 248, 851, fill=bg, name="Sidebar")
    b.rect(f, 248, 49, 1, 851, fill=hair, name="Sidebar_RightRule")

    # Logo header
    if dark:
        b.rect(f, 16, 62, 136, 42, fill=C["dark_ground"], stroke=hair, stroke_w=1, radius=6, name="Logo_DarkBadge")
        b.image(f, LOGO_DARK, 25, 66, 118, 34, name="Sidebar_Logo_Dark")
    else:
        b.image(f, LOGO_LIGHT, 20, 64, 118, 34, name="Sidebar_Logo_Light")

    b.text(f, "VAULT / MDREADA", 20, 122, size=10, weight=700, color=muted, family=FONT_MONO, letter_spacing="6%")
    b.line(f, 20, 142, 208, hair, weight=1, name="Sidebar_Rule1")

    items = [
        ("folder", "docs/", 0),
        ("file", "alcala-guide.md", 1),
        ("file", "typography.md", 1),
        ("file", "shortcuts.md", 1),
        ("folder", "notes/", 0),
        ("file", "glossary.md", 1),
        ("file", "changelog.md", 1),
        ("file", "README.md", 0),
        ("file", "LICENSE.md", 0),
    ]
    y = 156
    for kind, label, indent in items:
        is_active = (label == active_file)
        ix = 20 + indent * 16
        if is_active:
            b.rect(f, 12, y - 5, 224, 30, fill=active_bg, radius=5, name=f"Nav_Active_{label}")
            b.rect(f, 12, y - 5, 3, 30, fill=accent, name=f"Nav_Bar_{label}")
        if kind == "folder":
            b.rect(f, ix, y + 4, 10, 8, fill=C["oro"], radius=2, name=f"FolderIcon_{label}")
            b.text(f, label, ix + 18, y + 1, size=13, weight=700, color=ink, family=FONT_SANS)
        else:
            dot_c = accent if is_active else muted
            b.ellipse(f, ix + 2, y + 6, 6, 6, fill=dot_c, name=f"FileDot_{label}")
            b.text(f, label, ix + 16, y + 1, size=13, weight=600 if is_active else 400, color=ink if is_active else muted, family=FONT_SANS)
        y += 34

    # Bottom vault stats
    b.line(f, 20, 824, 208, hair, weight=1, name="Sidebar_BottomRule")
    b.text(f, "1,420 words  ·  6 min read", 20, 840, size=11, weight=500, color=muted, family=FONT_SANS)
    b.text(f, "UTF-8  ·  Markdown GFM", 20, 860, size=10, weight=400, color=muted, family=FONT_MONO)


def build_outline_rail(b, f, dark=False, active_heading="The Five Openings", progress_pct="62%"):
    bg = C["dark_chrome"] if dark else C["vitela_rail"]
    hair = C["dark_hairline"] if dark else C["vitela_hairline"]
    ink = C["vitela"] if dark else C["tinta"]
    muted = C["dark_muted"] if dark else C["sepia"]
    accent = C["coral"] if dark else C["rubrica"]
    track_bg = C["dark_card"] if dark else C["vitela_chrome"]

    x0 = 1180
    b.rect(f, x0, 49, 260, 851, fill=bg, name="OutlineRail")
    b.rect(f, x0, 49, 1, 851, fill=hair, name="OutlineRail_LeftRule")

    b.text(f, "ON THIS PAGE", x0 + 24, 76, size=10, weight=700, color=muted, family=FONT_MONO, letter_spacing="6%")

    toc = [
        ("On Reading Clear Pages", 0),
        ("The Five Openings", 0),
        ("Typography & Measure", 1),
        ("Fenced Code Blocks", 1),
        ("Marginal Glosses", 0),
        ("Keyboard Navigation", 0),
    ]
    y = 108
    for label, level in toc:
        is_active = (label == active_heading)
        if is_active:
            b.rect(f, x0 + 18, y - 2, 3, 20, fill=accent, name="TOC_ActiveBar")
        b.text(
            f,
            label,
            x0 + 28 + level * 12,
            y,
            size=12,
            weight=700 if is_active else 400,
            color=ink if is_active else muted,
            family=FONT_SANS,
        )
        y += 30

    b.line(f, x0 + 24, 312, 212, hair, weight=1, name="TOC_Rule")

    # Reading progress
    b.text(f, f"READING PROGRESS  {progress_pct}", x0 + 24, 332, size=10, weight=700, color=muted, family=FONT_MONO)
    b.rect(f, x0 + 24, 356, 212, 6, fill=track_bg, radius=3, name="Progress_Track")
    fill_w = 132 if progress_pct == "62%" else 170
    b.rect(f, x0 + 24, 356, fill_w, 6, fill=accent, radius=3, name="Progress_Fill")

    # Backlinks
    b.line(f, x0 + 24, 388, 212, hair, weight=1, name="Backlinks_Rule")
    b.text(f, "BACKLINKS (2)", x0 + 24, 408, size=10, weight=700, color=muted, family=FONT_MONO, letter_spacing="6%")

    for idx, (doc_name, snippet) in enumerate([
        ("README.md", "See the Alcalá reading principles..."),
        ("typography.md", "Measure capped at 680 px on Vitela..."),
    ]):
        cy = 436 + idx * 74
        b.rect(f, x0 + 24, cy, 212, 60, fill=track_bg, stroke=hair, stroke_w=1, radius=6, name=f"Backlink_{idx}")
        b.text(f, doc_name, x0 + 36, cy + 10, size=12, weight=700, color=accent, family=FONT_MONO)
        b.text(f, snippet, x0 + 36, cy + 30, size=11, weight=400, color=muted, family=FONT_SANS, width=188)


def build_frame_1_light(b):
    f = b.frame("01_Reader_Light_Vitela", 0, 0, 1440, 900, C["vitela"])
    build_top_bar(b, f, dark=False, active_mode="Read")
    build_sidebar(b, f, dark=False, active_file="alcala-guide.md")
    build_outline_rail(b, f, dark=False, active_heading="The Five Openings", progress_pct="62%")

    # Center editorial column (x: 248..1180 => center 714, column width 680 => x=374)
    cx = 374
    cw = 680
    b.text(f, "DOCS / ALCALA-GUIDE.MD  ·  UPDATED DEC 2026", cx, 86, size=11, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="5%")
    b.text(f, "On Reading Clear Pages", cx, 112, size=34, weight=700, color=C["tinta"], family=FONT_SERIF, width=cw)
    b.line(f, cx, 166, cw, C["rubrica"], weight=2, name="H1_RubricaRule")

    b.text(
        f,
        "The Puerta de Alcalá is a Madrid gate that carries an inscription: a structure you pass through with words on top. mdreada brings that same quiet clarity to long-form Markdown reading.",
        cx,
        186,
        size=16,
        weight=400,
        color=C["tinta"],
        family=FONT_SANS,
        width=cw,
    )

    b.text(f, "The Five Openings", cx, 260, size=22, weight=700, color=C["rubrica"], family=FONT_SERIF, width=cw)

    bullets = [
        ("Vitela Paper Ground:", "Warm #F1E6CC canvas eliminates harsh white glare during long sessions."),
        ("Editorial Measure:", "Line length stays capped at 680 px with generous vertical rhythm."),
        ("Rubricated Hierarchy:", "Headings and active markers use Rúbrica #A32D1C for instant scanning."),
    ]
    by = 304
    for lead, rest in bullets:
        b.ellipse(f, cx + 4, by + 7, 7, 7, fill=C["oro"], name=f"Bullet_{by}")
        b.text(f, f"{lead} {rest}", cx + 22, by, size=14, weight=400, color=C["tinta"], family=FONT_SANS, width=cw - 22)
        by += 44

    # Blockquote
    b.rect(f, cx, 448, 4, 58, fill=C["rubrica"], name="Quote_Bar")
    b.text(
        f,
        "\"A small mark, a clear page. Plain, patient and brief — every margin serves the text.\"",
        cx + 20,
        456,
        size=16,
        weight=400,
        color=C["sepia"],
        family=FONT_SERIF,
        italic=True,
        width=cw - 24,
    )

    # Fenced code block (Tinta ground)
    b.rect(f, cx, 534, cw, 134, fill=C["tinta"], radius=8, name="CodeBlock")
    b.rect(f, cx + 18, 548, 48, 20, fill="#3D3024", radius=4, name="CodeLang_Pill")
    b.text(f, "BASH", cx + 26, 552, size=10, weight=700, color=C["oro"], family=FONT_MONO)
    b.text(f, "Copy", cx + cw - 52, 552, size=11, weight=600, color=C["dark_muted"], family=FONT_SANS)
    b.text(f, "$ mdreada open ./docs/alcala-guide.md --theme vitela", cx + 20, 582, size=13, weight=400, color=C["vitela"], family=FONT_MONO, width=cw - 40)
    b.text(f, "$ mdreada export --format pdf --measure 680px", cx + 20, 610, size=13, weight=400, color=C["code_mint"], family=FONT_MONO, width=cw - 40)
    b.text(f, "# Ready in 14 ms · 1,420 words indexed", cx + 20, 636, size=12, weight=400, color=C["dark_muted"], family=FONT_MONO, width=cw - 40)

    # Marginal Gloss Callout
    b.rect(f, cx, 694, cw, 108, fill=C["vitela_elevated"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Gloss_Callout")
    b.rect(f, cx, 694, 4, 108, fill=C["oro"], name="Gloss_GoldBar")
    b.text(f, "GLOSS · 10TH-11TH C. SCRIBES", cx + 20, 710, size=11, weight=700, color=C["rubrica"], family=FONT_MONO, letter_spacing="4%")
    b.text(
        f,
        "Like Spanish monastery glosses written beside the main text, mdreada keeps backlinks and outlines in quiet side rails without crowding the reading column.",
        cx + 20,
        734,
        size=13,
        weight=400,
        color=C["tinta"],
        family=FONT_SANS,
        width=cw - 40,
    )


def build_frame_2_dark(b):
    f = b.frame("02_Reader_Dark_Tinta", 1560, 0, 1440, 900, C["dark_ground"])
    build_top_bar(
        b,
        f,
        dark=True,
        active_mode="Read",
        tabs=[("typography.md", True), ("alcala-guide.md", False), ("README.md", False)],
    )
    build_sidebar(b, f, dark=True, active_file="typography.md")
    build_outline_rail(b, f, dark=True, active_heading="Typography & Measure", progress_pct="78%")

    cx = 374
    cw = 680
    b.text(f, "DOCS / TYPOGRAPHY.MD  ·  TINTA DARK THEME", cx, 86, size=11, weight=700, color=C["dark_muted"], family=FONT_MONO, letter_spacing="5%")
    b.text(f, "Typography & Measure", cx, 112, size=34, weight=700, color=C["vitela"], family=FONT_SERIF, width=cw)
    b.line(f, cx, 166, cw, C["coral"], weight=2, name="Dark_H1Rule")

    b.text(
        f,
        "In low-light reading, mdreada switches from Vitela to warm Tinta ground (#1F1812) and elevates headings with Coral (#E8705A) so contrast stays gentle on the eyes.",
        cx,
        186,
        size=16,
        weight=400,
        color=C["vitela"],
        family=FONT_SANS,
        width=cw,
    )

    b.text(f, "Type Specimen Matrix", cx, 260, size=22, weight=700, color=C["coral"], family=FONT_SERIF, width=cw)

    # Editorial Table
    b.rect(f, cx, 304, cw, 210, fill=C["dark_card"], stroke=C["dark_hairline"], stroke_w=1, radius=6, name="Dark_Table")
    b.rect(f, cx, 304, cw, 38, fill=C["dark_chrome"], name="Dark_TableHeader")
    b.text(f, "ROLE", cx + 18, 316, size=11, weight=700, color=C["oro"], family=FONT_MONO)
    b.text(f, "TYPEFACE", cx + 170, 316, size=11, weight=700, color=C["oro"], family=FONT_MONO)
    b.text(f, "SIZE / WEIGHT", cx + 380, 316, size=11, weight=700, color=C["oro"], family=FONT_MONO)
    b.text(f, "COLOR", cx + 540, 316, size=11, weight=700, color=C["oro"], family=FONT_MONO)

    rows = [
        ("Document H1", "Ibarra Real Nova", "34 px / Bold", "#F1E6CC"),
        ("Section H2", "Ibarra Real Nova", "22 px / Bold", "#E8705A"),
        ("Body Prose", "Source Sans 3", "15 px / Regular", "#F1E6CC"),
        ("Code & Meta", "Consolas", "13 px / Regular", "#D9A93F"),
    ]
    ry = 354
    for idx, (role, face, sw, col) in enumerate(rows):
        if idx > 0:
            b.line(f, cx + 16, ry - 8, cw - 32, C["dark_hairline"], weight=1, name=f"TableRowRule_{idx}")
        b.text(f, role, cx + 18, ry, size=13, weight=600, color=C["vitela"], family=FONT_SANS)
        b.text(f, face, cx + 170, ry, size=13, weight=400, color=C["dark_muted"], family=FONT_SANS)
        b.text(f, sw, cx + 380, ry, size=13, weight=400, color=C["dark_muted"], family=FONT_MONO)
        b.text(f, col, cx + 540, ry, size=13, weight=600, color=C["coral"], family=FONT_MONO)
        ry += 40

    # Dark code block
    b.rect(f, cx, 542, cw, 134, fill=C["dark_chrome"], stroke=C["dark_hairline"], stroke_w=1, radius=8, name="Dark_CodeBlock")
    b.rect(f, cx + 18, 556, 48, 20, fill=C["dark_card"], radius=4, name="Dark_CodeLang")
    b.text(f, "JSON", cx + 26, 560, size=10, weight=700, color=C["oro"], family=FONT_MONO)
    b.text(f, '{ "theme": "tinta-dark", "measurePx": 680,', cx + 20, 590, size=13, weight=400, color=C["vitela"], family=FONT_MONO, width=cw - 40)
    b.text(f, '  "headingFont": "Ibarra Real Nova",', cx + 20, 616, size=13, weight=400, color=C["coral"], family=FONT_MONO, width=cw - 40)
    b.text(f, '  "bodyFont": "Source Sans 3" }', cx + 20, 642, size=13, weight=400, color=C["code_mint"], family=FONT_MONO, width=cw - 40)

    # Dark callout
    b.rect(f, cx, 702, cw, 100, fill=C["dark_card"], stroke=C["dark_hairline"], stroke_w=1, radius=6, name="Dark_Callout")
    b.rect(f, cx, 702, 4, 100, fill=C["oro"], name="Dark_CalloutBar")
    b.text(f, "NIGHT READING NOTE", cx + 20, 718, size=11, weight=700, color=C["oro"], family=FONT_MONO, letter_spacing="4%")
    b.text(
        f,
        "Warm dark ink preserves the paper warmth of Vitela without blue-light fatigue.",
        cx + 20,
        744,
        size=14,
        weight=400,
        color=C["vitela"],
        family=FONT_SANS,
        width=cw - 40,
    )


def build_frame_3_split(b):
    f = b.frame("03_Split_Editor_Preview", 3120, 0, 1440, 900, C["vitela"])
    build_top_bar(
        b,
        f,
        dark=False,
        active_mode="Split",
        tabs=[("alcala-guide.md", True), ("changelog.md", False)],
    )

    # Collapsed 56px left icon rail
    b.rect(f, 0, 49, 56, 823, fill=C["vitela_sidebar"], name="CollapsedRail")
    b.rect(f, 56, 49, 1, 823, fill=C["vitela_hairline"], name="CollapsedRail_Rule")
    b.image(f, MARK_LIGHT, 15, 68, 25, 20, name="Rail_Mark")
    for idx, (lbl, active) in enumerate([("F", True), ("S", False), ("O", False), ("B", False)]):
        ry = 114 + idx * 44
        bg = C["vitela_elevated"] if active else C["vitela_sidebar"]
        fg = C["rubrica"] if active else C["sepia"]
        b.rect(f, 12, ry, 32, 32, fill=bg, stroke=C["vitela_hairline"] if active else None, stroke_w=1, radius=6, name=f"RailBtn_{lbl}")
        b.text(f, lbl, 24, ry + 8, size=12, weight=700, color=fg, family=FONT_MONO)

    # Left raw Markdown pane (x: 57..748)
    lx = 57
    lw = 691
    b.rect(f, lx, 49, lw, 823, fill=C["vitela_editor"], name="RawPane")
    b.rect(f, lx, 49, 48, 823, fill=C["vitela_chrome"], name="Gutter")
    b.text(f, "RAW MARKDOWN", lx + 64, 66, size=10, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="6%")
    b.line(f, lx, 90, lw, C["vitela_hairline"], weight=1, name="RawPane_Rule")

    raw_lines = [
        ("01", "# Alcalá Release Checklist", C["rubrica"], 700),
        ("02", "", C["sepia"], 400),
        ("03", "A small mark, a clear page.", C["tinta"], 400),
        ("04", "", C["sepia"], 400),
        ("05", "## Pre-Flight Checks", C["rubrica"], 700),
        ("06", "- [x] Verify Vitela #F1E6CC ground", C["tinta"], 400),
        ("07", "- [x] Cap reading measure at 680 px", C["tinta"], 400),
        ("08", "- [ ] Test 32 px minimum mark size", C["sepia"], 400),
        ("09", "", C["sepia"], 400),
        ("10", "> Plain, patient and brief.", C["sepia"], 400),
        ("11", "", C["sepia"], 400),
        ("12", "| Token | Hex | Role |", C["oro"], 700),
        ("13", "| :--- | :--- | :--- |", C["sepia"], 400),
        ("14", "| Vitela | #F1E6CC | Paper canvas |", C["tinta"], 400),
        ("15", "| Tinta | #2B2118 | Primary ink |", C["tinta"], 400),
        ("16", "| Rúbrica | #A32D1C | Accent mark |", C["tinta"], 400),
    ]
    ly = 110
    for num, code, col, wt in raw_lines:
        b.text(f, num, lx + 14, ly, size=12, weight=400, color=C["sepia"], family=FONT_MONO)
        if num == "14":
            b.rect(f, lx + 48, ly - 4, lw - 48, 24, fill=C["vitela_elevated"], name="ActiveLine_Highlight")
        if code:
            b.text(f, code, lx + 64, ly, size=13, weight=wt, color=col, family=FONT_MONO, width=lw - 84)
        ly += 28

    # Center split divider + grip pill
    b.rect(f, 747, 49, 2, 823, fill=C["vitela_hairline"], name="SplitDivider")
    b.rect(f, 742, 430, 12, 56, fill=C["vitela_chrome"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="SplitGrip")

    # Right live rendered preview pane (x: 749..1440)
    rx = 788
    rw = 612
    b.text(f, "LIVE PREVIEW", rx, 66, size=10, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="6%")
    b.line(f, 749, 90, 691, C["vitela_hairline"], weight=1, name="PreviewPane_Rule")

    b.text(f, "Alcalá Release Checklist", rx, 114, size=28, weight=700, color=C["tinta"], family=FONT_SERIF, width=rw)
    b.line(f, rx, 156, rw, C["rubrica"], weight=2, name="Preview_H1Rule")
    b.text(f, "A small mark, a clear page.", rx, 174, size=15, weight=400, color=C["tinta"], family=FONT_SANS, width=rw)

    b.text(f, "Pre-Flight Checks", rx, 224, size=20, weight=700, color=C["rubrica"], family=FONT_SERIF, width=rw)
    checks = [
        ("Verify Vitela #F1E6CC ground", True),
        ("Cap reading measure at 680 px", True),
        ("Test 32 px minimum mark size", False),
    ]
    cy = 264
    for label, done in checks:
        box_fill = C["rubrica"] if done else C["vitela_elevated"]
        b.rect(f, rx, cy + 2, 16, 16, fill=box_fill, stroke=C["rubrica"] if done else C["sepia"], stroke_w=1, radius=3, name=f"Chk_{cy}")
        if done:
            b.text(f, "v", rx + 4, cy + 1, size=11, weight=700, color=C["vitela"], family=FONT_MONO)
        b.text(f, label, rx + 28, cy, size=14, weight=400, color=C["tinta"] if done else C["sepia"], family=FONT_SANS, width=rw - 30)
        cy += 34

    # Preview blockquote
    b.rect(f, rx, 386, 4, 34, fill=C["rubrica"], name="Preview_QuoteBar")
    b.text(f, "\"Plain, patient and brief.\"", rx + 18, 392, size=15, weight=400, color=C["sepia"], family=FONT_SERIF, italic=True)

    # Preview mini table
    b.rect(f, rx, 448, rw, 154, fill=C["vitela_elevated"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Preview_Table")
    b.rect(f, rx, 448, rw, 34, fill=C["vitela_chrome"], name="Preview_TableHead")
    b.text(f, "TOKEN", rx + 16, 458, size=11, weight=700, color=C["tinta"], family=FONT_MONO)
    b.text(f, "HEX", rx + 180, 458, size=11, weight=700, color=C["tinta"], family=FONT_MONO)
    b.text(f, "ROLE", rx + 340, 458, size=11, weight=700, color=C["tinta"], family=FONT_MONO)
    for idx, (tok, hx, role) in enumerate([
        ("Vitela", "#F1E6CC", "Paper canvas"),
        ("Tinta", "#2B2118", "Primary ink"),
        ("Rúbrica", "#A32D1C", "Accent mark"),
    ]):
        ty = 494 + idx * 36
        if idx > 0:
            b.line(f, rx + 16, ty - 8, rw - 32, C["vitela_hairline"], weight=1, name=f"PrevRow_{idx}")
        b.text(f, tok, rx + 16, ty, size=13, weight=600, color=C["tinta"], family=FONT_SANS)
        b.text(f, hx, rx + 180, ty, size=13, weight=600, color=C["rubrica"], family=FONT_MONO)
        b.text(f, role, rx + 340, ty, size=13, weight=400, color=C["sepia"], family=FONT_SANS)

    # Bottom 28px status bar
    b.rect(f, 0, 872, 1440, 28, fill=C["vitela_chrome"], name="StatusBar")
    b.line(f, 0, 872, 1440, C["vitela_hairline"], weight=1, name="StatusBar_TopRule")
    b.text(f, "Ln 14, Col 28   ·   UTF-8   ·   Markdown (GFM)   ·   Sync Scroll: On", 20, 879, size=11, weight=500, color=C["sepia"], family=FONT_MONO)
    b.text(f, "382 words  ·  alcala-guide.md", 1230, 879, size=11, weight=500, color=C["sepia"], family=FONT_MONO)


def build_frame_4_home_palette(b):
    f = b.frame("04_Library_Home_CommandPalette", 4680, 0, 1440, 900, C["vitela"])
    build_top_bar(b, f, dark=False, active_mode="Read", tabs=[("Home", True), ("alcala-guide.md", False)])

    # Background Home/Library view
    hx = 160
    hw = 1120
    b.image(f, LOGO_LIGHT, hx, 88, 160, 46, name="Home_Logo")
    b.text(f, "Good evening.", hx, 152, size=32, weight=700, color=C["tinta"], family=FONT_SERIF)
    b.text(f, "A small mark, a clear page. Pick up where you left off.", hx, 198, size=15, weight=400, color=C["sepia"], family=FONT_SANS)

    b.text(f, "RECENT DOCUMENTS", hx, 248, size=11, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="6%")

    cards = [
        ("alcala-guide.md", "docs/", "6 min read  ·  Today", "The Puerta de Alcalá is a Madrid gate that carries an inscription..."),
        ("typography.md", "docs/", "4 min read  ·  Yesterday", "Ibarra Real Nova for headings, Source Sans 3 for body prose..."),
        ("README.md", "root", "3 min read  ·  Dec 22", "Plain, patient and brief Markdown reader for quiet study..."),
        ("glossary.md", "notes/", "5 min read  ·  Dec 20", "Scribes add glosses to explain Spanish monastery texts..."),
        ("shortcuts.md", "docs/", "2 min read  ·  Dec 18", "Ctrl+K command palette, split view toggle, outline rail..."),
        ("changelog.md", "notes/", "4 min read  ·  Dec 15", "v0.9.4 adds Tinta dark ground and 680 px editorial measure..."),
    ]
    for idx, (title, folder, meta, excerpt) in enumerate(cards):
        col = idx % 3
        row = idx // 3
        cx = hx + col * 380
        cy = 278 + row * 192
        b.rect(f, cx, cy, 356, 168, fill=C["vitela_elevated"], stroke=C["vitela_hairline"], stroke_w=1, radius=8, name=f"HomeCard_{idx}")
        b.rect(f, cx, cy, 356, 4, fill=C["rubrica"] if idx == 0 else C["oro"], name=f"HomeCard_Bar_{idx}")
        b.text(f, folder, cx + 20, cy + 20, size=10, weight=700, color=C["rubrica"], family=FONT_MONO)
        b.text(f, title, cx + 20, cy + 40, size=18, weight=700, color=C["tinta"], family=FONT_SERIF)
        b.text(f, excerpt, cx + 20, cy + 72, size=13, weight=400, color=C["sepia"], family=FONT_SANS, width=316)
        b.text(f, meta, cx + 20, cy + 134, size=11, weight=500, color=C["sepia"], family=FONT_MONO)

    # Pinned Vaults strip
    b.text(f, "PINNED VAULTS", hx, 682, size=11, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="6%")
    for idx, (vname, vcount) in enumerate([("mdreada-docs", "14 files"), ("monastery-notes", "28 files"), ("reading-list", "9 files")]):
        vx = hx + idx * 240
        b.rect(f, vx, 710, 220, 56, fill=C["vitela_chrome"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name=f"Vault_{idx}")
        b.text(f, vname, vx + 16, 720, size=13, weight=700, color=C["tinta"], family=FONT_MONO)
        b.text(f, vcount, vx + 16, 742, size=11, weight=400, color=C["sepia"], family=FONT_SANS)

    # Dim scrim over background
    b.rect(f, 0, 0, 1440, 900, fill=C["tinta"], opacity=0.38, name="Modal_Scrim")

    # Centered Command Palette Modal (580 x 410) with deterministic offset shadow
    mx = 430
    my = 225
    mw = 580
    mh = 410
    b.shadow_card(f, mx, my, mw, mh, fill=C["vitela_elevated"], stroke=C["tinta"], stroke_w=2, radius=8, offset=6, shadow_color=C["tinta"], name="CommandPalette")

    # Search input row
    b.rect(f, mx + 16, my + 16, mw - 32, 46, fill=C["vitela"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Palette_Input")
    b.text(f, ">", mx + 32, my + 28, size=15, weight=700, color=C["rubrica"], family=FONT_MONO)
    b.text(f, "alcala", mx + 54, my + 28, size=15, weight=600, color=C["tinta"], family=FONT_SANS)
    b.rect(f, mx + mw - 72, my + 25, 42, 26, fill=C["vitela_chrome"], stroke=C["vitela_hairline"], stroke_w=1, radius=4, name="Palette_Esc")
    b.text(f, "ESC", mx + mw - 62, my + 31, size=10, weight=700, color=C["sepia"], family=FONT_MONO)

    # Grouped Results: DOCUMENTS
    b.text(f, "DOCUMENTS", mx + 22, my + 80, size=10, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="6%")

    # Active highlighted row
    b.rect(f, mx + 14, my + 102, mw - 28, 44, fill=C["vitela_chrome"], radius=6, name="Palette_ActiveRow")
    b.rect(f, mx + 14, my + 102, 4, 44, fill=C["rubrica"], name="Palette_ActiveBar")
    b.text(f, "alcala-guide.md", mx + 30, my + 110, size=14, weight=700, color=C["tinta"], family=FONT_MONO)
    b.text(f, "docs/alcala-guide.md", mx + 30, my + 128, size=11, weight=400, color=C["sepia"], family=FONT_SANS)
    b.text(f, "Enter", mx + mw - 64, my + 117, size=11, weight=700, color=C["rubrica"], family=FONT_MONO)

    b.text(f, "Alcalá Brand Notes", mx + 30, my + 162, size=14, weight=600, color=C["tinta"], family=FONT_SANS)
    b.text(f, "notes/glossary.md", mx + 30, my + 180, size=11, weight=400, color=C["sepia"], family=FONT_SANS)

    b.line(f, mx + 20, my + 214, mw - 40, C["vitela_hairline"], weight=1, name="Palette_Divider")
    b.text(f, "COMMANDS", mx + 22, my + 228, size=10, weight=700, color=C["sepia"], family=FONT_MONO, letter_spacing="6%")

    cmds = [
        ("Toggle Split Editor & Preview", "Ctrl+\\"),
        ("Switch to Tinta Dark Ground", "Ctrl+Shift+D"),
        ("Export Current Page as PDF", "Ctrl+E"),
    ]
    cy = my + 252
    for label, shortcut in cmds:
        b.text(f, label, mx + 30, cy, size=13, weight=500, color=C["tinta"], family=FONT_SANS)
        b.rect(f, mx + mw - 118, cy - 2, 92, 24, fill=C["vitela"], stroke=C["vitela_hairline"], stroke_w=1, radius=4, name=f"CmdKbd_{cy}")
        b.text(f, shortcut, mx + mw - 110, cy + 3, size=10, weight=700, color=C["sepia"], family=FONT_MONO)
        cy += 38

    # Modal footer
    b.line(f, mx, my + mh - 36, mw, C["vitela_hairline"], weight=1, name="Palette_FooterRule")
    b.text(f, "Up / Down to navigate   ·   Enter to open   ·   Tab for vault filter", mx + 22, my + mh - 24, size=11, weight=400, color=C["sepia"], family=FONT_SANS)


def build_frame_5_ui_kit(b):
    f = b.frame("05_Alcala_UI_Kit", 6240, 0, 1440, 900, C["vitela"])

    # Header
    b.image(f, APP_ICON, 56, 42, 56, 56, name="Kit_AppIcon")
    b.image(f, LOGO_LIGHT, 130, 48, 160, 46, name="Kit_Logo")
    b.text(f, "Alcalá UI Design System", 320, 44, size=28, weight=700, color=C["tinta"], family=FONT_SERIF)
    b.text(f, "A small mark, a clear page.  ·  Color tokens, typography scale, and Light/Dark UI primitives.", 320, 80, size=14, weight=400, color=C["sepia"], family=FONT_SANS)
    b.line(f, 56, 118, 1328, C["rubrica"], weight=2, name="Kit_HeaderRule")

    # Section 1: 7 Brand Color Tokens
    b.text(f, "01 · COLOR TOKENS", 56, 140, size=11, weight=700, color=C["rubrica"], family=FONT_MONO, letter_spacing="6%")
    swatches = [
        ("Vitela", "#F1E6CC", "Light paper canvas", C["tinta"]),
        ("Tinta", "#2B2118", "Primary ink & code", C["vitela"]),
        ("Rúbrica", "#A32D1C", "Crimson accent", C["vitela"]),
        ("Oro", "#D9A93F", "Gold gloss & tags", C["tinta"]),
        ("Coral", "#E8705A", "Dark mode accent", C["dark_chrome"]),
        ("Sepia", "#6B5A45", "Muted metadata", C["vitela"]),
        ("Dark Ground", "#1F1812", "Night reading ground", C["vitela"]),
    ]
    for idx, (name, hx, role, label_c) in enumerate(swatches):
        sx = 56 + idx * 192
        b.rect(f, sx, 166, 176, 122, fill=C["vitela_elevated"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name=f"SwatchCard_{name}")
        b.rect(f, sx + 8, 174, 160, 60, fill=hx, stroke=C["vitela_hairline"] if hx == "#F1E6CC" else None, stroke_w=1, radius=4, name=f"Swatch_{name}")
        b.text(f, name, sx + 12, 242, size=13, weight=700, color=C["tinta"], family=FONT_SANS)
        b.text(f, hx, sx + 12, 260, size=11, weight=700, color=C["rubrica"], family=FONT_MONO)
        b.text(f, role, sx + 12, 274, size=10, weight=400, color=C["sepia"], family=FONT_SANS)

    # Section 2: Typography Scale (Left Column)
    b.text(f, "02 · TYPOGRAPHY SCALE (IBARRA REAL NOVA / SOURCE SANS 3)", 56, 316, size=11, weight=700, color=C["rubrica"], family=FONT_MONO, letter_spacing="6%")
    b.rect(f, 56, 342, 640, 266, fill=C["vitela_elevated"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Type_Card")
    b.text(f, "H1 · Display Heading (34 px Bold)", 78, 362, size=28, weight=700, color=C["tinta"], family=FONT_SERIF)
    b.text(f, "H2 · Rubricated Section (22 px Bold)", 78, 412, size=20, weight=700, color=C["rubrica"], family=FONT_SERIF)
    b.text(f, "Body · Plain, patient and brief prose at 15 px regular.", 78, 452, size=15, weight=400, color=C["tinta"], family=FONT_SANS)
    b.text(f, "Quote · \"Like monastery glosses beside the main text.\"", 78, 488, size=15, weight=400, color=C["sepia"], family=FONT_SERIF, italic=True)
    b.text(f, "Mono · mdreada open alcala-guide.md --measure 680px", 78, 526, size=13, weight=400, color=C["rubrica"], family=FONT_MONO)
    b.text(f, "Render note: Georgia & Segoe UI used as installed system equivalents.", 78, 574, size=11, weight=400, color=C["sepia"], family=FONT_SANS)

    # Section 3: Light UI Components (Right Column)
    b.text(f, "03 · LIGHT UI PRIMITIVES", 724, 316, size=11, weight=700, color=C["rubrica"], family=FONT_MONO, letter_spacing="6%")
    b.rect(f, 724, 342, 660, 266, fill=C["vitela_elevated"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="LightComp_Card")

    # Primary & Secondary buttons
    b.rect(f, 748, 366, 148, 36, fill=C["rubrica"], radius=6, name="Btn_Primary")
    b.text(f, "Open Document", 772, 376, size=13, weight=700, color=C["vitela"], family=FONT_SANS)

    b.rect(f, 912, 366, 136, 36, fill=C["vitela"], stroke=C["tinta"], stroke_w=1, radius=6, name="Btn_Secondary")
    b.text(f, "Export PDF", 944, 376, size=13, weight=600, color=C["tinta"], family=FONT_SANS)

    b.rect(f, 1064, 366, 174, 36, fill=C["vitela_chrome"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Kit_Seg")
    b.rect(f, 1068, 370, 56, 28, fill=C["rubrica"], radius=4, name="Kit_SegActive")
    b.text(f, "Read", 1082, 377, size=11, weight=700, color=C["vitela"], family=FONT_SANS)
    b.text(f, "Split", 1138, 377, size=11, weight=600, color=C["sepia"], family=FONT_SANS)
    b.text(f, "Raw", 1196, 377, size=11, weight=600, color=C["sepia"], family=FONT_SANS)

    # Search input + Keycaps
    b.rect(f, 748, 422, 340, 38, fill=C["vitela"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Kit_SearchInput")
    b.text(f, "Search vault documents...", 764, 433, size=13, weight=400, color=C["sepia"], family=FONT_SANS)
    b.rect(f, 1034, 429, 44, 24, fill=C["vitela_chrome"], stroke=C["vitela_hairline"], stroke_w=1, radius=4, name="Kit_Keycap")
    b.text(f, "Ctrl+K", 1039, 435, size=10, weight=700, color=C["tinta"], family=FONT_MONO)

    # Gloss callout chip
    b.rect(f, 748, 480, 612, 104, fill=C["vitela"], stroke=C["vitela_hairline"], stroke_w=1, radius=6, name="Kit_Gloss")
    b.rect(f, 748, 480, 4, 104, fill=C["oro"], name="Kit_GlossBar")
    b.text(f, "CALLOUT / MARGINAL GLOSS", 768, 496, size=10, weight=700, color=C["rubrica"], family=FONT_MONO)
    b.text(f, "Used for scribe notes, warnings, and reading references without breaking prose flow.", 768, 520, size=13, weight=400, color=C["tinta"], family=FONT_SANS, width=570)

    # Section 4: Dark Mode & Logo Lockup Strip (Bottom)
    b.text(f, "04 · DARK GROUND & LOCKUP VARIANTS", 56, 634, size=11, weight=700, color=C["rubrica"], family=FONT_MONO, letter_spacing="6%")
    b.rect(f, 56, 660, 1328, 196, fill=C["dark_ground"], stroke=C["dark_hairline"], stroke_w=1, radius=8, name="Dark_Showcase")

    b.image(f, LOGO_DARK, 88, 692, 160, 46, name="Dark_LogoLockup")
    b.text(f, "Minimum mark size: 32 px · Keep 1 side doorway clear space", 88, 760, size=12, weight=400, color=C["dark_muted"], family=FONT_SANS)
    b.image(f, MARK_MONO_WHITE, 88, 792, 40, 32, name="Dark_MonoMark")
    b.text(f, "Mono White Mark", 140, 800, size=12, weight=600, color=C["vitela"], family=FONT_MONO)

    # Dark button & badge
    b.rect(f, 520, 692, 148, 36, fill=C["coral"], radius=6, name="Dark_BtnPrimary")
    b.text(f, "Open Document", 544, 702, size=13, weight=700, color=C["dark_chrome"], family=FONT_SANS)

    b.rect(f, 684, 692, 136, 36, fill=C["dark_card"], stroke=C["dark_hairline"], stroke_w=1, radius=6, name="Dark_BtnSec")
    b.text(f, "Export PDF", 716, 702, size=13, weight=600, color=C["vitela"], family=FONT_SANS)

    # Dark code card
    b.rect(f, 520, 748, 832, 84, fill=C["dark_chrome"], stroke=C["dark_hairline"], stroke_w=1, radius=6, name="Dark_KitCode")
    b.text(f, "THEME: TINTA DARK (#1F1812)", 540, 764, size=10, weight=700, color=C["oro"], family=FONT_MONO)
    b.text(f, "$ mdreada --theme tinta-dark --accent coral --measure 680", 540, 790, size=13, weight=400, color=C["vitela"], family=FONT_MONO)


def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    b = FigCraftBuilder()
    build_frame_1_light(b)
    build_frame_2_dark(b)
    build_frame_3_split(b)
    build_frame_4_home_palette(b)
    build_frame_5_ui_kit(b)

    script_path = os.path.join(BASE_DIR, "_figcraft_commands.json")
    with open(script_path, "w", encoding="utf-8") as fp:
        json.dump(b.commands, fp, indent=2)

    print(f"Prepared {len(b.commands)} FigCraft commands (next_id={b.next_id}).")

    # 1. Run headless build
    subprocess.run([CLI_PATH, "run", script_path, "--out", OUT_FIGCRAFT], check=True)
    os.remove(script_path)

    # 2. Inspect info JSON
    info_res = subprocess.run([CLI_PATH, "info", OUT_FIGCRAFT, "--json"], check=True, capture_output=True, text=True)
    print("INFO_JSON:", info_res.stdout.strip())

    # 3. Export 2x PNGs per frame, full canvas PNG, SVG, and PDF
    subprocess.run([CLI_PATH, "export", OUT_FIGCRAFT, "-o", EXPORTS_DIR, "--format", "png", "--scale", "2"], check=True)
    subprocess.run([CLI_PATH, "render", OUT_FIGCRAFT, "-o", os.path.join(EXPORTS_DIR, "mdreada-ui-canvas.png"), "--scale", "1"], check=True)
    subprocess.run([CLI_PATH, "export", OUT_FIGCRAFT, "-o", os.path.join(EXPORTS_DIR, "mdreada-ui.svg"), "--format", "svg"], check=True)
    subprocess.run([CLI_PATH, "export", OUT_FIGCRAFT, "-o", os.path.join(EXPORTS_DIR, "mdreada-ui.pdf"), "--format", "pdf"], check=True)
    print("All exports completed.")


if __name__ == "__main__":
    main()
