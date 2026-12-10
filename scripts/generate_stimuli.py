#!/usr/bin/env python3
"""Generate MERIT test stimuli: Stroop (2/4-color), DPX, PVT, visual and
auditory oddball, go/no-go (+ rare-left-response variant), and the flanker
manifest.

Matches the flanker_stim conventions: 500x300 RGB PNG, black background;
instruction screens are 1024x1024, black text on white.
Each task folder gets a stimuli.csv manifest in the format the MERIT authoring
server's read_stimulus_table tool reads: name, url, role, correct, condition,
audio and text, followed by task-specific columns that the tool ignores.
File names are lower case with underscores, so they are valid stimulus names
and appear unchanged in MERIT's output data.

Usage:  python scripts/generate_stimuli.py      (requires Pillow)
"""
import csv
import itertools
import math
import random
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 500, 300
BG = (0, 0, 0)
WHITE = (255, 255, 255)

FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

# Moderately desaturated inks, roughly luminance-balanced on black so no
# color pops out (pure #0000FF blue is nearly invisible on black).
INKS = {
    "red": (230, 70, 70),
    "blue": (80, 130, 255),
    "green": (70, 190, 90),
    "yellow": (230, 210, 70),
}
NEUTRAL_STRING = "XXXX"


def font(size):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    raise SystemExit("No bold TrueType font found; edit FONT_CANDIDATES.")


def canvas():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def centered_text(text, color, size=96):
    img, d = canvas()
    d.text((W / 2, H / 2), text, fill=color, font=font(size), anchor="mm")
    return img


def fixation(color=WHITE):
    # Same geometry as flanker_stim/simple_fix.png: 72px arms, 14px thick.
    img, d = canvas()
    cx, cy, arm, t = W // 2, H // 2, 36, 7
    d.rectangle([cx - arm, cy - t, cx + arm, cy + t], fill=color)
    d.rectangle([cx - t, cy - arm, cx + t, cy + arm], fill=color)
    return img


# Where the files are served from once pushed. MERIT loads stimuli by URL.
BASE_URL = "https://raw.githubusercontent.com/none2serious/MERIT_Stimuli/main/"
MANIFEST_COLUMNS = ["name", "url", "role", "correct", "condition", "audio",
                    "text"]
# An instructions row needs text. The image carries the instructions.
INSTRUCTIONS_TEXT = "Tap to begin."
# MERIT cannot score "no response" as correct. Rows that need it say so with
# this word, and read_stimulus_table reports them instead of building them.
NO_RESPONSE = "none"


def button(value):
    """Button names are written in capitals; NO_RESPONSE is not a button."""
    return value if value in ("", NO_RESPONSE) else value.upper()


def url(folder, file):
    return f"{BASE_URL}{folder}/{file}"


def row(folder, file, role, correct="", condition="", audio="", name=None,
        **extra):
    """One manifest row. `audio` is a file name in the same folder."""
    return dict(name=name or Path(file).stem, url=url(folder, file), role=role,
                correct=button(correct), condition=condition,
                audio=url(folder, audio) if audio else "",
                text=INSTRUCTIONS_TEXT if role == "instructions" else "",
                **{k: button(v) if k.startswith("classic_") else v
                   for k, v in extra.items()})


