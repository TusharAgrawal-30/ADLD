# 8×8 Motion Detector in Logisim (ADLD PBL)

A digital circuit that detects motion like a security camera. It compares an **old** and a **new** 8×8 grayscale frame pixel by pixel, counts how many pixels changed by more than a noise threshold **T**, and turns on an **ALARM** LED when that count reaches **N**. An 8×8 LED matrix shows a **motion map** of the pixels that changed.

Tested on **Logisim-evolution 5.0.0**. All 7 simulation test cases pass (see [tests/test_results.md](tests/test_results.md)).

## Folder map

| Path | What it is | Owner |
|------|------------|-------|
| `logisim/MotionDetector.circ` | **The circuit. Open this in Logisim-evolution.** | all |
| `python/generate_frames.py` | Builds the old/new frames for the 4 scenes and writes the ROM images | Member 1 |
| `rom/romA_old_frames.hex`, `rom/romB_new_frames.hex` | ROM images (already loaded inside the .circ; use these to reload by hand) | Member 1 |
| `rom/scene_tables.txt` | Every frame as an 8×8 number table, plus \|A−B\| and the expected result | Member 1 |
| `rom/frames_preview.html` | Open in a browser to **see** the frames as images | Member 1 |
| `python/build_circuit.py` | Generates the `.circ` file from the design description | all |
| `python/verify.py` | Runs Logisim headless on all test cases and checks the answers | all |
| `docs/Abstract.pdf` | 3-page abstract for approval and signature (source: `docs/Abstract.md`) | all |
| `docs/Report.pdf` | Final 4-page report (source: `docs/Report.md`) | all |
| `docs/block_diagram.svg` | Block diagram (colour-coded by member) | all |
| `docs/Demo_Script.md` | Step-by-step live demo script | all |
| `docs/Viva_Prep.md` | Viva questions and answers, per member and common | all |
| `docs/Work_Split_and_Timeline.md` | Who builds what, and when | all |
| `docs/Signal_List.md` | Every tunnel/signal name in the circuit and what it means | all |
| `poster/Poster_A4.pdf` | A4 poster, ready to print | all |
| `python/make_poster.py`, `python/make_pdfs.py` | Rebuild the poster and the PDFs after editing | all |

## Run the demo (30 seconds)

1. Open `logisim/MotionDetector.circ` in Logisim-evolution.
2. Pick the **Poke tool** (hand icon). Set **START = 1**.
3. Set **RESET = 1**, choose **SCENE** (0–3), then set RESET back to **0**.
4. **Simulate → Auto-Tick Enabled** (Ctrl+K / ⌘K). Raise the tick frequency to 32 Hz or more so the scan is quick.
5. After 64 clock cycles **DONE** lights up and the result freezes. Read **COUNT** on the hex display, the **ALARM** LED and the **MOTION MAP**.
6. To try another scene: RESET = 1, change SCENE, RESET = 0, and the scan restarts.

| Scene | What happens | COUNT | ALARM |
|-------|--------------|-------|-------|
| 0 | No change | 0 | off |
| 1 | ±2 sensor noise only | 0 | off |
| 2 | Two isolated pixels change | 2 | off |
| 3 | 3×3 object moves 3 columns right | 18 (0x12) | **ON** |
| 1 with T = 1 | Noise is no longer filtered | 31 (0x1F) | **ON** (false alarm) |
| 3 with ROI = 1 | Only the left half (columns 0–3) is counted | 9 | **ON** |

Defaults: **T = 10**, **N = 8**. Both are 8-bit input pins you can poke during the demo.

## Editing the circuit

Open `logisim/MotionDetector.circ` in Logisim-evolution (3.8 or later; the older Logisim 2.7 cannot open it).

| Toolbar tool | Use it to |
|--------------|-----------|
| **Poke** (hand) | Click input pins to change 0/1 while simulating |
| **Edit** (arrow) | Select, move, delete parts and change their properties (left panel) |
| **Wiring** | Draw wires |
| **Text** | Add or change labels |

Add parts from the library tree on the left. Blue tags with the same name are connected (see `docs/Signal_List.md`). Zoom with the +/- buttons at the bottom left, and save with **⌘S / Ctrl+S**.

Once you save your own edits, `build_circuit.py` will not overwrite the file (unless run with `--force`). `verify.py` tests the design in the script, not your hand-edited file, so check edits by running the scenes in Logisim.

## Regenerating everything

```bash
python3 python/generate_frames.py
```

```bash
python3 python/build_circuit.py
```

```bash
python3 python/verify.py
```

`verify.py` needs Logisim-evolution at `/Applications/Logisim-evolution.app`. If yours is elsewhere, pass the launcher path as the first argument.
