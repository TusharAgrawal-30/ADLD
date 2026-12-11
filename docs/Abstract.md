# PBL Project Abstract (for approval)

**Course:** Analog and Digital Logic Design (ADLD)  **Date:** ____________

| Name | USN | Part of the project |
|------|-----|---------------------|
|  |  | Memory and data (input side) |
|  |  | Processing unit (core logic) |
|  |  | Control, alarm and display (output side) |

## 1. Title
**8×8 Hardware Motion Detector using Frame Differencing in Logisim**

## 2. Introduction and problem statement
A security camera detects motion by comparing the present picture with an earlier one. We propose a digital circuit that does the same for two 8×8 grayscale frames. Each pixel is an 8-bit number (0 = black, 255 = white). The circuit must find which pixels changed and raise an alarm only for real motion: small sensor noise and changes in just one or two pixels must be ignored.

## 3. Objectives
1. Store an old and a new frame in ROM and read all 64 pixels using a 6-bit address counter.
2. Compute the absolute difference |A − B| of each pixel pair.
3. Mark a pixel as changed only if |A − B| > T (noise threshold).
4. Count the changed pixels and raise an alarm if the count is at least N (alarm threshold).
5. Show the count on hex displays and the changed pixels on an 8×8 LED matrix.

## 4. Tools used
| Tool | Purpose |
|------|---------|
| Logisim-evolution 5.0.0 | Designing and simulating the circuit |
| Python 3 | Generating the test frames and ROM images, and checking simulation results |

[PAGE]

## 5. Block diagram

![Block diagram](block_diagram.svg)

## 6. Components used
| Component | Quantity | Use |
|-----------|----------|-----|
| ROM, 256 × 8 bit | 2 | Old frame and new frame (four test scenes each) |
| Counter | 2 | Pixel address (6-bit) and changed-pixel count (8-bit) |
| Comparator | 5 | A < B, difference > T, address = 63, count < N, column < 4 |
| Subtractor, 8-bit | 2 | A − B and B − A |
| Multiplexer 2:1, 8-bit | 1 | Selects the non-negative difference |
| D flip-flop | 2 | RUN and DONE control states |
| Decoder 3-to-8 | 2 | Row and column selection for the motion map |
| Register, 8-bit | 8 | Stores one row of the motion map each |
| AND / OR / NOT gates | 13 / 11 / 5 | Control, alarm and motion-map logic |
| Splitter | 4 | Splitting and joining bus bits |
| Hex digit display | 2 | Changed-pixel count |
| LED / 8×8 LED matrix | 3 / 1 | Scanning, done, alarm / motion map |
| Clock, input pins | 1 / 6 | START, RESET, SCENE, T, N, region of interest |

[PAGE]

## 7. Working
1. RESET clears the counters, flip-flops and motion map. The SCENE input selects one of four test scenes, and START begins the scan.
2. On every clock pulse the address counter selects one pixel. ROM A gives the old value A and ROM B gives the new value B.
3. Both A − B and B − A are calculated. A comparator checks A < B and the multiplexer picks the non-negative result, |A − B|. This is needed because 8-bit unsigned subtraction wraps around (for example, 50 − 52 gives 254).
4. If |A − B| > T, the changed-pixel counter increases by one and the pixel is marked on the LED matrix.
5. After pixel 63, the RUN flip-flop is cleared and the DONE flip-flop is set, so the result stays frozen.
6. The alarm LED turns on if DONE = 1 and count ≥ N.

One subtractor pair and one threshold comparator are reused for all pixels, so a scan takes 64 clock cycles. A fully parallel design would be faster but would need about 64 times the processing hardware.

## 8. Outcomes expected
Default settings: T = 10, N = 8.

| Test scene | Changed pixels | Alarm |
|------------|----------------|-------|
| 0: no change between frames | 0 | OFF |
| 1: only ±2 sensor noise | 0 | OFF |
| 2: two isolated pixels changed | 2 | OFF |
| 3: a 3×3 object moves three columns | 18 | ON |
| Scene 1 with T lowered to 1 | 31 | ON (false alarm, showing why T is needed) |

The project is expected to show how comparators, subtractors, multiplexers, counters, flip-flops, decoders and registers combine into a complete data path with a control unit, and to illustrate the trade-off between speed and hardware.

[SIGN]