def write_manifest(folder, rows):
    extra = [k for r in rows for k in r if k not in MANIFEST_COLUMNS]
    fields = MANIFEST_COLUMNS + list(dict.fromkeys(extra))
    with open(folder / "stimuli.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, restval="",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# --------------------------------------------------------------------- Stroop
def make_stroop(folder_name, colors, buttons=None):
    """buttons maps ink colour to button; by default the button is the colour."""
    out = ROOT / folder_name
    out.mkdir(exist_ok=True)
    rows = []
    for word, ink in itertools.product(colors + ["neutral"], colors):
        text = NEUTRAL_STRING if word == "neutral" else word.upper()
        if word == "neutral":
            cond = "neutral"
        else:
            cond = "congruent" if word == ink else "incongruent"
        fname = f"{cond}_word_{word}_ink_{ink}.png"
        centered_text(text, INKS[ink]).save(out / fname)
        rows.append(row(folder_name, fname, "target",
                        correct=buttons[ink] if buttons else ink,
                        condition=cond, word=text, ink=ink))
    fixation().save(out / "fixation.png")
    rows.append(row(folder_name, "fixation.png", "fixation"))
    rows.append(row(folder_name, f"{folder_name}_instructions.png",
                    "instructions"))
    write_manifest(out, rows)
    return len(rows)


# ------------------------------------------------------------------------ DPX
# Each pattern = 6 dots on a 4x4 grid (16 cells). Similarity between patterns
# is the number of dots that must move to turn one into the other
# ("dots_moved" = half the symmetric difference of the occupied cells).
GRID, NDOTS = 4, 6
CELL, DOT_R = 46, 13
CUE_COLOR = (90, 160, 255)   # cues (A/B) in blue, probes (X/Y) in white
PROBE_COLOR = WHITE
SEED = 20261209
DPX_TARGET, DPX_NONTARGET = "RIGHT", "LEFT"   # buttons, as the instructions say


def dots_moved(a, b):
    return len(set(a) ^ set(b)) // 2


def draw_pattern(cells, color):
    img, d = canvas()
    x0 = W / 2 - (GRID - 1) * CELL / 2
    y0 = H / 2 - (GRID - 1) * CELL / 2
    for c in cells:
        r, k = divmod(c, GRID)
        x, y = x0 + k * CELL, y0 + r * CELL
        d.ellipse([x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R], fill=color)
    return img


def perturb(rng, base, n):
    """Move exactly n dots of base to empty cells."""
    base = set(base)
    removed = rng.sample(sorted(base), n)
    added = rng.sample(sorted(set(range(GRID * GRID)) - base), n)
    return frozenset((base - set(removed)) | set(added))


def make_dpx():
    rng = random.Random(SEED)
    out = ROOT / "dpx"
    out.mkdir(exist_ok=True)
    allcells = range(GRID * GRID)

    A = frozenset(rng.sample(allcells, NDOTS))
    # X must be clearly different from A so cue/probe roles never blur.
    while True:
        X = frozenset(rng.sample(allcells, NDOTS))
        if dots_moved(A, X) >= 4:
            break

    used = {A, X}

    # Y probes: graded similarity to X (2 each at 1, 2, 3 dots moved).
    # Low-distance Ys are the "hard" AY lures.
    Ys = []
    for dist in (1, 1, 2, 2, 3, 3):
        while True:
            y = perturb(rng, X, dist)
            if y not in used and dots_moved(y, A) >= 3:
                break
        used.add(y)
        Ys.append((y, dist))

    # B cues: dissimilar to A (>=3 dots moved) and distinct from everything.
    Bs = []
    while len(Bs) < 6:
        b = frozenset(rng.sample(allcells, NDOTS))
        if b in used or dots_moved(b, A) < 3 or dots_moved(b, X) < 3:
            continue
        used.add(b)
        Bs.append(b)

    rows = []

    def save(file, pattern, cells, color, uses):
        """uses: one (name, role, correct, condition) per manifest row."""
        draw_pattern(cells, color).save(out / file)
        for name, role, correct, condition in uses:
            rows.append(row("dpx", file, role, correct=correct,
                            condition=condition, name=name, pattern=pattern,
                            dots_moved_from_a=dots_moved(cells, A),
                            dots_moved_from_x=dots_moved(cells, X),
                            cells="-".join(map(str, sorted(cells)))))

    # The correct button for X depends on the cue before it, so the X image
    # is listed twice: once as the AX target and once as the BX nontarget.
    save("cue_a.png", "A", A, CUE_COLOR, [("cue_a", "cue", "", "a_cue")])
    for i, b in enumerate(Bs, 1):
        save(f"cue_b{i}.png", "B", b, CUE_COLOR,
             [(f"cue_b{i}", "cue", "", "b_cue")])
    save("probe_x.png", "X", X, PROBE_COLOR,
         [("probe_x_after_a", "target", DPX_TARGET, "ax_probe"),
          ("probe_x_after_b", "target", DPX_NONTARGET, "bx_probe")])
    for i, (y, dist) in enumerate(Ys, 1):
        save(f"probe_y{i}_d{dist}.png", "Y", y, PROBE_COLOR,
             [(f"probe_y{i}_d{dist}", "target", DPX_NONTARGET, "y_probe")])
    fixation().save(out / "fixation.png")
    rows.append(row("dpx", "fixation.png", "fixation"))
    rows.append(row("dpx", "dpx_instructions.png", "instructions"))
    write_manifest(out, rows)
    instructions(
        "Dot Pattern Task",
        ["In this task, you will see two dot patterns, one after the other. "
         "The first pattern is blue and the second is white. Wait for the "
         "white pattern before you respond.",
         "Press the Right button only when the blue pattern shown on the "
         "right below is followed by the white pattern next to it.",
         "Press the Left button for every other pair. Some patterns will "
         "look similar to the ones below, so look carefully. Respond as "
         "quickly and accurately as you can."],
        examples=[(centered_text("Any other pair", WHITE, 56), "Left",
                   "left"),
                  (draw_pattern(A, CUE_COLOR), "First this", "right"),
                  (draw_pattern(X, PROBE_COLOR), "then this: Right",
                   "right")],
    ).save(out / "dpx_instructions.png")

    # Trial-type lookup for the builder: which response each pairing needs.
    with open(out / "trial_types.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["trial_type", "cue_condition", "probe_condition",
                    "correct", "response_type", "typical_proportion"])
        w.writerow(["AX", "a_cue", "ax_probe", DPX_TARGET, "target", 0.6875])
        w.writerow(["AY", "a_cue", "y_probe", DPX_NONTARGET, "nontarget",
                    0.125])
        w.writerow(["BX", "b_cue", "bx_probe", DPX_NONTARGET, "nontarget",
                    0.125])
        w.writerow(["BY", "b_cue", "y_probe", DPX_NONTARGET, "nontarget",
                    0.0625])
    return len(rows)


