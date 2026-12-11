#!/usr/bin/env python3
"""
build_circuit.py -- generates logisim/MotionDetector.circ (Logisim-evolution 3.x-5.x)

The circuit is laid out in four labelled sections that match the work split:

  1. INPUT & MEMORY        (Member 1)  clock, switches, 6-bit address counter,
                                        ROM A (old frame), ROM B (new frame)
  2. PROCESSING UNIT       (Member 2)  |A-B| block, threshold comparator (diff > T),
                                        changed-pixel counter + hex display
  3. CONTROL & ALARM       (Member 3)  RUN / DONE flip-flops, last-pixel detect,
                                        count >= N comparator, alarm LED
  4. MOTION MAP            (Member 3)  2 x 3-to-8 decoders, 8 row registers, 8x8 LED matrix

Signals between blocks are joined with named TUNNELS (same label = same wire),
which keeps a large schematic readable.  Every tunnel label is listed in
docs/Signal_List.md.

Run:  python3 python/build_circuit.py
(needs rom/frames.json -> run python/generate_frames.py first)

The same builder is used by python/verify.py to produce headless test copies,
so the tested circuit is byte-for-byte the same design as the demo circuit.
"""

import json
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

DIRS = {"E": (1, 0), "W": (-1, 0), "N": (0, -1), "S": (0, 1)}
FACING = {"E": "east", "W": "west", "N": "north", "S": "south"}
REVERSE = {"E": "W", "W": "E", "N": "S", "S": "N"}

LIB = {"wiring": 0, "gates": 1, "plexers": 2, "arith": 3, "memory": 4, "io": 5, "base": 6}


