#!/usr/bin/env python3
"""make_poster.py -- writes poster/Poster_A4.html (print to PDF: A4, margins none, background graphics on)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open(os.path.join(ROOT, "rom", "frames.json")))
SVG = open(os.path.join(ROOT, "docs", "block_diagram.svg")).read()
SVG = SVG.replace('width="1000" height="560"', 'width="100%"')


def grid(img):
    return '<div class="g">%s</div>' % "".join(
        '<i style="background:rgb(%d,%d,%d)"></i>' % (v, v, v) for row in img for v in row)


def mgrid(m):
    return '<div class="g">%s</div>' % "".join(
        '<i class="%s"></i>' % ("on" if v else "off") for row in m for v in row)


s3 = F["scenes"][3]
rows = "".join("<tr><td>%s</td><td>%d</td><td class='%s'>%s</td></tr>" % (
    s["name"].split(" - ")[0] + " – " + s["name"].split(" - ")[1], s["count"],
    "on" if s["alarm"] else "off", "ON" if s["alarm"] else "off") for s in F["scenes"])
rows += "<tr><td>Scene 1, T = 1</td><td>%d</td><td class='on'>ON (false)</td></tr>" % F["extra"]["scene1_T1"]["count"]
rows += "<tr><td>Scene 3, ROI left half</td><td>%d</td><td class='on'>ON</td></tr>" % F["extra"]["scene3_ROI"]["count"]

html = """<!doctype html><html><head><meta charset="utf-8"><title>Motion Detector Poster</title>
<style>
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{margin:0;background:#888;font-family:Helvetica,Arial,sans-serif;color:#1d1d1d}
.page{width:210mm;height:297mm;margin:0 auto;background:#fff;padding:7mm 9mm;display:flex;flex-direction:column;gap:2.6mm;overflow:hidden}
header{background:#14324f;color:#fff;border-radius:3mm;padding:3mm 6mm}
header h1{margin:0;font-size:22pt;letter-spacing:.3px}
header p{margin:1.5mm 0 0;font-size:10.5pt;opacity:.9}
.team{font-size:9.5pt;margin-top:1.5mm;opacity:.85}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:3.2mm}
.top{display:grid;grid-template-columns:0.95fr 1.6fr;gap:3.2mm}.stack{display:flex;flex-direction:column;gap:3.2mm}
.box{border:1.2px solid #c9d3dd;border-radius:2.5mm;padding:2.6mm 3.6mm}
.box h2{margin:0 0 1.4mm;font-size:11.5pt;color:#14324f;text-transform:uppercase;letter-spacing:.5px}
.box p,.box li{font-size:9pt;line-height:1.34;margin:0}
.box ul{margin:0;padding-left:4.5mm}
.eq{font-family:Menlo,Consolas,monospace;font-size:8.6pt;background:#f2f5f8;border-radius:1.5mm;padding:1.6mm 2.4mm;margin-top:1.4mm;line-height:1.5}
.frames{display:flex;gap:2.5mm;justify-content:center;align-items:flex-start}
.frames figure{margin:0;text-align:center;font-size:8.5pt}
.g{display:grid;grid-template-columns:repeat(8,3.3mm);gap:.3mm;background:#777;border:.3mm solid #777;margin-bottom:1mm}
.g i{display:block;width:3.3mm;height:3.3mm}
.g i.on{background:#e53935}.g i.off{background:#1c1c1c}
table{width:100%;border-collapse:collapse;font-size:9pt}
td,th{border-bottom:1px solid #dde3e8;padding:1mm 1.5mm;text-align:left}
th{color:#14324f}
td.on{color:#d32f2f;font-weight:bold}td.off{color:#2e7d32}
.m1{border-left:4px solid #2a6fb0}.m2{border-left:4px solid #c27a12}.m3{border-left:4px solid #2e8b3a}
footer{margin-top:auto;font-size:8.5pt;color:#555;text-align:center}
@media print{body{background:#fff}.page{margin:0}}
</style></head><body><div class="page">
<header><h1>8×8 Hardware Motion Detector</h1>
<p>Frame differencing in Logisim: |A − B| per pixel, a noise threshold T, and an alarm threshold N</p>
<div class="team">ADLD Project-Based Learning · Team: ____________ · ____________ · ____________</div></header>

<div class="top"><div class="stack">
<div class="box"><h2>Problem</h2><p>A security camera must tell <b>real motion</b> from <b>sensor noise</b> and tiny irrelevant changes. We store an old and a new 8×8 grayscale frame (8 bits/pixel) in ROM and build a circuit that compares them pixel by pixel and lights an ALARM only for real motion.</p></div>
<div class="box"><h2>Objectives</h2><ul><li>Scan 64 pixels with a 6-bit address counter</li><li>Build |A − B| from comparator + 2 subtractors + MUX</li><li>Filter noise (|A−B| &gt; T), count changed pixels</li><li>RUN/DONE control that stops and freezes the result</li><li>ALARM when count ≥ N; 8×8 motion map</li></ul></div>
</div>
<div class="box"><h2>Block diagram</h2>@@SVG@@</div></div>

<div class="cols">
<div class="box m2"><h2>Why absolute difference?</h2><p>8-bit unsigned subtraction wraps around: <b>50 − 52 = 254</b>, which looks like a huge change. So we compute A−B and B−A and let the comparator (A&lt;B) choose with a MUX.</p>
<div class="eq">DIFF    = (A&lt;B) ? B−A : A−B<br>CHANGED = DIFF &gt; T<br>COUNT  += RUN · CHANGED</div></div>
<div class="box m3"><h2>Control &amp; alarm</h2><p>Two D flip-flops run the scan; LAST = (ADDR = 63).</p>
<div class="eq">RUN⁺  = ¬DONE · ¬(RUN·LAST) · (START+RUN)<br>DONE⁺ = DONE + RUN·LAST<br>ALARM = DONE · (COUNT ≥ N)</div></div>
</div>

<div class="cols">
<div class="box m1"><h2>Scene 3: object moves 3 columns</h2><div class="frames">
<figure>@@OLD@@ ROM A (old)</figure><figure>@@NEW@@ ROM B (new)</figure><figure>@@MAP@@ Motion map</figure></div>
<p style="text-align:center;margin-top:1mm">9 pixels at the old place + 9 at the new place = <b>18 ≥ N = 8 → ALARM</b></p></div>
<div class="box"><h2>Results (T = 10, N = 8)</h2><table><tr><th>Test case</th><th>Count</th><th>Alarm</th></tr>@@ROWS@@</table>
<p style="margin-top:1.4mm">All 7 cases verified in Logisim-evolution; the motion map matched in every case.</p></div>
</div>

<div class="cols">
<div class="box"><h2>Design trade-off</h2><p>One subtractor pair and one comparator are <b>reused</b> for all pixels: a scan takes 64 clock cycles. A parallel design would take 1 cycle but need 64× the hardware.</p></div>
<div class="box"><h2>Innovation &amp; skills</h2><p><b>Extras:</b> adjustable T and N, region-of-interest switch, latched alarm, LED motion map. <b>Skills:</b> unsigned arithmetic, datapath + control design, ROM images, test-driven verification.</p></div>
</div>
<footer>Tools: Logisim-evolution · Python 3 (frame generation &amp; automated verification)</footer>
</div></body></html>"""
for k, v in {"@@SVG@@": SVG, "@@OLD@@": grid(s3["old"]), "@@NEW@@": grid(s3["new"]),
             "@@MAP@@": mgrid(s3["map"]), "@@ROWS@@": rows}.items():
    html = html.replace(k, v)

os.makedirs(os.path.join(ROOT, "poster"), exist_ok=True)
open(os.path.join(ROOT, "poster", "Poster_A4.html"), "w").write(html)
print("wrote poster/Poster_A4.html")