# --------------------------------------------------------- instruction screens
IW = 1024
HN = "/System/Library/Fonts/HelveticaNeue.ttc"   # index 0 regular, 1 bold


def text_font(size, bold=False):
    if Path(HN).exists():
        return ImageFont.truetype(HN, size, index=1 if bold else 0)
    return font(size)


def wrap(d, text, f, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=f) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def instructions(title, paragraphs, examples=(), body_size=40):
    """examples: list of (500x300 stimulus image, caption[, side]).

    side is "left", "right" or "center". When any example has a side, the
    left-button examples sit against the left edge and the right-button ones
    against the right edge, so the layout matches the response buttons.
    Without sides, examples are centred in the order given.
    """
    examples = [e if len(e) == 3 else (e[0], e[1], None) for e in examples]
    sided = any(side for _, _, side in examples)
    img = Image.new("RGB", (IW, IW), WHITE)
    d = ImageDraw.Draw(img)
    margin = 40
    d.text((IW / 2, 30), title, fill=BG, font=text_font(84, True), anchor="mt")
    n = len(examples)
    gap = 20
    split = 60 if sided else 0   # extra space between left and right groups
    tw = min(300, (IW - 2 * margin - (n - 1) * gap - split) // n) if n else 0
    th = int(tw * H / W)
    reserve = th + 70 if n else 0
    # Shrink body text until paragraphs + example strip fit on the page.
    while True:
        f = text_font(body_size)
        lh = int(body_size * 1.32)
        need = sum(len(wrap(d, p, f, IW - 2 * margin)) * lh + lh // 2
                   for p in paragraphs)
        if 150 + need + reserve <= IW - 20 or body_size <= 24:
            break
        body_size -= 2
    y = 150
    for para in paragraphs:
        for line in wrap(d, para, f, IW - 2 * margin):
            d.text((margin, y), line, fill=BG, font=f)
            y += lh
        y += lh // 2
    if examples:
        y = max(y, IW - th - 80)
        cf = text_font(30, True)
        width = lambda k: k * tw + max(k - 1, 0) * gap
        if sided:
            groups = {side: [e for e in examples if e[2] == side]
                      for side in ("left", "center", "right")}
            starts = {"left": margin,
                      "center": (IW - width(len(groups["center"]))) / 2,
                      "right": IW - margin - width(len(groups["right"]))}
            placed = [(starts[side] + i * (tw + gap), stim, cap)
                      for side, grp in groups.items()
                      for i, (stim, cap, _) in enumerate(grp)]
        else:
            x0 = (IW - width(n)) / 2
            placed = [(x0 + i * (tw + gap), stim, cap)
                      for i, (stim, cap, _) in enumerate(examples)]
        for x, stim, cap in placed:
            img.paste(stim.resize((tw, th), Image.LANCZOS), (int(x), y))
            d.text((x + tw / 2, y + th + 12), cap, fill=BG, font=cf, anchor="mt")
    return img


# --------------------------------------------------------- flanker manifest
def make_flanker_manifest():
    out = ROOT / "flanker_stim"
    rows = []
    for target in ("left", "right"):
        for cond in ("congruent", "incongruent"):
            flank = target if cond == "congruent" else \
                ("right" if target == "left" else "left")
            rows.append(row("flanker_stim", f"{target}_{cond}.png", "target",
                            correct=target, condition=cond,
                            target_direction=target, flanker_direction=flank))
    rows.append(row("flanker_stim", "simple_fix.png", "fixation"))
    rows.append(row("flanker_stim", "complex_fix.png", "fixation"))
    rows.append(row("flanker_stim", "flanker_instructions.png",
                    "instructions"))
    write_manifest(out, rows)
    return len(rows)


# --------------------------------------------------------- Stroop instructions
def stroop_instructions():
    ex = lambda w, ink: centered_text(w, INKS[ink])
    instructions(
        "Color Task (Stroop)",
        ["In this task, you will see the words RED or BLUE on the screen. "
         "Each word will be printed in red ink or blue ink. Your job is to "
         "ignore what the word says and respond to the color of the ink.",
         "Press the Left button if the ink is red, and the Right button if "
         "the ink is blue. Sometimes you will see XXXX instead of a word; "
         "respond to its ink color in the same way.",
         "Sometimes the word and the ink will not match. For example, if you "
         "see the word BLUE printed in red ink, the correct button is Left, "
         "because the ink is red. Respond as quickly and accurately as you "
         "can."],
        examples=[(ex("RED", "red"), "Left", "left"),
                  (ex("BLUE", "red"), "Left", "left"),
                  (ex("RED", "blue"), "Right", "right"),
                  (ex("BLUE", "blue"), "Right", "right")],
    ).save(ROOT / "stroop_2color" / "stroop_2color_instructions.png")

    instructions(
        "Color Task (Stroop)",
        ["In this task, you will see the words RED, BLUE, GREEN, or YELLOW. "
         "Each word will be printed in red, blue, green, or yellow ink. Your "
         "job is to ignore what the word says and respond to the color of "
         "the ink.",
         "Press the button that matches the ink color. Sometimes you will "
         "see XXXX instead of a word; respond to its ink color in the same "
         "way.",
         "Sometimes the word and the ink will not match. For example, if you "
         "see the word GREEN printed in yellow ink, press the yellow button, "
         "because the ink is yellow. Respond as quickly and accurately as "
         "you can."],
        examples=[(ex("GREEN", "yellow"), "Yellow"),
                  (ex("RED", "blue"), "Blue"),
                  (ex("XXXX", "green"), "Green")],
    ).save(ROOT / "stroop_4color" / "stroop_4color_instructions.png")


# ------------------------------------------------------------------------ PVT
GO_GREEN = (40, 210, 80)


def dot(color, r=45):
    img, d = canvas()
    d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=color)
    return img


