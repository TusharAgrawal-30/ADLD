# Work split and timeline

## Member 1 — Memory and data (input side)
- Run `python/generate_frames.py`; understand how the 4 scenes are built.
- In the circuit, section **1. INPUT & MEMORY**: Clock, START/RESET/SCENE pins, 6-bit address counter, ROM A, ROM B, address splitter (SCENE:ADDR).
- Practise loading a ROM by hand: right-click ROM → *Load Image…* → `rom/romA_old_frames.hex`.
- Own `rom/scene_tables.txt` and `rom/frames_preview.html` for the demo.
- Viva focus: pixel representation, ROM layout, address counter, the 4 scenes.

## Member 2 — Processing unit (core logic)
- Section **2. PROCESSING UNIT**: comparator A<B, subtractors A−B and B−A, 2:1 MUX → DIFF, comparator DIFF > T, region-of-interest logic, count-enable AND, 8-bit count counter, hex displays.
- Viva focus: why |A−B|, why unsigned subtraction wraps (50 − 52 = 254), how T removes noise.

## Member 3 — Control, alarm and display (output side)
- Section **3. CONTROL & ALARM**: ADDR = 63 comparator, RUN/DONE D flip-flops and their gates, COUNT < N comparator, alarm AND, LEDs.
- Section **4. MOTION MAP**: ROW/COL splitter, two 3-to-8 decoders, 8 row registers with OR feedback, 8×8 LED matrix.
- Viva focus: start/stop/freeze, next-state equations, alarm generation, LED matrix.

## Everyone together
- Block diagram (`docs/block_diagram.svg`), all test runs (`tests/test_results.md`), report (`docs/Report.md`), poster (`poster/Poster_A4.html`).
- Each member rehearses the "6-sentence flow" in `docs/Viva_Prep.md` and can explain any block.

## Timeline

| Phase | When | Target | Status |
|-------|------|--------|--------|
| 1 | Before CIE 1 | Topic, block diagram, abstract (`docs/Abstract.pdf`) | Ready |
| 2 | After CIE 2 | Address counter + ROMs + \|A−B\| block working; start counter and control | Ready (all built) |
| 3 | Before lab CIE | Full circuit, all test scenes, LED matrix, 3–4 page report | Ready (7/7 tests pass) |
| SEE | Final exam | A4 poster (10), live demo (30), viva (10) | Poster + demo script + viva notes ready; rehearse |

**Marks reminder:** Design 12/20, viva 4/20, report 4/20 (internal). A working, well-explained demo matters more than extra features, so rehearse the demo script until it takes under 5 minutes.
