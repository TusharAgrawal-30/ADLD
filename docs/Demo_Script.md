# Live demo script (about 5 minutes)

**Before the examiner arrives:** open `logisim/MotionDetector.circ`, choose the Poke tool (hand), set **Simulate → Auto-Tick Frequency** to 32 Hz or higher, and keep `rom/frames_preview.html` open in a browser tab to show the frames as pictures.

**Once:** set START = 1 (it stays 1) and turn Auto-Tick on (Ctrl+K / ⌘K).

**To run a scene:** set RESET = 1, choose SCENE, set RESET = 0. Watch the SCANNING LED; after about 64 ticks DONE_LED lights up and everything freezes.

**Scene 3 map:** the old and new 3×3 positions touch, so they look like one 6×3 rectangle. The left half is the old position, the right half the new one.

| Step | Who talks | Action | What to point at | Say |
|------|-----------|--------|------------------|-----|
| 1 | Member 1 | Show frames_preview.html | Old / new pictures | "Each frame is 64 pixels, 8 bits each. Both ROMs hold all four scenes. The SCENE switch is the top 2 address bits." |
| 2 | Member 1 | SCENE = 0, run | Pixel probes A and B equal | "No change: the two frames are identical, so COUNT stays 0." |
| 3 | Member 2 | SCENE = 1, run | \|A−B\| probe shows 0–2 | "Sensor noise of ±2. The comparator only passes DIFF > T = 10, so COUNT = 0 and there is no alarm." |
| 4 | Member 2 | SCENE = 2, run | COUNT = 02, map shows 2 dots | "Two pixels really changed, but 2 < N = 8, so no alarm. That is why we need N." |
| 5 | Member 3 | SCENE = 3, run | COUNT = 12 hex = 18, ALARM on, map | "The object moved 3 columns. 9 pixels at the old place plus 9 at the new place gives 18 ≥ 8, so the alarm turns on. The map shows both positions." |
| 6 | Member 3 | (still scene 3) | DONE_LED, address probe stuck at 63 | "After pixel 63, DONE = 1 and RUN = 0. The address and count are frozen until RESET." |
| 7 | Member 2 | Poke T to 1, SCENE = 1, RESET 1→0 | COUNT = 1F (31), ALARM on | "Without a proper threshold, plain noise causes a false alarm. This proves T is needed." Then set T back to 10 (0x0A). |
| 8 | Any | ROI = 1, SCENE = 3, RESET 1→0 | COUNT = 9 | "Region of interest: we only watch the left half, so only the old position is counted." |

**Hex reminders:** 0x12 = 18, 0x1F = 31, 0x0A = 10, 0x08 = 8.

**If something looks stuck:** make sure RESET is 0, START is 1 and Auto-Tick is on. If DONE is already 1, press RESET 1 → 0.