def make_pvt():
    out = ROOT / "pvt"
    out.mkdir(exist_ok=True)
    dot(GO_GREEN).save(out / "go_dot.png")
    canvas()[0].save(out / "blank.png")
    fixation().save(out / "fixation.png")
    centered_text("Too soon!", WHITE, 72).save(out / "feedback_too_soon.png")
    instructions(
        "Reaction Time Task",
        ["In this task, you will look at a dark screen. At random times, a "
         "green dot will appear in the center of the screen.",
         "As soon as you see the green dot, press the button as fast as you "
         "can. Some waits will be short and some will be long, so stay "
         "alert the whole time.",
         "Do not press the button before the dot appears. If you press too "
         "early, you will see the message “Too soon!”"],
        examples=[(fixation(), "Wait…"), (dot(GO_GREEN), "Press!")],
    ).save(out / "pvt_instructions.png")
    # blank.png and feedback_too_soon.png have no role the reader knows, so
    # they are not listed.
    write_manifest(out, [
        row("pvt", "go_dot.png", "target", correct="press", condition="go"),
        row("pvt", "fixation.png", "fixation"),
        row("pvt", "pvt_instructions.png", "instructions"),
    ])
    return 1


# ------------------------------------------------------------ visual oddball
ODD_BLUE = (80, 130, 255)


