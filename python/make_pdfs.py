#!/usr/bin/env python3
"""Builds docs/Abstract.pdf, docs/Report.pdf and poster/Poster_A4.pdf using headless Google Chrome."""
import html, os, re, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
P = lambda *a: os.path.join(ROOT, *a)

CSS = """<style>
@page{size:A4;margin:16mm 17mm}
body{font-family:'Times New Roman',serif;font-size:11.5pt;line-height:1.38;color:#000;margin:0}
h1{font-size:16pt;text-align:center;margin:0 0 3mm}
h2{font-size:13pt;border-bottom:1px solid #000;margin:4.5mm 0 2mm;break-after:avoid}
h3{font-size:12pt;margin:3mm 0 1.5mm;break-after:avoid}
p{margin:0 0 2mm;text-align:justify}ul,ol{margin:0 0 2mm;padding-left:6mm}
table{width:100%;border-collapse:collapse;font-size:10.5pt;margin-bottom:2.5mm}
th,td{border:1px solid #444;padding:.8mm 2mm;text-align:left;vertical-align:top}th{background:#eee}
tr{break-inside:avoid}
code{font-family:Menlo,monospace;font-size:9.5pt}
img,svg{max-width:100%;height:auto;display:block;margin:0 auto}
.center{text-align:center}.page{break-before:page}
.fill td{height:7mm}
.sign{display:flex;justify-content:space-between;margin-top:20mm;text-align:center;break-inside:avoid}
.sign div{width:52mm;border-top:1px solid #000;padding-top:1.5mm}
</style>"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return re.sub(r"(?<![\w*])\*(?!\s)(.+?)\*(?![\w*])", r"<i>\1</i>", t)


def md_to_html(md):
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", lines[i])[1:-1]])
                i += 1
            out.append("<table><tr>%s</tr>" % "".join("<th>%s</th>" % inline(c) for c in rows[0]))
            out += ["<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows[2:]]
            out.append("</table>")
            continue
        m = re.match(r"(\s*)(-|\d+\.) (.*)", l)
        if m:
            tag = "ul" if m.group(2) == "-" else "ol"
            out.append("<%s>" % tag)
            while i < len(lines) and re.match(r"(-|\d+\.) ", lines[i]):
                out.append("<li>%s</li>" % inline(lines[i].split(" ", 1)[1]))
                i += 1
            out.append("</%s>" % tag)
            continue
        img = re.match(r"!\[.*?\]\((.+?)\)", l)
        head = re.match(r"(#{1,3}) (.*)", l)
        if img:
            out.append(open(P("docs", img.group(1))).read())
        elif head:
            n = len(head.group(1))
            out.append("<h%d>%s</h%d>" % (n, inline(head.group(2)), n))
        elif l.strip() and l.strip() != "---":
            out.append("<p>%s</p>" % inline(l).replace("  ", "<br>"))
        i += 1
    return "\n".join(out)


def pdf(src_html, out):
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--user-data-dir=" + prof,
                        "--no-pdf-header-footer", "--print-to-pdf=" + out, "file://" + src_html],
                       check=True, capture_output=True, timeout=120)
    print("wrote", os.path.relpath(out, ROOT))


def doc(body, name):
    path = os.path.join(tempfile.mkdtemp(), name + ".html")
    with open(path, "w") as f:
        f.write('<!doctype html><html><head><meta charset="utf-8"><title>%s</title>%s</head><body>%s</body></html>'
                % (name, CSS, body))
    pdf(path, P("docs", name + ".pdf"))


if __name__ == "__main__":
    abstract = md_to_html(open(P("docs", "Abstract.md")).read())
    abstract = abstract.replace("<p>[PAGE]</p>", '<div class="page"></div>')
    abstract = abstract.replace("<p>[SIGN]</p>", '<div class="sign"><div>Signature of students</div>'
                                '<div>Signature of course faculty</div><div>Signature of HoD</div></div>')
    doc(abstract, "Abstract")
    doc(md_to_html(open(P("docs", "Report.md")).read()), "Report")
    pdf(P("poster", "Poster_A4.html"), P("poster", "Poster_A4.pdf"))
