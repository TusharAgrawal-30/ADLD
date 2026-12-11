# Signal list (tunnel names in MotionDetector.circ)

In Logisim, two tunnels with the same label are the same wire. This table lists every label.

| Signal | Width | Driven by | Meaning |
|--------|-------|-----------|---------|
| CLK | 1 | Clock | System clock; everything changes on its rising edge |
| START | 1 | input pin | 1 = begin a scan (needs DONE = 0) |
| RESET | 1 | input pin | 1 = clear address, count, RUN, DONE and motion map (asynchronous) |
| SCENE | 2 | input pin | Selects scene 0–3 (top two ROM address bits) |
| T | 8 | input pin (default 10) | Noise threshold: a pixel counts only if \|A−B\| > T |
| N | 8 | input pin (default 8) | Alarm threshold: alarm if COUNT ≥ N |
| ROI | 1 | input pin | Region of interest: 1 = count only columns 0–3 |
| ADDR | 6 | address counter | Current pixel number 0–63 (= row×8 + col) |
| ADDR_EN | 1 | RUN & !LAST | Lets the address counter step; stops it at 63 so the result freezes |
| RADDR | 8 | splitter | ROM address = SCENE : ADDR |
| PIX_A / PIX_B | 8 | ROM A / ROM B | Old pixel / new pixel |
| A_LT_B | 1 | comparator | 1 when A < B (unsigned) |
| D_AB / D_BA | 8 | subtractors | A−B and B−A |
| DIFF | 8 | 2:1 MUX | \|A−B\| (picks B−A when A<B) |
| CHANGED | 1 | comparator | DIFF > T |
| COL / ROW | 3 | splitter | ADDR bits 2–0 / bits 5–3 |
| LEFT | 1 | comparator | COL < 4 |
| NROI / ROI_OK | 1 | NOT / OR | ROI_OK = !ROI \| LEFT |
| CNT_EN | 1 | 3-input AND | RUN & CHANGED & ROI_OK: count this pixel |
| COUNT | 8 | count counter | Number of changed pixels so far |
| CNT_LO / CNT_HI | 4 | splitter | Hex digits of COUNT |
| LAST | 1 | comparator | ADDR = 63 |
| NLAST, RUN_LAST, N_RL | 1 | gates | !LAST, RUN&LAST, !(RUN&LAST) |
| NDONE, S_OR_R | 1 | gates | !DONE, START\|RUN |
| D_RUN | 1 | 3-input AND | Next RUN = !DONE & !(RUN&LAST) & (START\|RUN) |
| D_DONE | 1 | OR | Next DONE = DONE \| (RUN&LAST) |
| RUN / DONE | 1 | D flip-flops | Scanning / finished |
| CNT_LT_N, GE_N | 1 | comparator, NOT | COUNT < N, COUNT ≥ N |
| ALARM | 1 | AND | DONE & GE_N |
| R0–R7 / C0–C7 | 1 | 3-to-8 decoders | One-hot row / column of the current pixel |
| COLMASK | 8 | splitter | One-hot column mask (bit 7 = column 0, because the LED matrix shows bit 7 on the left) |
| WE0–WE7 | 1 | AND | Write row r of the map: R_r & CNT_EN |
| MAP0–MAP7 | 8 | row registers | Stored motion map rows, drive the LED matrix |
| MAPD0–MAPD7 | 8 | 8-bit OR | MAP_r \| COLMASK (sets one more bit in the row) |
