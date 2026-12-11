# Hardware Motion Detector for 8×8 Grayscale Frames

**Course:** Analog and Digital Logic Design (ADLD), Project-Based Learning
**Tool:** Logisim-evolution 5.0.0  **Team:** Member 1, Member 2, Member 3 *(add names and USNs)*

---

## 1. Problem statement
Security cameras detect motion by comparing a new picture with an older one. We built this as a digital circuit. Two 8×8 grayscale frames ("old" and "new", 8 bits per pixel, 0 = black, 255 = white) are stored in ROM. The circuit must:

- compute the absolute difference |A − B| for each of the 64 pixels,
- treat a pixel as **changed** only if |A − B| > **T** (this rejects sensor noise),
- count the changed pixels and raise an **ALARM** only if the count ≥ **N** (this rejects tiny, irrelevant changes),
- optionally show which pixels changed on an 8×8 LED matrix.

## 2. Objectives
1. Store test scenes in ROM and scan them with a 6-bit address counter.
2. Build an absolute-difference unit that works for both A ≥ B and A < B.
3. Filter noise with a threshold comparator and count changed pixels.
4. Design start/stop control that stops after the last pixel and freezes the result.
5. Generate the alarm and display a motion map.
6. Prove correctness with four test scenes plus extra cases.

## 3. Components used

| Block | Logisim components | Qty |
|-------|-------------------|-----|
| Inputs | Clock, input pins (START, RESET, SCENE, T, N, ROI) | 1 + 6 |
| Frame memory | ROM 256 × 8 (ROM A old, ROM B new) | 2 |
| Address | Counter 6-bit, splitters | 1 |
| \|A − B\| unit | Comparator 8-bit, Subtractor 8-bit, 2:1 Multiplexer 8-bit | 1 + 2 + 1 |
| Noise filter | Comparator 8-bit (DIFF > T) | 1 |
| Counting | Counter 8-bit, Hex digit display | 1 + 2 |
| Control | D flip-flops (RUN, DONE), Comparator 6-bit (ADDR = 63), AND/OR/NOT gates | 2 + 1 + 8 |
| Alarm | Comparator 8-bit (COUNT < N), NOT, AND, LEDs | 1 + 1 + 1 + 3 |
| Region of interest | Comparator 3-bit (COL < 4), NOT, OR | 3 |
| Motion map | 3-to-8 Decoder, 8-bit Register, 8-bit OR, AND, LED matrix 8×8 | 2 + 8 + 8 + 8 + 1 |

## 4. Block diagram

![Block diagram](block_diagram.svg)

**Data path:** ADDR (6 bits) and SCENE (2 bits) form the 8-bit ROM address, so both ROMs hold all four scenes (scene k at addresses 64k to 64k+63). ROM A gives pixel A (old), ROM B gives pixel B (new). The |A − B| unit produces DIFF, the noise comparator outputs CHANGED = (DIFF > T), and the counter adds 1 on every clock edge where RUN · CHANGED is 1.

## 5. Design details

### 5.1 Memory and pixel representation (Member 1)
Frames are made by `python/generate_frames.py`. The background is a smooth gradient (values 40–166); the moving object is a bright 3×3 block (value 230). Pixel (r, c) is stored at address 8r + c. The SCENE switch supplies the top two address bits, so changing scene needs no ROM reload.

| Scene | Old vs new frame | Purpose |
|-------|------------------|---------|
| 0 | Identical | Baseline: nothing should count |
| 1 | Every pixel changed by −2…+2 (seeded random) | Shows that T filters noise |
| 2 | Two isolated pixels changed by +70 and −60 | Shows that N ignores tiny changes |
| 3 | 3×3 object moved from columns 1–3 to columns 4–6 | Real motion: 9 + 9 = 18 pixels change |

### 5.2 Absolute difference (Member 2)
An 8-bit unsigned subtractor computes A − B modulo 256. If B > A the result wraps around: for example 50 − 52 gives 254, not −2, which would look like a huge change. So the circuit computes **both** A − B and B − A, and a comparator (A < B) drives the select line of a 2:1 MUX that picks the non-negative one:

DIFF = (A < B) ? (B − A) : (A − B) = |A − B|

### 5.3 Noise filter and counter (Member 2)
A comparator in unsigned mode outputs CHANGED = (DIFF > T). With T = 10, the ±2 noise of scene 1 never passes, but a real edge (difference ≥ 64 in scene 3) always does. The 8-bit counter's enable input is CNT_EN = RUN · CHANGED · ROI_OK. COUNT is shown on two hex digits and on a decimal probe.

