# Synopsis — Phase 1 (before CIE 1)

**Title:** Hardware Motion Detector for 8×8 Grayscale Frames using Frame Differencing
**Tool:** Logisim-evolution  **Team:** 3 members

## 1. Introduction
Security cameras decide that "something moved" by comparing the current picture with an earlier one. If enough pixels changed by a large enough amount, they raise an alert. We build this idea as a digital circuit in Logisim. Two 8×8 grayscale images (an old and a new frame, each pixel an 8-bit value from 0 = black to 255 = white) are stored in ROM. The circuit scans the frames one pixel at a time, finds the absolute difference, and decides whether there was real motion.

## 2. Problem statement
Design a sequential digital circuit that reads two stored 8×8 frames, computes |A − B| for each of the 64 pixel pairs, counts the pixels whose difference exceeds a threshold T, and lights an alarm LED when the count reaches a second threshold N. Small sensor noise must not trigger the alarm, and neither should a change in only one or two pixels.

## 3. Objectives
1. Store test frames in ROM and step through all 64 pixels with a 6-bit address counter.
2. Build an absolute-difference unit from a comparator, two subtractors and a multiplexer.
3. Filter noise with a pixel threshold comparator (|A − B| > T).
4. Count changed pixels and show the count on a hex display.
5. Build start/stop control (RUN and DONE flip-flops) that stops after pixel 63 and freezes the result.
6. Generate an alarm when count ≥ N, and show a motion map on an 8×8 LED matrix.
7. Verify the design with four test scenes: no motion, noise only, small change and real motion.

## 4. Requirements
**Software:** Logisim-evolution (3.8 or later; tested on 5.0.0), Python 3 (to generate the frames).
**Logisim components:** Clock, input pins, ROM (256×8) ×2, Counter ×2, Comparator ×6, Subtractor ×2, Multiplexer, D flip-flops ×2, AND/OR/NOT gates, Splitters, 3-to-8 Decoders ×2, Registers ×8, Hex digit displays ×2, LEDs, LED matrix.
**Inputs:** START, RESET, SCENE (2 bits), T (8 bits), N (8 bits), ROI.
**Outputs:** COUNT (hex display), ALARM LED, DONE LED, RUN LED, 8×8 motion map.

## 5. Design trade-off
We reuse **one** subtractor pair and **one** threshold comparator for all 64 pixels, so a full scan takes 64 clock cycles. A fully parallel design would need 64 copies of each and finish in one cycle, but would be far too large to build and explain. This is the classic **time vs. hardware** (serial vs. parallel) trade-off.

## 6. Deliverables
- Working Logisim circuit (`logisim/MotionDetector.circ`) with four selectable test scenes
- Python script that generates the frames and ROM images
- Block diagram, 3–4 page report, A4 poster
- Live demonstration and viva

## 7. Block diagram
See `docs/block_diagram.svg`.