def shape(kind, color, size=110):
    img, d = canvas()
    cx, cy, h = W / 2, H / 2, size / 2
    if kind == "circle":
        d.ellipse([cx - h, cy - h, cx + h, cy + h], fill=color)
    elif kind == "square":
        s = h * 0.886  # same area as the circle
        d.rectangle([cx - s, cy - s, cx + s, cy + s], fill=color)
    elif kind == "triangle":
        d.polygon([(cx, cy - h), (cx + h, cy + h * 0.8),
                   (cx - h, cy + h * 0.8)], fill=color)
    elif kind == "diamond":
        d.polygon([(cx, cy - h), (cx + h, cy), (cx, cy + h), (cx - h, cy)],
                  fill=color)
    elif kind in ("star", "star4"):
        pts = []
        n = 5 if kind == "star" else 4
        for i in range(n * 2):
            r = h if i % 2 == 0 else h * (0.42 if kind == "star" else 0.3)
            a = -math.pi / 2 + i * math.pi / n
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=color)
    return img


def make_visual_oddball():
    out = ROOT / "oddball_visual"
    out.mkdir(exist_ok=True)
    rows = []
    # `correct` is the two-button variant, which MERIT can score: Right for
    # the frequent standard (and novels), Left for the rare target. The
    # press-only answer is in `classic_oddball`, for when MERIT can score it.
    shape("circle", ODD_BLUE).save(out / "standard.png")
    rows.append(row("oddball_visual", "standard.png", "target",
                    correct="right", condition="standard",
                    p_2stim=0.8, p_3stim=0.8, classic_oddball=NO_RESPONSE))
    shape("square", ODD_BLUE).save(out / "target.png")
    rows.append(row("oddball_visual", "target.png", "target",
                    correct="left", condition="target",
                    p_2stim=0.2, p_3stim=0.1, classic_oddball="press"))
    novels = [("triangle", (230, 70, 70)), ("star", (230, 210, 70)),
              ("diamond", (70, 190, 90)), ("star4", (200, 110, 230))]
    for i, (k, c) in enumerate(novels, 1):
        fn = f"novel{i}_{k}.png"
        shape(k, c).save(out / fn)
        rows.append(row("oddball_visual", fn, "target", correct="right",
                        condition="novel", p_2stim=0,
                        p_3stim=round(0.1 / len(novels), 3),
                        classic_oddball=NO_RESPONSE))
    fixation().save(out / "fixation.png")
    rows.append(row("oddball_visual", "fixation.png", "fixation"))
    rows.append(row("oddball_visual",
                    "oddball_visual_two_button_instructions.png",
                    "instructions"))
    rows.append(row("oddball_visual", "oddball_visual_instructions.png",
                    "instructions"))
    write_manifest(out, rows)
    instructions(
        "Shape Task",
        ["In this task, you will see a series of shapes, one at a time, in "
         "the center of the screen. Most of them will be blue circles.",
         "Every so often, a blue square will appear instead. Press the "
         "button as quickly as you can whenever you see the blue square.",
         "Do not press the button for the blue circle or for any other "
         "shape. Keep your eyes on the center of the screen."],
        examples=[(shape("circle", ODD_BLUE), "Don't press"),
                  (shape("square", ODD_BLUE), "Press!"),
                  (shape("star", (230, 210, 70)), "Don't press")],
    ).save(out / "oddball_visual_instructions.png")
    instructions(
        "Left / Right Shape Task",
        ["In this task, you will see a series of shapes, one at a time, in "
         "the center of the screen. Most of them will be blue circles.",
         "Press the Right button with your right hand as quickly as you can "
         "every time you see a blue circle, or any shape that is not a blue "
         "square.",
         "Every so often, a blue square will appear instead. When you see "
         "the blue square, press the Left button with your left hand "
         "instead. Try to be fast, but make sure you use the correct hand. "
         "Keep your eyes on the center of the screen."],
        examples=[(shape("square", ODD_BLUE), "Left hand", "left"),
                  (shape("circle", ODD_BLUE), "Right hand", "right"),
                  (shape("star", (230, 210, 70)), "Right hand", "right")],
    ).save(out / "oddball_visual_two_button_instructions.png")
    return len(rows)


