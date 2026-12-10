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
- **Browser:** Google Chrome or Microsoft Edge (recommended for full WebMIDI and Web Audio support).
- **Local Server (for WebMIDI):** Python 3.8+ (or any local HTTP server) to serve the app on `http://localhost:8000`.

### For the Python CLI
- **Python:** 3.8 or higher.
- **Dependencies:** `mido` (installed via `pip`).

### For Live Ableton Integration (Optional)
- **DAW:** Ableton Live (or any DAW supporting multi-channel MIDI input).
- **Virtual MIDI Port:**
  - **Windows:** [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)
  - **macOS:** Built-in **IAC Driver** (via Audio MIDI Setup)

---

## Quick Start

### 1. Run the Web Studio (`pulse_edm_studio.html`)

Clone the repository and start a local server so Chrome/Edge allows WebMIDI access:

```bash
git clone [https://github.com/drae7299/Hackathon.git](https://github.com/drae7299/Hackathon.git)
cd Hackathon
python -m http.server 8000