class Circuit:
    def __init__(self, name):
        self.name = name
        self.xml = []
        self.wires = []          # ((x1,y1),(x2,y2))
        self.ports = []          # (point, owner, port-name)  -- every component port
        self.points = []         # (point, owner, kind, label) -- tunnels/constants/pins
        self.n = 0

    # ---------------------------------------------------------------- raw xml
    def comp(self, lib, name, loc, attrs=None):
        a = "".join(('<a name="%s">%s</a>' % (k, escape(str(v))) if "\n" in str(v) else
                     '<a name="%s" val="%s"/>' % (k, escape(str(v)))) for k, v in (attrs or {}).items())
        self.xml.append('    <comp lib="%d" loc="(%d,%d)" name="%s">%s</comp>'
                        % (LIB[lib], loc[0], loc[1], name, a))

    def wire(self, p, q):
        if p == q:
            return
        assert p[0] == q[0] or p[1] == q[1], ("wire not orthogonal", p, q)
        self.wires.append((p, q))
        self.xml.append('    <wire from="(%d,%d)" to="(%d,%d)"/>' % (p[0], p[1], q[0], q[1]))

    def text(self, loc, s, size=16, bold=True):
        self.comp("base", "Text", loc, {"text": s,
                                        "font": "SansSerif %s %d" % ("bold" if bold else "plain", size)})

    # ------------------------------------------------------------- endpoints
    def tunnel(self, p, label, width, facing):
        self.comp("wiring", "Tunnel", p, {"facing": FACING[facing], "width": width, "label": label})
        self.points.append((p, "tunnel", label))

    def const(self, p, value, width, facing):
        self.comp("wiring", "Constant", p, {"facing": FACING[facing], "width": width,
                                            "value": "0x%x" % value})
        self.points.append((p, "const", "const_%d" % value))

    def route(self, start, path):
        """Follow [('E',20),('S',10)...] from start, drawing wires; return end point."""
        p = start
        for d, L in path:
            dx, dy = DIRS[d]
            q = (p[0] + dx * L, p[1] + dy * L)
            self.wire(p, q)
            p = q
        return p

    def hook(self, port, spec, width):
        """Attach a port to a net.  spec = (net, path) or (('const', v), path)."""
        net, path = spec
        end = self.route(port, path)
        last = path[-1][0] if path else "E"
        if isinstance(net, tuple) and net[0] == "const":
            self.const(end, net[1], width, REVERSE[last])
        else:
            self.tunnel(end, net, width, REVERSE[last])

    # -------------------------------------------------------- generic place
    def place(self, lib, name, loc, attrs, portdefs, conn):
        """portdefs: {port: (dx, dy, width, default_dir)}; conn: {port: net or (net, path)}"""
        self.comp(lib, name, loc, attrs)
        owner = "%s#%d@%s" % (name, self.n, loc)
        self.n += 1
        for pname, (dx, dy, w, d) in portdefs.items():
            p = (loc[0] + dx, loc[1] + dy)
            self.ports.append((p, owner, pname))
            if pname in conn:
                spec = conn[pname]
                if not isinstance(spec, tuple) or (isinstance(spec[0], str) and spec[0] == "const"):
                    spec = (spec, [(d, 20)])
                self.hook(p, spec, w)
        return {k: (loc[0] + v[0], loc[1] + v[1]) for k, v in portdefs.items()}

    # ------------------------------------------------------ component types
    def counter(self, loc, width, maxval, label, conn):
        pd = {"Q": (0, 0, width, "E"), "IN": (-30, 0, width, "W"), "CK": (-20, 20, 1, "S"),
              "CLR": (-10, 20, 1, "S"), "LD": (-30, -10, 1, "W"), "UD": (-20, -20, 1, "N"),
              "CT": (-30, 10, 1, "W"), "CARRY": (0, 10, 1, "E")}
        return self.place("memory", "Counter", loc,
                          {"width": width, "max": "0x%x" % maxval, "ongoal": "wrap",
                           "appearance": "classic", "label": label}, pd, conn)

    def register(self, loc, width, label, conn):
        pd = {"Q": (0, 0, width, "E"), "D": (-30, 0, width, "W"), "CK": (-20, 20, 1, "S"),
              "CLR": (-10, 20, 1, "S"), "EN": (-30, 10, 1, "W")}
        return self.place("memory", "Register", loc,
                          {"width": width, "appearance": "classic", "label": label}, pd, conn)

    def dff(self, loc, label, conn):
        pd = {"D": (-40, 20, 1, "W"), "CK": (-40, 0, 1, "W"), "Q": (0, 0, 1, "E"),
              "NQ": (0, 20, 1, "E"), "R": (-10, 30, 1, "S"), "S": (-30, 30, 1, "S")}
        return self.place("memory", "D Flip-Flop", loc, {"appearance": "classic", "label": label}, pd, conn)

    def rom(self, loc, contents, label, conn):
        pd = {"A": (0, 10, 8, "W"), "D": (240, 60, 8, "E")}
        data = "addr/data: 8 8\n" + "\n".join(
            " ".join("%x" % v for v in contents[i:i + 16]) for i in range(0, len(contents), 16)) + "\n"
        return self.place("memory", "ROM", loc, {"addrWidth": 8, "dataWidth": 8, "contents": data,
                                                 "appearance": "classic", "label": label}, pd, conn)

    def comparator(self, loc, width, label, conn):
        pd = {"A": (-40, -10, width, "W"), "B": (-40, 10, width, "W"), "GT": (0, -10, 1, "E"),
              "EQ": (0, 0, 1, "E"), "LT": (0, 10, 1, "E")}
        return self.place("arith", "Comparator", loc, {"width": width, "mode": "unsigned", "label": label}, pd, conn)

    def subtractor(self, loc, width, label, conn):
        pd = {"A": (-40, -10, width, "W"), "B": (-40, 10, width, "W"), "OUT": (0, 0, width, "E"),
              "BIN": (-20, -20, 1, "N"), "BOUT": (-20, 20, 1, "S")}
        return self.place("arith", "Subtractor", loc, {"width": width, "label": label}, pd, conn)

    def mux2(self, loc, width, label, conn):
        pd = {"I0": (-30, -10, width, "W"), "I1": (-30, 10, width, "W"), "S": (-20, 20, 1, "S"),
              "OUT": (0, 0, width, "E")}
        return self.place("plexers", "Multiplexer", loc, {"width": width, "label": label}, pd, conn)

    def decoder3(self, loc, label, conn):
        pd = {"S": (0, 0, 3, "S")}
        for i in range(8):
            pd["O%d" % i] = (20, -80 + 10 * i, 1, "E")
        return self.place("plexers", "Decoder", loc, {"select": 3, "enable": "false", "label": label}, pd, conn)

    def splitter(self, loc, incoming, ends, facing="east", spacing=2):
        """ends: list of bit lists, e.g. [[0,1,2],[3,4,5]]; returns port names C, E0..En."""
        fan = len(ends)
        m = 1 if facing == "east" else -1
        y0 = -10 * spacing * (fan // 2)
        pd = {"C": (0, 0, incoming, "W" if facing == "east" else "E")}
        attrs = {"facing": facing, "fanout": fan, "incoming": incoming, "appear": "center",
                 "spacing": spacing}
        for i, bits in enumerate(ends):
            pd["E%d" % i] = (20 * m, y0 + 10 * spacing * i, len(bits), "E" if facing == "east" else "W")
            for b in bits:
                attrs["bit%d" % b] = i
        return attrs, pd

    def split(self, loc, incoming, ends, conn, facing="east", spacing=2):
        attrs, pd = self.splitter(loc, incoming, ends, facing, spacing)
        return self.place("wiring", "Splitter", loc, attrs, pd, conn)

    def gate(self, kind, loc, n, conn, width=1, label=""):
        size = 30 if n <= 2 else 50
        if n == 2:
            ys = [-10, 10] if size == 30 else [-20, 20]
        else:
            ys = [-20, 0, 20]
        pd = {"OUT": (0, 0, width, "E")}
        for i, y in enumerate(ys):
            pd["I%d" % i] = (-size, y, width, "W")
        return self.place("gates", kind, loc, {"size": size, "inputs": n, "width": width,
                                               "label": label}, pd, conn)

    def notg(self, loc, conn, label=""):
        pd = {"OUT": (0, 0, 1, "E"), "IN": (-30, 0, 1, "W")}
        return self.place("gates", "NOT Gate", loc, {"label": label}, pd, conn)

    def in_pin(self, loc, label, width, initial=0):
        self.comp("wiring", "Pin", loc, {"type": "input", "width": width, "label": label,
                                         "facing": "east", "initial": "0x%x" % initial,
                                         "labelloc": "north"})
        self.ports.append((loc, "pin:" + label, "P"))
        self.hook(loc, (label, [("E", 20)]), width)

    def out_pin(self, net, loc, width, label):
        """Tunnel 'net' -> short wire -> output pin at loc+30 (body to the east)."""
        self.tunnel(loc, net, width, "E")
        q = (loc[0] + 30, loc[1])
        self.wire(loc, q)
        self.comp("wiring", "Pin", q, {"type": "output", "width": width, "label": label,
                                       "facing": "west", "labelloc": "north"})
        self.ports.append((q, "outpin:" + label, "P"))

    def probe(self, net, loc, width, label):
        self.tunnel(loc, net, width, "E")
        q = (loc[0] + 30, loc[1])
        self.wire(loc, q)
        self.comp("wiring", "Probe", q, {"facing": "west", "radix": "10unsigned", "label": label,
                                         "labelloc": "north"})
        self.ports.append((q, "probe:" + label, "P"))

    def led(self, net, loc, label, color="#f00000"):
        self.tunnel(loc, net, 1, "E")
        q = (loc[0] + 30, loc[1])
        self.wire(loc, q)
        self.comp("io", "LED", q, {"facing": "west", "color": color, "label": label,
                                   "labelloc": "east"})
        self.ports.append((q, "led:" + label, "P"))

    def hexdigit(self, net, loc, label):
        self.comp("io", "Hex Digit Display", loc, {"label": label})
        self.ports.append((loc, "hex:" + label, "P"))
        self.hook(loc, (net, [("S", 20)]), 4)

    # ------------------------------------------------------------ checking
    def lint(self):
        """Mimic Logisim connectivity: wires join at endpoints and at any connection
        point lying on a wire.  Every connected group must hold at most one tunnel
        label / constant and must never join two different nets."""
        parent = {}

        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            parent[find(a)] = find(b)

        cps = set(p for p, _, _ in self.ports) | set(p for p, _, _ in self.points)
        for p, q in self.wires:
            cps.add(p)
            cps.add(q)
        for p, q in self.wires:
            union(p, q)
            xs, ys = sorted((p[0], q[0])), sorted((p[1], q[1]))
            for c in cps:
                if xs[0] <= c[0] <= xs[1] and ys[0] <= c[1] <= ys[1]:
                    union(c, p)
        groups = {}
        for p, owner, pname in self.ports:
            groups.setdefault(find(p), {"ports": [], "labels": set()})["ports"].append((owner, pname))
        for p, kind, label in self.points:
            groups.setdefault(find(p), {"ports": [], "labels": set()})["labels"].add(label)
        problems = []
        for g in groups.values():
            if len(g["labels"]) > 1:
                problems.append("labels shorted together: %s" % sorted(g["labels"]))
            if len(g["ports"]) > 1 and not g["labels"]:
                problems.append("ports joined without a net: %s" % g["ports"])
            owners = [o for o, _ in g["ports"]]
            if len(owners) != len(set(owners)):
                problems.append("two ports of one component shorted: %s" % g["ports"])
        # every tunnel label must appear at least twice (a driver and a reader)
        counts = {}
        for _, kind, label in self.points:
            if kind == "tunnel":
                counts[label] = counts.get(label, 0) + 1
        for label, c in counts.items():
            if c < 2:
                problems.append("tunnel '%s' used only once" % label)
        return problems

    def to_xml(self):
        return '  <circuit name="%s">\n    <a name="circuit" val="%s"/>\n%s\n  </circuit>' % (
            self.name, self.name, "\n".join(self.xml))


# ==========================================================================
# The design
# ==========================================================================
def build(frames, start_init=0, scene_init=0, t_init=None, n_init=None, roi_init=0,
          reset_init=0, test_halt=False):
    T = frames["T"] if t_init is None else t_init
    N = frames["N"] if n_init is None else n_init
    c = Circuit("main")

    c.text((900, 20), "8x8 MOTION DETECTOR  -  frame differencing with noise threshold (T) and alarm threshold (N)", 20)
    c.text((900, 46), "Set RESET=1 then 0, choose SCENE, set START=1, then enable the clock (Ctrl+K).  64 clock cycles = 1 scan.", 13, False)

    # ---------------------------------------------------------------------
    # 1. INPUT & MEMORY  (Member 1)
    # ---------------------------------------------------------------------
    c.text((240, 62), "1. INPUT & MEMORY  (Member 1)")
    c.comp("wiring", "Clock", (130, 120), {"facing": "east", "highDuration": 1, "lowDuration": 1,
                                           "label": "CLK", "labelloc": "north"})
    c.ports.append(((130, 120), "clock", "P"))
    c.hook((130, 120), ("CLK", [("E", 20)]), 1)
    c.in_pin((130, 180), "START", 1, start_init)
    c.in_pin((130, 240), "RESET", 1, reset_init)
    c.in_pin((130, 300), "SCENE", 2, scene_init)
    c.in_pin((130, 360), "T", 8, T)
    c.in_pin((130, 420), "N", 8, N)
    c.in_pin((130, 480), "ROI", 1, roi_init)
    c.text((90, 520), "T = noise threshold, N = alarm count, ROI = count left half only", 11, False)

    # 6-bit pixel address counter 0..63
    c.counter((330, 170), 6, 63, "ADDR_CTR", {
        "Q": "ADDR", "LD": ("const", 0), "UD": ("const", 1), "CT": "ADDR_EN",
        "CK": "CLK", "CLR": ("RESET", [("S", 10), ("E", 40), ("S", 10)])})
    c.text((300, 250), "6-bit pixel address counter (0..63)", 11, False)

    # ROM address = SCENE : ADDR
    c.split((300, 330), 8, [list(range(6)), [6, 7]], {
        "C": "RADDR", "E0": "ADDR", "E1": "SCENE"})
    c.text((300, 370), "ROM address = SCENE(2) : ADDR(6)", 11, False)

    c.rom((470, 70), frames["romA"], "ROM_A_OLD", {"A": "RADDR", "D": "PIX_A"})
    c.text((590, 210), "ROM A = OLD frame (4 scenes x 64 px)", 12)
    c.rom((470, 260), frames["romB"], "ROM_B_NEW", {"A": "RADDR", "D": "PIX_B"})
    c.text((590, 400), "ROM B = NEW frame (4 scenes x 64 px)", 12)

    c.probe("ADDR", (300, 450), 6, "Pixel address")
    c.probe("PIX_A", (480, 450), 8, "Old pixel A")
    c.probe("PIX_B", (660, 450), 8, "New pixel B")


    # ---------------------------------------------------------------------
    # 2. PROCESSING UNIT  (Member 2)
    # ---------------------------------------------------------------------
    c.text((420, 560), "2. PROCESSING UNIT  (Member 2)")
    c.text((220, 590), "|A - B| block", 12)
    c.comparator((220, 640), 8, "A<B ?", {"A": "PIX_A", "B": "PIX_B", "LT": "A_LT_B"})
    c.subtractor((220, 740), 8, "A-B", {"A": "PIX_A", "B": "PIX_B", "OUT": "D_AB",
                                        "BIN": ("const", 0)})
    c.subtractor((220, 860), 8, "B-A", {"A": "PIX_B", "B": "PIX_A", "OUT": "D_BA",
                                        "BIN": ("const", 0)})
    c.mux2((420, 800), 8, "pick", {"I0": "D_AB", "I1": "D_BA", "S": "A_LT_B", "OUT": "DIFF"})
    c.text((420, 900), "MUX: sel=1 (A<B) -> B-A", 11, False)

    c.text((620, 590), "Noise filter", 12)
    c.comparator((620, 660), 8, "DIFF > T ?", {"A": "DIFF", "B": "T", "GT": "CHANGED"})
    c.probe("DIFF", (390, 980), 8, "|A-B|")

    # region of interest: left half = column < 4
    c.text((620, 760), "Region of interest", 12)
    c.comparator((620, 820), 3, "COL < 4 ?", {"A": "COL", "B": ("const", 4), "LT": "LEFT"})
    c.notg((620, 900), {"IN": "ROI", "OUT": "NROI"})
    c.gate("OR Gate", (620, 980), 2, {"I0": "NROI", "I1": "LEFT", "OUT": "ROI_OK"})

    c.text((850, 590), "Count enable", 12)
    c.gate("AND Gate", (850, 660), 3, {"I0": "RUN", "I1": "CHANGED", "I2": "ROI_OK", "OUT": "CNT_EN"})

    c.text((850, 760), "Changed-pixel counter", 12)
    c.counter((850, 820), 8, 255, "COUNT_CTR", {
        "Q": "COUNT", "LD": ("const", 0), "UD": ("const", 1), "CT": "CNT_EN",
        "CK": "CLK", "CLR": ("RESET", [("S", 10), ("E", 40), ("S", 10)])})
    c.split((800, 960), 8, [[0, 1, 2, 3], [4, 5, 6, 7]], {"C": "COUNT", "E0": "CNT_LO", "E1": "CNT_HI"})
    c.hexdigit("CNT_HI", (940, 990), "COUNT hi")
    c.hexdigit("CNT_LO", (1000, 990), "COUNT lo")
    c.probe("COUNT", (700, 1060), 8, "Changed pixels")

    # ---------------------------------------------------------------------
    # 3. CONTROL & ALARM  (Member 3)
    # ---------------------------------------------------------------------
    c.text((1400, 80), "3. CONTROL & ALARM  (Member 3)")
    c.comparator((1200, 150), 6, "ADDR = 63 ?", {"A": "ADDR", "B": ("const", 63), "EQ": "LAST"})
    c.notg((1200, 220), {"IN": "LAST", "OUT": "NLAST"})
    c.gate("AND Gate", (1200, 290), 2, {"I0": "RUN", "I1": "NLAST", "OUT": "ADDR_EN"})
    c.gate("AND Gate", (1200, 360), 2, {"I0": "RUN", "I1": "LAST", "OUT": "RUN_LAST"})
    c.notg((1200, 430), {"IN": "RUN_LAST", "OUT": "N_RL"})

    c.notg((1400, 150), {"IN": "DONE", "OUT": "NDONE"})
    c.gate("OR Gate", (1400, 220), 2, {"I0": "START", "I1": "RUN", "OUT": "S_OR_R"})
    c.gate("AND Gate", (1400, 310), 3, {"I0": "NDONE", "I1": "N_RL", "I2": "S_OR_R", "OUT": "D_RUN"})
    c.gate("OR Gate", (1400, 410), 2, {"I0": "DONE", "I1": "RUN_LAST", "OUT": "D_DONE"})

    c.dff((1600, 150), "RUN", {"D": "D_RUN", "CK": "CLK", "Q": "RUN", "R": "RESET"})
    c.dff((1600, 270), "DONE", {"D": "D_DONE", "CK": "CLK", "Q": "DONE", "R": "RESET"})
    c.text((1580, 350), "RUN  next = !DONE & !(RUN & LAST) & (START | RUN)", 11, False)
    c.text((1580, 368), "DONE next = DONE | (RUN & LAST)", 11, False)

    c.comparator((1560, 470), 8, "COUNT < N ?", {"A": "COUNT", "B": "N", "LT": "CNT_LT_N"})
    c.notg((1760, 470), {"IN": "CNT_LT_N", "OUT": "GE_N"})
    c.gate("AND Gate", (1920, 470), 2, {"I0": "DONE", "I1": "GE_N", "OUT": "ALARM"})
    c.text((1720, 525), "ALARM = DONE & (COUNT >= N)", 11, False)

    c.led("RUN", (1840, 130), "SCANNING", "#00c000")
    c.led("DONE", (1840, 180), "DONE", "#0070f0")
    c.led("ALARM", (1840, 230), "ALARM", "#f00000")
    c.out_pin("ALARM", (1840, 290), 1, "ALARM_OUT")
    c.out_pin("DONE", (1840, 340), 1, "DONE_OUT")
    c.out_pin("COUNT", (1840, 390), 8, "COUNT_OUT")
    if test_halt:
        c.out_pin("DONE", (1960, 560), 1, "halt")
        for r in range(8):   # expose the motion-map rows so the test can check them
            c.out_pin("MAP%d" % r, (2100, 640 + 40 * r), 8, "MAP_ROW%d" % r)

    # ---------------------------------------------------------------------
    # 4. MOTION MAP  (Member 3, optional feature)
    # ---------------------------------------------------------------------
    c.text((1500, 560), "4. MOTION MAP  (8x8 LED matrix, Member 3)")
    c.split((1160, 640), 6, [[0, 1, 2], [3, 4, 5]], {"C": "ADDR", "E0": "COL", "E1": "ROW"})
    c.text((1180, 680), "ADDR = ROW(3) : COL(3)", 11, False)

    def stagger(prefix, n):
        return {"O%d" % i: ("%s%d" % (prefix, i), [("E", 20 if i % 2 == 0 else 70)]) for i in range(n)}

    conn = stagger("R", 8)
    conn["S"] = ("ROW", [("S", 20)])
    c.decoder3((1180, 820), "ROW dec", conn)
    conn = stagger("C", 8)
    conn["S"] = ("COL", [("S", 20)])
    c.decoder3((1180, 990), "COL dec", conn)

    # column one-hot mask; LED matrix shows bit 7 on the LEFT, so column c -> bit 7-c
    c.split((1380, 1000), 8, [[i] for i in range(8)],
            {"C": "COLMASK", **{"E%d" % j: ("C%d" % (7 - j), [("W", 20)]) for j in range(8)}},
            facing="west", spacing=2)
    c.text((1370, 1115), "COLMASK = one-hot column (bit 7 = col 0)", 11, False)

    y0 = 640
    for r in range(8):
        y = y0 + 100 * r
        c.gate("AND Gate", (1560, y), 2, {"I0": "R%d" % r, "I1": "CNT_EN", "OUT": "WE%d" % r})
        c.gate("OR Gate", (1560, y + 40), 2, {"I0": "MAP%d" % r, "I1": "COLMASK", "OUT": "MAPD%d" % r},
               width=8)
        q = c.register((1720, y + 20), 8, "ROW%d" % r, {
            "D": "MAPD%d" % r, "EN": ("WE%d" % r, [("W", 10), ("S", 20), ("W", 10)]),
            "CK": "CLK", "CLR": ("RESET", [("S", 10), ("E", 40), ("S", 10)])})
        # Q -> junction (tunnel) -> LED matrix row input
        qp = q["Q"]
        j = (qp[0] + 20, qp[1])
        c.wire(qp, j)
        c.route(j, [("N", 20)])
        c.tunnel((j[0], j[1] - 20), "MAP%d" % r, 8, "S")
        xr = 1800 + 10 * r
        c.wire(j, (xr, qp[1]))
        ty = y0 + 10 * r
        c.wire((xr, qp[1]), (xr, ty))
        c.wire((xr, ty), (1900, ty))
    c.comp("io", "DotMatrix", (1900, y0), {"inputtype": "row", "matrixcols": 8, "matrixrows": 8,
                                           "persist": 0, "dotshape": "square",
                                           "label": "MOTION MAP", "labelloc": "north"})
    for r in range(8):
        c.ports.append(((1900, y0 + 10 * r), "dotmatrix", "R%d" % r))
    c.text((1950, 740), "red = changed pixel", 11, False)
    return c


def project_xml(circuit):
    return """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<project source="5.0.0" version="1.0">
  This file is intended to be loaded by Logisim-evolution v3.8.0 or later (https://github.com/logisim-evolution/).
  <lib desc="#Wiring" name="0"/>
  <lib desc="#Gates" name="1"/>
  <lib desc="#Plexers" name="2"/>
  <lib desc="#Arithmetic" name="3"/>
  <lib desc="#Memory" name="4"/>
  <lib desc="#I/O" name="5"/>
  <lib desc="#Base" name="6"/>
  <main name="main"/>
  <options>
    <a name="gateUndefined" val="ignore"/>
    <a name="simlimit" val="1000"/>
    <a name="simrand" val="0"/>
  </options>
%s
</project>
""" % circuit.to_xml()


def load_frames():
    with open(os.path.join(ROOT, "rom", "frames.json")) as f:
        return json.load(f)


def main():
    frames = load_frames()
    c = build(frames)
    problems = c.lint()
    if problems:
        print("WIRING PROBLEMS:")
        for p in problems:
            print("  -", p)
        raise SystemExit(1)
    out = os.path.join(ROOT, "logisim", "MotionDetector.circ")
    with open(out, "w") as f:
        f.write(project_xml(c))
    print("wiring check OK -", len(c.ports), "ports,", len(c.wires), "wires")
    print("wrote", out)


if __name__ == "__main__":
    main()