# ---------------------------------------------------------- auditory oddball
SR = 44100


def write_wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x))
                                                      * 32767))
                               for x in samples))


def ramped(gen, dur=0.1, ramp=0.01, amp=0.5):
    n, nr = int(SR * dur), int(SR * ramp)
    out = []
    for i in range(n):
        env = 1.0
        if i < nr:
            env = 0.5 * (1 - math.cos(math.pi * i / nr))
        elif i >= n - nr:
            env = 0.5 * (1 - math.cos(math.pi * (n - 1 - i) / nr))
        out.append(amp * env * gen(i))
    return out


def make_auditory_oddball():
    out = ROOT / "oddball_auditory"
    out.mkdir(exist_ok=True)
    tone = lambda hz: (lambda i: math.sin(2 * math.pi * hz * i / SR))
    rng = random.Random(SEED)
    write_wav(out / "standard_1000hz.wav", ramped(tone(1000)))
    write_wav(out / "target_2000hz.wav", ramped(tone(2000)))
    write_wav(out / "novel_noise.wav",
              ramped(lambda i: rng.uniform(-1, 1), amp=0.35))
    fixation().save(out / "fixation.png")
    # A sound needs an image to sit on. Each tone is a target that shows the
    # fixation cross and plays the tone.
    # `correct` is the two-button variant (Right = standard/novel, Left =
    # target); the press-only answer is in `classic_oddball`.
    def tone_row(wav, correct, classic, condition, p2, p3):
        return row("oddball_auditory", "fixation.png", "target",
                   correct=correct, condition=condition, audio=wav,
                   name=Path(wav).stem, p_2stim=p2, p_3stim=p3,
                   classic_oddball=classic)
    rows = [
        tone_row("standard_1000hz.wav", "right", NO_RESPONSE, "standard",
                 0.8, 0.8),
        tone_row("target_2000hz.wav", "left", "press", "target", 0.2, 0.1),
        tone_row("novel_noise.wav", "right", NO_RESPONSE, "novel", 0, 0.1),
        row("oddball_auditory", "fixation.png", "fixation"),
        row("oddball_auditory",
            "oddball_auditory_two_button_instructions.png", "instructions"),
        row("oddball_auditory", "oddball_auditory_instructions.png",
            "instructions"),
    ]
    write_manifest(out, rows)
    instructions(
        "Tone Task",
        ["In this task, you will hear a series of short beeps. Most of the "
         "beeps will be low-pitched.",
         "Every so often, you will hear a higher-pitched beep. Press the "
         "button as quickly as you can whenever you hear the high beep.",
         "Do not press the button for the low beep or for any other sound. "
         "Keep your eyes on the cross in the center of the screen the whole "
         "time."],
        examples=[(fixation(), "Look here")],
    ).save(out / "oddball_auditory_instructions.png")
    instructions(
        "Left / Right Tone Task",
        ["In this task, you will hear a series of short beeps. Most of the "
         "beeps will be low-pitched.",
         "Press the Right button with your right hand as quickly as you can "
         "every time you hear the low beep, or any sound that is not the "
         "high beep.",
         "Every so often, you will hear a higher-pitched beep. When you hear "
         "the high beep, press the Left button with your left hand instead. "
         "Try to be fast, but make sure you use the correct hand. Keep your "
         "eyes on the cross in the center of the screen the whole time."],
        examples=[(centered_text("High beep", WHITE, 64), "Left hand", "left"),
                  (fixation(), "Look here", "center"),
                  (centered_text("Low beep", WHITE, 64), "Right hand",
                   "right")],
    ).save(out / "oddball_auditory_two_button_instructions.png")
    return len(rows)


