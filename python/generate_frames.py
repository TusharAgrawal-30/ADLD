#!/usr/bin/env python3
"""
generate_frames.py  --  Member 1 (Memory and data / input side)

Creates the "old" and "new" 8x8 grayscale frames for the four demo scenes
and writes them out in every format the project needs:

  rom/romA_old_frames.hex   Logisim image file for ROM A (old frame, all 4 scenes)
  rom/romB_new_frames.hex   Logisim image file for ROM B (new frame, all 4 scenes)
  rom/scene_tables.txt      Human-readable 8x8 tables of every frame + expected results
  rom/frames.json           Same data as JSON (used by build_circuit.py and verify.py)
  rom/frames_preview.html   Open in a browser to SEE the frames as grayscale images

Pixel representation
--------------------
Each pixel is one unsigned 8-bit number: 0 = black ... 255 = white.
Pixel (row r, column c) is stored at address  r*8 + c  (0..63), i.e. row-major.

ROM layout (both ROMs are 256 x 8 bit)
--------------------------------------
The 2-bit SCENE switch is used as the TOP two address bits:

    ROM address = SCENE(2 bits) : PIXEL ADDRESS(6 bits)
                = SCENE*64 + r*8 + c

so scene 0 lives at 0x00-0x3F, scene 1 at 0x40-0x7F, scene 2 at 0x80-0xBF,
scene 3 at 0xC0-0xFF.  Changing the switch instantly selects another scene;
no ROM reloading is needed during the demo.

Only the Python standard library is used, so it runs anywhere:
    python3 python/generate_frames.py
"""

import json
import os
import random

ROWS = COLS = 8
T_DEFAULT = 10   # pixel threshold: |A-B| must be GREATER than this to count
N_DEFAULT = 8    # alarm threshold: alarm when changed-pixel count >= N

HERE = os.path.dirname(os.path.abspath(__file__))
ROM_DIR = os.path.join(os.path.dirname(HERE), "rom")


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------
def background():
    """A smooth 'room' background: brighter to the right and bottom (40..166)."""
    return [[40 + 12 * c + 6 * r for c in range(COLS)] for r in range(ROWS)]


def copy(img):
    return [row[:] for row in img]


def draw_object(img, top, left, h=3, w=3, value=230):
    """Draw a bright h x w 'person' (value 230) with its top-left at (top, left)."""
    for r in range(top, top + h):
        for c in range(left, left + w):
            img[r][c] = value
    return img


def clamp(v):
    return max(0, min(255, v))


# --------------------------------------------------------------------------
# The four test scenes
# --------------------------------------------------------------------------
def make_scenes():
    scenes = []

    # Scene 0 -- no motion: the new frame is an exact copy of the old frame.
    old0 = draw_object(background(), top=2, left=1)
    scenes.append({
        "name": "Scene 0 - No motion",
        "story": "Camera sees the same room twice. Every pixel is identical.",
        "old": old0,
        "new": copy(old0),
    })

    # Scene 1 -- sensor noise only: every pixel jitters by -2..+2.
    rng = random.Random(2026)          # fixed seed -> same frames every time
    old1 = draw_object(background(), top=2, left=1)
    new1 = copy(old1)
    for r in range(ROWS):
        for c in range(COLS):
            new1[r][c] = clamp(old1[r][c] + rng.choice([-2, -1, 0, 1, 2]))
    scenes.append({
        "name": "Scene 1 - Noise only",
        "story": "Nothing moved, but the image sensor adds +/-2 noise to every pixel.",
        "old": old1,
        "new": new1,
    })

    # Scene 2 -- small irrelevant change: two isolated pixels change a lot.
    old2 = draw_object(background(), top=2, left=1)
    new2 = copy(old2)
    new2[0][7] = clamp(new2[0][7] + 70)   # light reflection top-right
    new2[6][6] = clamp(new2[6][6] - 60)   # small insect / shadow bottom-right
    scenes.append({
        "name": "Scene 2 - Small change",
        "story": "Two isolated pixels change (a reflection and an insect). Real, but too small to matter.",
        "old": old2,
        "new": new2,
    })

    # Scene 3 -- real motion: a 3x3 object moves three columns to the right.
    old3 = draw_object(background(), top=2, left=1)   # columns 1..3
    new3 = draw_object(background(), top=2, left=4)   # columns 4..6
    scenes.append({
        "name": "Scene 3 - Real motion",
        "story": "A 3x3 bright object (a person) moves 3 columns to the right.",
        "old": old3,
        "new": new3,
    })
    return scenes


