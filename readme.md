# PULSE // Generative EDM Studio

A generative EDM music studio and MIDI engine built for live performance and seamless **Ableton Live** integration.

This repository includes two ways to generate music:
1. **Interactive Web Studio (`pulse_edm_studio.html`)** — A browser-based generative synth, radial ring visualizer, mouse-driven XY performance pad, live WebMIDI streamer, and one-click `.mid` exporter.
2. **Python CLI Generator (`gen.py`)** — A deterministic, seeded command-line MIDI generator that outputs full multi-track arrangements and individual stems ready to drag into any DAW.

---

## Features

### Web Studio (`pulse_edm_studio.html`)
- **10 EDM Genres:** House, Techno, Trance, Psytrance, DnB, Dubstep, Trap, Breaks, Garage, and Electro—each with authentic BPM ranges, drum grooves, basslines, and chord styles.
- **Music Theory Engine:** All 12 keys and 9 modes (Minor, Major, Dorian, Phrygian, Lydian, Mixolydian, Harmonic Minor, Phrygian Dominant, Locrian) with deterministic seeded generation.
- **Built-In Club Synth:** Multi-oscillator Web Audio engine with hot-swappable **Sound Kits**, BPM-synced sidechain pumping, stereo reverb, dotted-8th ping-pong delay, and soft-clipper saturation.
- **Interactive Radial Visualizer:** 4 concentric stem rings (Drums, Bass, Chords, Lead) with click/drag playhead scrubbing, reactive visuals, and per-stem Mute/Solo controls.
- **XY Performance Pad:**
  - **X-Axis:** Sweeps the master low-pass filter (120Hz–18kHz) and broadcasts live **MIDI CC #74** to Ableton.
  - **Y-Axis:** Dynamically strips down or builds up track energy in real time.
- **Ableton Ready:** Stream live notes + CC over **WebMIDI**, or export binary `.mid` files (full track or individual stems).

### Python CLI (`gen.py`)
- Generates full multi-track `track.mid` plus isolated `stems/` (`drums.mid`, `bass.mid`, `chords.mid`, `lead.mid`).
- Overwrites output files on each run for fast drag-and-drop iteration in your DAW.
- Supports custom seeds, genre/key/mode locks, velocity humanization, MIDI CC modulation, pitch-bend glides, transposition, gate scaling, and `--watch` mode.

---

## System Requirements

### For the Web Studio
- **Browser:** Google Chrome or Microsoft Edge (required for WebMIDI support).
- **Local Server (for WebMIDI):** Python 3.8+ (or any local HTTP server) to serve the app on `http://localhost:8000`.

### For the Python CLI
- **Python:** 3.8 or higher.
- **Dependencies:** `mido` (installed via `pip`).

### For Live Ableton Integration (Optional)
- **DAW:** Ableton Live (or any DAW supporting multi-channel MIDI input).
- **Virtual MIDI Port:**
  - **Windows:** [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) (requires administrator rights to install the virtual MIDI driver)
  - **macOS:** Built-in **IAC Driver** (via Audio MIDI Setup)

---

## Quick Start

### 1. Run the Web Studio (`pulse_edm_studio.html`)

Clone the repository and start a local server so Chrome/Edge allows WebMIDI access:

```bash
git clone https://github.com/drae7299/Hackathon.git
cd Hackathon
python -m http.server 8000
```

Open **Chrome** or **Edge** and go to:
`http://localhost:8000/pulse_edm_studio.html`

> **Note:** If you only want to use the built-in browser synth and `.mid` export (without live WebMIDI), you can double-click `pulse_edm_studio.html` to open it directly.

### 2. Run the Python CLI (`gen.py`)

Install `mido`:

```bash
pip install mido
```

Generate a completely random track:

```bash
python gen.py
```

Useful CLI options:

```bash
python gen.py --genre dnb                      # Force a genre, randomize everything else
python gen.py --seed 42190                     # Recreate a specific track
python gen.py --key F# --mode phrygian --bpm 140
python gen.py --cc --bend --humanize 1.2       # Add filter CC sweeps and pitch glides
python gen.py --list                           # List all genres, keys, modes, and styles
```

---

## Ableton Live Setup

### Option A: Drag & Drop (Fastest)
1. Click **Export `.mid`** in the Web Studio (saves to your `Downloads` folder) or run `python gen.py` (saves `track.mid` and `stems/` in your project folder).
2. Drag `track.mid` into Ableton's Arrangement View and select **Yes** to split it into separate MIDI tracks.
3. Drop your favorite synths and a Drum Rack onto the tracks and set Ableton's project BPM to match the generated tempo.

---

### Option B: Live MIDI Streaming (loopMIDI + Ableton Routing)

#### Step 1: Create and Name the Virtual Port in loopMIDI (Windows)
1. Download and install [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html).
2. Launch **loopMIDI** from your Start menu.
3. At the bottom-left of the loopMIDI window, click the **New port-name** text field and type:
   ```text
   GenPort
   ```
   *(You can technically use any name, as long as you select the exact same name in both Chrome and Ableton—`GenPort` is recommended to match this guide.)*
4. Click the **`+`** button in the bottom-left corner to create the port.
5. Confirm **`GenPort`** appears in the main list with a `0` next to it (total MIDI data transferred).
6. **Keep loopMIDI running in the background.** Clicking the `X` minimizes it to your Windows system tray (near the clock), which is fine—just do not right-click and **Exit** it.