# ------------------------------------------- go/no-go + rare-left variant
def make_gonogo():
    out = ROOT / "gonogo"
    out.mkdir(exist_ok=True)
    centered_text("M", WHITE, 140).save(out / "frequent.png")
    centered_text("W", WHITE, 140).save(out / "rare.png")
    fixation().save(out / "fixation.png")
    # `correct` is the rare-left variant, which MERIT can score. The classic
    # go/no-go answer is in `classic_gonogo`, for when MERIT can score it.
    write_manifest(out, [
        row("gonogo", "frequent.png", "target", correct="right",
            condition="frequent", proportion=0.8, classic_gonogo="press"),
        row("gonogo", "rare.png", "target", correct="left",
            condition="rare", proportion=0.2, classic_gonogo=NO_RESPONSE),
        row("gonogo", "fixation.png", "fixation"),
        row("gonogo", "rare_left_instructions.png", "instructions"),
        row("gonogo", "gonogo_instructions.png", "instructions"),
    ])
    m, w = centered_text("M", WHITE, 140), centered_text("W", WHITE, 140)
    instructions(
        "Go / No-Go Task",
        ["In this task, you will see letters appear one at a time in the "
         "center of the screen. Most of the time the letter will be M.",
         "Press the button as quickly as you can every time you see M.",
         "Sometimes you will see the letter W instead. When you see W, do "
         "NOT press anything. Try to be fast, but don't press for W."],
        examples=[(m, "Press!"), (w, "Don't press")],
    ).save(out / "gonogo_instructions.png")
    instructions(
        "Left / Right Letter Task",
        ["In this task, you will see letters appear one at a time in the "
         "center of the screen. Most of the time the letter will be M.",
         "Press the Right button with your right hand as quickly as you can "
         "every time you see M.",
         "Sometimes you will see the letter W instead. When you see W, press "
         "the Left button with your left hand instead. Try to be fast, but "
         "make sure you use the correct hand."],
        examples=[(w, "Left hand", "left"), (m, "Right hand", "right")],
    ).save(out / "rare_left_instructions.png")
    return 2


# -------------------------------------------------------------------- general
# Shared fixation and feedback screens any task can point to.
FEEDBACK_COLORS = {"green": INKS["green"], "red": INKS["red"],
                   "yellow": INKS["yellow"]}


def asterisk(color=WHITE):
    # Six arms, same span and stroke as the fixation cross.
    img, d = canvas()
    cx, cy, arm, t = W // 2, H // 2, 36, 14
    for deg in (90, 30, 150):
        a = math.radians(deg)
        dx, dy = arm * math.cos(a), arm * math.sin(a)
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=color, width=t)
    return img