# --------------------------------------------------------------------------
# Reference model of the hardware (what the circuit must output)
# --------------------------------------------------------------------------
def analyse(old, new, T=T_DEFAULT, N=N_DEFAULT, roi_left_half=False):
    changed = [[0] * COLS for _ in range(ROWS)]
    count = 0
    for r in range(ROWS):
        for c in range(COLS):
            diff = abs(old[r][c] - new[r][c])
            in_roi = (c < 4) if roi_left_half else True
            if diff > T and in_roi:
                changed[r][c] = 1
                count += 1
    return {"count": count, "alarm": int(count >= N), "map": changed}


# --------------------------------------------------------------------------
# Output writers
# --------------------------------------------------------------------------
def flat(img):
    return [img[r][c] for r in range(ROWS) for c in range(COLS)]


def write_logisim_hex(path, values):
    """Logisim-evolution memory image ('v3.0 hex words addressed')."""
    with open(path, "w") as f:
        f.write("v3.0 hex words addressed\n")
        for base in range(0, len(values), 16):
            chunk = " ".join("%02x" % v for v in values[base:base + 16])
            f.write("%02x: %s\n" % (base, chunk))


def table(img):
    lines = ["      " + " ".join("c%-3d" % c for c in range(COLS))]
    for r in range(ROWS):
        lines.append("r%d  " % r + " ".join("%4d" % v for v in img[r]))
    return "\n".join(lines)


def map_table(m):
    return "\n".join("r%d  " % r + " ".join("#" if v else "." for v in m[r])
                     for r in range(ROWS))


def preview_html(scenes, results):
    def grid(img, cls=""):
        cells = "".join(
            '<div class="px" style="background:rgb({0},{0},{0})" title="{0}"></div>'.format(v)
            for row in img for v in row)
        return '<div class="grid %s">%s</div>' % (cls, cells)

    def mgrid(m):
        cells = "".join('<div class="px %s"></div>' % ("on" if v else "off")
                        for row in m for v in row)
        return '<div class="grid map">%s</div>' % cells

    blocks = []
    for i, (s, res) in enumerate(zip(scenes, results)):
        blocks.append(
            '<section><h2>%s</h2><p>%s</p><div class="row">'
            '<figure>%s<figcaption>ROM A - old frame</figcaption></figure>'
            '<figure>%s<figcaption>ROM B - new frame</figcaption></figure>'
            '<figure>%s<figcaption>Motion map (|A-B| &gt; %d)</figcaption></figure>'
            '</div><p class="res">Count = <b>%d</b> &nbsp; N = %d &nbsp; Alarm = <b class="%s">%s</b></p></section>'
            % (s["name"], s["story"], grid(s["old"]), grid(s["new"]), mgrid(res["map"]),
               T_DEFAULT, res["count"], N_DEFAULT,
               "on" if res["alarm"] else "off", "ON" if res["alarm"] else "OFF"))
    return """<!doctype html><html><head><meta charset="utf-8"><title>Frame Preview</title>
<style>
body{font-family:system-ui,sans-serif;background:#f4f4f2;color:#222;margin:24px}
section{background:#fff;border-radius:10px;padding:16px 20px;margin-bottom:18px;box-shadow:0 1px 3px #0002}
.row{display:flex;gap:28px;flex-wrap:wrap}
.grid{display:grid;grid-template-columns:repeat(8,26px);gap:1px;background:#999;border:1px solid #999}
.px{width:26px;height:26px}
.map .on{background:#e53935}.map .off{background:#1b1b1b}
figcaption{font-size:13px;text-align:center;margin-top:6px}
.res b.on{color:#e53935}.res b.off{color:#2e7d32}
</style></head><body><h1>Motion Detector - Test Frames</h1>
<p>Hover a pixel to see its 8-bit value. Generated by python/generate_frames.py</p>
%s</body></html>""" % "\n".join(blocks)


