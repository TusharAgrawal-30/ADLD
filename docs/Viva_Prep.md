# Viva preparation

The viva checks each student on their own, so **everyone should read every section**, not only their own.

## The whole flow in 6 sentences (everyone must be able to say this)
1. Two 8×8 frames (old and new) are stored in ROM A and ROM B; each pixel is an unsigned 8-bit number.
2. A 6-bit counter steps the address 0 → 63, one pixel per clock cycle; the 2-bit SCENE switch picks which 64-pixel block of the ROMs is used.
3. The |A − B| unit (comparator + two subtractors + MUX) gives the absolute difference of the two pixels.
4. A comparator marks the pixel as changed if |A − B| > T, and the counter adds 1 for each changed pixel.
5. RUN and DONE flip-flops start the scan, stop it after pixel 63 and freeze the result.
6. ALARM = DONE AND (COUNT ≥ N); the 8×8 LED matrix shows which pixels changed.

---

## Common questions
**Q: Why two thresholds?** T works per pixel and removes sensor noise (small differences everywhere). N works per frame and removes tiny real changes (a reflection, an insect). Only many pixels each changing a lot means real motion.

**Q: Why does the scan take 64 cycles?** We reuse one subtractor pair and one comparator for all 64 pixels (serial / time-multiplexed). A parallel design needs 64 of each and finishes in one cycle. That is the time-vs-hardware trade-off. Plus one cycle for RUN to become 1, so 65 edges in total.

**Q: What is the clock doing?** Every rising edge, the address advances by 1 and (if the pixel changed) the count goes up by 1. Everything between edges is combinational and settles before the next edge.

**Q: How did you choose T = 10 and N = 8?** Noise in our test data is at most ±2 and real edges differ by about 60 or more, so any T between 2 and about 60 separates them; 10 leaves a safety margin. A small real object changes about 18 pixels, while isolated glitches change 1–2, so N = 8 sits between them.

**Q: What are tunnels?** Named connection points in Logisim: two tunnels with the same label are electrically the same wire. We used them to keep the schematic readable.

**Q: What is the maximum count and why 8 bits?** At most 64 pixels can change; 64 needs 7 bits. We used 8 bits so it fits two hex digits and compares directly with the 8-bit N.

---

## Member 1 — Memory and data
**Q: How is a pixel represented?** One unsigned byte: 0 = black, 255 = white, 128 = mid grey. Pixel (row r, column c) is at address 8r + c.

**Q: How are the ROMs loaded?** The Python script writes the values. In Logisim you right-click the ROM → *Load Image…* and pick `rom/romA_old_frames.hex` (format `v3.0 hex words addressed`). In our file they are already embedded.

**Q: Why are the ROMs 256 × 8 and not 64 × 8?** 4 scenes × 64 pixels = 256 bytes. Address = SCENE (2 bits) : ADDR (6 bits). Changing SCENE moves to another 64-byte block instantly.

**Q: How does the address counter know when to stop?** It doesn't by itself; its count-enable is ADDR_EN = RUN · ¬LAST, so it stops at 63 and RUN goes low.

**Q: Describe the 4 test scenes.** 0: identical frames. 1: every pixel ±2 noise. 2: two isolated pixels change (+70, −60). 3: a bright 3×3 object moves from columns 1–3 to 4–6, so 18 pixels change.

**Q: Why does scene 3 give 18 and not 9?** The old position turns back into background (9 pixels change) and the new position becomes bright (9 more pixels change).

---

## Member 2 — Processing unit
**Q: Why do we need the absolute difference?** Motion can make a pixel brighter (B > A) or darker (A > B). Both are changes, so we need the size of the difference, not its sign.

**Q: Why does plain unsigned subtraction fail when B > A?** An 8-bit subtractor works modulo 256. 50 − 52 = −2, which comes out as 254 (1111 1110). That looks like a huge change, so even tiny noise would trigger. (The borrow-out bit is 1 in this case.)

**Q: How does your |A − B| block work?** One subtractor computes A − B, another computes B − A. A comparator outputs A < B, which drives the MUX select: select 0 → A − B, select 1 → B − A. The result is always the non-negative difference.

**Q: Could you do it with one subtractor?** Yes: compute A − B, and if the borrow-out is 1, take the two's complement (invert and add 1). Ours is easier to explain and has the same delay.

**Q: How does the threshold remove noise?** The comparator outputs DIFF > T. With T = 10 every noise difference (0–2) gives 0; real changes (≥ 60) give 1. If we set T = 1 in the demo, noise differences of 2 pass and the count jumps to 31 → false alarm.

**Q: Why must the comparator be in unsigned mode?** In two's-complement mode, 200 would be read as −56 and compared wrongly.

**Q: When exactly does the counter increment?** On a rising clock edge when CNT_EN = RUN · CHANGED · ROI_OK = 1.

---

## Member 3 — Control, alarm and display
**Q: How does scanning start?** With START = 1, DONE = 0: RUN_next = ¬DONE · ¬(RUN·LAST) · (START + RUN) = 1, so RUN is set on the next clock edge.

**Q: How does it stop?** LAST = (ADDR = 63) from a comparator. On the edge where RUN · LAST = 1, the last pixel is counted, RUN_next becomes 0 and DONE_next becomes 1.

**Q: Why does the result freeze?** DONE stays 1 (DONE_next = DONE + …), and ¬DONE forces RUN to 0, so neither counter is enabled. The address stays at 63 because ADDR_EN = RUN · ¬LAST = 0. Only RESET clears it.

**Q: Why is the alarm ANDed with DONE?** So it shows only the final result. Without DONE the alarm could flash on mid-scan, and a partial count is meaningless.

**Q: How do you get COUNT ≥ N from a comparator?** The comparator gives COUNT < N; a NOT gate gives COUNT ≥ N.

**Q: Are the flip-flops synchronous?** D input and state change on the rising edge (synchronous). RESET goes to the asynchronous reset input, so it clears immediately.

**Q: How does the LED matrix work?** ADDR splits into ROW (bits 5–3) and COL (bits 2–0). Two 3-to-8 decoders make one-hot signals. Row r's register is written when R_r · CNT_EN = 1, and it loads its old value OR the one-hot column mask, so the changed pixel's bit is set and earlier bits are kept. The 8 registers feed the matrix rows.

**Q: Why is column c wired to bit 7 − c?** Logisim's LED matrix draws bit 7 of each row on the left, and we want column 0 on the left.

---

## Possible "what if" questions
- **Bigger image (e.g. 16×16)?** 8-bit address counter, ROMs 4× larger, count up to 256 needs 9 bits; the processing unit is unchanged — only time grows (256 cycles).
- **Faster?** Process 2 or 4 pixels per cycle with 2 or 4 copies of the processing unit (more hardware, fewer cycles).
- **Real camera?** Replace ROM B with a RAM written by the camera; in continuous mode copy the new frame into the old-frame RAM after each scan.
- **Motion direction?** Count changed pixels in the left and right halves for old-only vs. new-only pixels; whichever side gains brightness is the direction of travel.