def make_general():
    out = ROOT / "general"
    out.mkdir(exist_ok=True)
    fixation().save(out / "fixation_cross.png")
    asterisk().save(out / "fixation_asterisk.png")
    centered_text("CORRECT", FEEDBACK_COLORS["green"], 64).save(
        out / "feedback_correct.png")
    centered_text("INCORRECT", FEEDBACK_COLORS["red"], 64).save(
        out / "feedback_incorrect.png")
    centered_text("TOO SLOW", FEEDBACK_COLORS["yellow"], 64).save(
        out / "feedback_too_slow.png")
    # Feedback screens have no manifest role yet, so only fixations are listed.
    write_manifest(out, [
        row("general", "fixation_cross.png", "fixation"),
        row("general", "fixation_asterisk.png", "fixation"),
    ])
    return 2


# ------------------------------------------------------------- arc-symbols
# The images are hand-made and are not regenerated here. This writes their
# manifest, a fixation image and an instruction screen.
ARC_SIZE = 984
# An ad-hoc grouping from pilot data, not the original authors' analysis: the
# matching top card is on the same side as the answer, the opposite side, or
# in the middle.
ARC_COMPATIBILITY = {("A", "left"): "compatible", ("C", "right"): "compatible",
                     ("A", "right"): "incompatible",
                     ("C", "left"): "incompatible",
                     ("B", "left"): "neutral", ("B", "right"): "neutral"}


def arc_example(path):
    """A square arc-symbols image on a white 500x300 card, for instructions."""
    img = Image.new("RGB", (W, H), WHITE)
    img.paste(Image.open(path).convert("RGB").resize((H, H), Image.LANCZOS),
              ((W - H) // 2, 0))
    return img


def make_arc_symbols():
    out = ROOT / "arc-symbols"
    rows = []
    for slot in "ABC":
        for side in ("left", "right"):
            kind = f"slot{slot}_{side}"
            for f in sorted((out / kind).glob(f"{kind}_*.png")):
                # Lower-case names, so the task builder keeps them as they are.
                rows.append(row(f"arc-symbols/{kind}", f.name, "target",
                                name=f.stem.lower(),
                                correct=side, condition=kind,
                                match_slot=slot, match_side=side,
                                compatibility=ARC_COMPATIBILITY[slot, side],
                                item=f.stem.rsplit("_", 1)[1]))
    fix = Image.new("RGB", (ARC_SIZE, ARC_SIZE), WHITE)
    d = ImageDraw.Draw(fix)
    c, arm, t = ARC_SIZE // 2, 72, 14
    d.rectangle([c - arm, c - t, c + arm, c + t], fill=BG)
    d.rectangle([c - t, c - arm, c + t, c + arm], fill=BG)
    fix.save(out / "fixation.png")
    rows.append(row("arc-symbols", "fixation.png", "fixation"))
    instructions(
        "Matching Task",
        ["In this task, you will see three cards in the top row and two "
         "cards in the bottom row. Each card shows two symbols.",
         "One of the two bottom cards is the same as one of the top cards. "
         "Find the bottom card that has a match.",
         "Press the Left button if the matching card is on the left. Press "
         "the Right button if the matching card is on the right. Respond as "
         "quickly and accurately as you can."],
        examples=[(arc_example(out / "slotA_left" / "slotA_left_12.png"),
                   "Left", "left"),
                  (arc_example(out / "slotC_right" / "slotC_right_12.png"),
                   "Right", "right")],
    ).save(out / "arc_symbols_instructions.png")
    rows.append(row("arc-symbols", "arc_symbols_instructions.png",
                    "instructions"))
    write_manifest(out, rows)
    return len(rows)


if __name__ == "__main__":
    print("general:", make_general())
    print("flanker manifest:", make_flanker_manifest())
    print("stroop_2color:", make_stroop("stroop_2color", ["red", "blue"],
                                         {"red": "left", "blue": "right"}))
    print("stroop_4color:", make_stroop("stroop_4color",
                                         ["red", "blue", "green", "yellow"]))
    stroop_instructions()
    print("dpx:", make_dpx())
    print("pvt:", make_pvt())
    print("oddball_visual:", make_visual_oddball())
    print("oddball_auditory:", make_auditory_oddball())
    print("gonogo:", make_gonogo())
    print("arc-symbols:", make_arc_symbols())