### 5.4 Control: RUN, DONE and freezing (Member 3)
Two D flip-flops hold the state. LAST = (ADDR = 63).

- **RUN**ₙₑₓₜ = ¬DONE · ¬(RUN · LAST) · (START + RUN)
- **DONE**ₙₑₓₜ = DONE + RUN · LAST
- **ADDR_EN** = RUN · ¬LAST

On the first clock edge after START = 1, RUN becomes 1. The address counter then steps 0 → 63, one pixel per cycle. On the edge where ADDR = 63, pixel 63 is counted, RUN goes to 0 and DONE goes to 1. Because ADDR_EN = 0 at ADDR = 63, and RUN can never become 1 again while DONE = 1, the address, count and alarm **freeze** until RESET. RESET asynchronously clears both counters, both flip-flops and the motion map.

### 5.5 Alarm (Member 3)
A comparator gives COUNT < N, a NOT gate turns it into COUNT ≥ N, and an AND gate with DONE gives ALARM = DONE · (COUNT ≥ N). Gating with DONE means the alarm only shows the final, complete result, never a half-finished count.

### 5.6 Motion map (Member 3)
ADDR is split into ROW (bits 5–3) and COL (bits 2–0). Two 3-to-8 decoders turn them into one-hot signals. For row r, the write enable is WE_r = R_r · CNT_EN, and the row register loads MAP_r OR COLMASK, so it sets one more bit each time a changed pixel is found in that row. The eight 8-bit registers drive an 8×8 LED matrix in row mode. The LED matrix shows bit 7 on the left, so column c is wired to bit 7 − c.

### 5.7 Extra features (innovation)
- **Adjustable sensitivity:** T and N are 8-bit input pins (defaults 10 and 8), so sensitivity can be changed live.
- **Region of interest:** with ROI = 1, only pixels in columns 0–3 are counted (comparator COL < 4).
- **Alarm latch:** the alarm stays on after the scan until RESET, because DONE and COUNT are frozen.

## 6. Results
The circuit was simulated in Logisim-evolution 5.0.0 for every case. `python/verify.py` runs Logisim headless and compares the circuit's final outputs with a Python reference model.

| Case | T | N | Expected count | Circuit count | Alarm | Result |
|------|---|---|----------------|---------------|-------|--------|
| Scene 0 — no motion | 10 | 8 | 0 | 0 | off | PASS |
| Scene 1 — noise only | 10 | 8 | 0 | 0 | off | PASS |
| Scene 2 — small change | 10 | 8 | 2 | 2 | off | PASS |
| Scene 3 — real motion | 10 | 8 | 18 | 18 | **ON** | PASS |
| Scene 1, T = 1 | 1 | 8 | 31 | 31 | **ON** (false alarm) | PASS |
| Scene 3, ROI = left half | 10 | 8 | 9 | 9 | **ON** | PASS |
| Scene 3, N = 20 | 10 | 20 | 18 | 18 | off | PASS |

In every case the motion map also matched the expected pixels exactly. For scene 3 it shows two 3×3 blocks side by side (one 6×3 rectangle): the old position (columns 1–3) and the new position (columns 4–6) of the object.

**Key observation:** lowering T to 1 makes the noise-only scene count 31 pixels and trigger a false alarm. This shows why the threshold T is needed. Similarly, scene 2 has real but tiny changes (count 2 < N), which shows why N is needed.

**Timing:** one scan takes 64 clock cycles (plus one cycle for RUN to start), because a single subtractor pair and comparator are reused for all pixels. A parallel version would finish in 1 cycle but need 64 times the hardware.

## 7. Skills acquired
- Representing images as arrays of unsigned binary numbers, and loading ROMs from image files
- Unsigned arithmetic: why subtraction wraps around, and how to build an absolute-difference unit
- Using comparators, multiplexers, decoders and splitters as building blocks
- Designing a small control unit (start / run / done) with flip-flops and next-state equations
- Datapath vs. control-unit thinking, and the time-versus-hardware trade-off
- Systematic testing with prepared test vectors and a reference model
- Teamwork: dividing a design into blocks with clean interfaces (named signals)

## 8. Conclusion
The circuit correctly separates real motion from sensor noise and tiny changes, using two thresholds: T per pixel and N per frame. Reusing one processing unit over 64 clock cycles keeps the hardware small and easy to explain. Future work: a continuous mode that copies the new frame into a RAM as the next old frame, motion-direction detection by comparing the left/right halves of the map, and a camera interface that feeds real images.