def main():
    os.makedirs(ROM_DIR, exist_ok=True)
    scenes = make_scenes()
    results = [analyse(s["old"], s["new"]) for s in scenes]

    rom_a = sum((flat(s["old"]) for s in scenes), [])
    rom_b = sum((flat(s["new"]) for s in scenes), [])
    write_logisim_hex(os.path.join(ROM_DIR, "romA_old_frames.hex"), rom_a)
    write_logisim_hex(os.path.join(ROM_DIR, "romB_new_frames.hex"), rom_b)

    # Extra reference cases used in the demo / verification
    extra = {
        "scene1_T1": analyse(scenes[1]["old"], scenes[1]["new"], T=1),
        "scene3_ROI": analyse(scenes[3]["old"], scenes[3]["new"], roi_left_half=True),
    }

    with open(os.path.join(ROM_DIR, "frames.json"), "w") as f:
        json.dump({"T": T_DEFAULT, "N": N_DEFAULT, "romA": rom_a, "romB": rom_b,
                   "scenes": [{"name": s["name"], "story": s["story"], "old": s["old"],
                               "new": s["new"], **r} for s, r in zip(scenes, results)],
                   "extra": extra}, f, indent=1)

    with open(os.path.join(ROM_DIR, "scene_tables.txt"), "w") as f:
        f.write("Motion detector test frames  (T = %d, N = %d)\n" % (T_DEFAULT, N_DEFAULT))
        f.write("ROM address = SCENE*64 + row*8 + col\n\n")
        for i, (s, res) in enumerate(zip(scenes, results)):
            f.write("=" * 60 + "\n%s  (ROM addresses 0x%02X-0x%02X)\n%s\n\n"
                    % (s["name"], i * 64, i * 64 + 63, s["story"]))
            f.write("OLD frame (ROM A)\n%s\n\nNEW frame (ROM B)\n%s\n\n" % (table(s["old"]), table(s["new"])))
            f.write("|A-B|\n%s\n\n" % table([[abs(a - b) for a, b in zip(ra, rb)]
                                              for ra, rb in zip(s["old"], s["new"])]))
            f.write("Motion map (# = changed)\n%s\n" % map_table(res["map"]))
            f.write("Expected: COUNT = %d  ->  ALARM = %s\n\n"
                    % (res["count"], "ON" if res["alarm"] else "OFF"))
        f.write("=" * 60 + "\nExtra demo cases\n")
        f.write("Scene 1 with T = 1  : COUNT = %d -> ALARM = %s  (noise now causes a FALSE alarm)\n"
                % (extra["scene1_T1"]["count"], "ON" if extra["scene1_T1"]["alarm"] else "OFF"))
        f.write("Scene 3 with ROI on : COUNT = %d -> ALARM = %s  (only left half, columns 0-3, counted)\n"
                % (extra["scene3_ROI"]["count"], "ON" if extra["scene3_ROI"]["alarm"] else "OFF"))

    with open(os.path.join(ROM_DIR, "frames_preview.html"), "w") as f:
        f.write(preview_html(scenes, results))

    print("Expected results (T=%d, N=%d):" % (T_DEFAULT, N_DEFAULT))
    for s, r in zip(scenes, results):
        print("  %-24s count=%2d alarm=%s" % (s["name"], r["count"], "ON" if r["alarm"] else "off"))
    print("  Scene 1 with T=1         count=%2d alarm=%s" % (extra["scene1_T1"]["count"],
                                                            "ON" if extra["scene1_T1"]["alarm"] else "off"))
    print("  Scene 3 with ROI         count=%2d alarm=%s" % (extra["scene3_ROI"]["count"],
                                                            "ON" if extra["scene3_ROI"]["alarm"] else "off"))
    print("Wrote files to", ROM_DIR)


if __name__ == "__main__":
    main()