> **macOS Users:** Skip loopMIDI. Open **Audio MIDI Setup → Window → Show MIDI Studio → IAC Driver**, check **Device is online**, click `+` under Ports, and name it `GenPort`.

---

#### Step 2: Enable `GenPort` in Ableton Preferences
1. Open **Ableton Live**. *(Important: If Ableton was already open when you created `GenPort`, completely close and reopen Ableton so it scans for the new port.)*
2. Open Preferences via **Options → Preferences** (`Ctrl + ,` on Windows / `Cmd + ,` on Mac).
3. Click the **Link, Tempo & MIDI** tab on the left.
4. Ignore the **Control Surface** dropdowns at the top and scroll down to the **Input Ports** table at the bottom.
5. Find **`GenPort`** under **Input Ports** and check both boxes:
   - **Track** — allows Ableton tracks to receive MIDI notes from PULSE.
   - **Remote** — allows Ableton knobs/filters to be mapped to the XY Pad (CC #74).
6. Close Preferences.

---

#### Step 3: Route 4 MIDI Tracks in Ableton
1. Create **4 MIDI tracks** (`Ctrl + Shift + T` four times) and rename them **Bass**, **Chords**, **Lead**, and **Drums**.
2. Drop an instrument onto each track (e.g., a bass synth, poly synth, lead synth, and a **Drum Rack** on the Drums track).
3. Make sure the **I-O** (In/Out) routing section is visible in Ableton (click the small **`I-O`** button on the far right side of the Ableton window if you don't see `MIDI From`).
4. On **each** of the 4 tracks:
   - Set **MIDI From** to **`GenPort`**.
   - Set the **Channel** dropdown (directly underneath `MIDI From`) to the matching channel in the table below.
   - Set **Monitor** to **`In`** (highlighted blue) so the track listens to live MIDI continuously without needing to stay record-armed.

| Track | MIDI From | MIDI Channel | Monitor | Recommended Instrument |
| :--- | :--- | :--- | :--- | :--- |
| **Bass** | `GenPort` | **Ch. 1** | `In` | Bass Synth / Sub / Reese |
| **Chords** | `GenPort` | **Ch. 2** | `In` | Poly Synth / Pad / Keys |
| **Lead** | `GenPort` | **Ch. 3** | `In` | Lead Synth / Pluck |
| **Drums** | `GenPort` | **Ch. 10** | `In` | Drum Rack (808 / 909 Core Kit) |

---

#### Step 4: Connect PULSE in Chrome / Edge
1. Make sure your local server is running (`python -m http.server 8000`) and open `http://localhost:8000/pulse_edm_studio.html` in Chrome or Edge.
2. When prompted by the browser to allow MIDI device access, click **Allow**. *(If `GenPort` does not appear in the dropdown, hard-refresh with `Ctrl + Shift + R` or restart Chrome.)*
3. In the PULSE output panel, switch the audio output mode to **Ableton MIDI** (or **Both** to hear the browser synth alongside Ableton).
4. Select **`GenPort`** from the MIDI port dropdown and hit **Play**.
5. The yellow MIDI indicator square in the top-right corner of Ableton should flash, and all 4 tracks should play.

---

#### Step 5: Map the XY Pad to an Ableton Filter (Optional)
1. Press `Ctrl + M` (Windows) or `Cmd + M` (Mac) in Ableton to enter **MIDI Map Mode** (mappable parameters turn blue).
2. Click the **Filter Frequency** knob on your Bass or Lead synth (or an Auto Filter on your Master track).
3. Drag the **XY Pad** left and right in PULSE—Ableton will automatically bind **CC #74** to that knob.
4. Press `Ctrl + M` / `Cmd + M` again to exit MIDI Map Mode.

---

## Drum Rack Mapping & Troubleshooting (Channel 10)

PULSE outputs standard **General MIDI (GM)** drum notes on **Channel 10**. Most stock Ableton kits (like **808 Core Kit** or **909 Core Kit**) are already mapped to these exact notes:

| Pad Note | MIDI # | Drum Sound |
| :--- | :--- | :--- |
| **C1** | 36 | Kick |
| **D1** | 38 | Snare |
| **D#1** | 39 | Clap |
| **F#1** | 42 | Closed Hi-Hat |
| **A#1** | 46 | Open Hi-Hat |
| **C#2** | 49 | Crash |
| **A1 / B1 / D2** | 45 / 47 / 50 | Toms (fills) |
| **C#1 / F#2 / A#3 / G#2 / D#3** | 37 / 54 / 70 / 56 / 75 | Extra Percussion |

**If your Drum Rack is silent or hitting the wrong sounds:**
- **Check the yellow MIDI dot:** Look to the left of the Drum Rack device while PULSE is playing. If the yellow dot is not flashing, re-check that the track's **MIDI From** is `GenPort`, channel is **Ch. 10**, and **Monitor** is **In**.
- **Check the C1–D#2 bank:** Scroll the Drum Rack's 4x4 pad grid to the **C1–D#2** octave. If empty pads are flashing yellow, either drag your kick/snare/clap/hat samples onto those flashing pads, or load a standard **808/909 Core Kit**.
- **Octave offset fix:** If your custom kit is mapped an octave too high or too low, drop Ableton's **Pitch** MIDI effect in front of the Drum Rack and set it to `+12` or `-12`.

---

## Project Structure

```text
.
├── pulse_edm_studio.html   # Standalone interactive web studio (Synth, Visualizer, WebMIDI, Export)
├── gen.py                  # Python CLI generative MIDI engine
└── README.md               # Documentation
```