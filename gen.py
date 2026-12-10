"""
Generative EDM MIDI -> Ableton

Every run rolls a new genre, key, mode, BPM, drum groove, bass line, chords,
hats, lead motif, swing and arrangement. Output always overwrites the same files,
so you can keep dragging track.mid (or the stems) into Ableton.

    python gen.py                      # total chaos
    python gen.py --genre dnb          # force a genre, everything else random
    python gen.py --seed 1234          # recreate a run you liked
    python gen.py --list               # list genres, keys, modes, and styles
    python gen.py --meta               # also write JSON metadata alongside MIDI
    python gen.py --from-meta track.json
    python gen.py --watch 3            # regenerate every 3 seconds until Ctrl+C
    python gen.py --humanize 1.5 --cc  # extra velocity feel + filter CC modulation
    python gen.py --bend --fill-density 0.8
    python gen.py --solo bass          # isolate just the bass stem
    python gen.py --transpose -5       # shift bass, chords, and lead down 5 semitones
    python gen.py --gate 0.6           # tighten note gate lengths
"""
import argparse
import json
import math
import os
import random
import time

import mido

TPB = 480
STEP = TPB // 4  # one 16th note

KEYS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MODES = {
    "minor":             [0, 2, 3, 5, 7, 8, 10],
    "major":             [0, 2, 4, 5, 7, 9, 11],
    "dorian":            [0, 2, 3, 5, 7, 9, 10],
    "phrygian":          [0, 1, 3, 5, 7, 8, 10],
    "lydian":            [0, 2, 4, 6, 7, 9, 11],
    "mixolydian":        [0, 2, 4, 5, 7, 9, 10],
    "harmonic_minor":    [0, 2, 3, 5, 7, 8, 11],
    "phrygian_dominant": [0, 1, 4, 5, 7, 8, 10],
    "locrian":           [0, 1, 3, 5, 6, 8, 10],
}

FOUR = [[0, 4, 8, 12]]

GENRES = {
    "house": dict(
        bpm=(118, 128), modes=["minor", "dorian", "mixolydian", "major", "lydian"],
        kicks=FOUR, snares=[[4, 12]], hats=["offbeat", "sixteenths", "euclid"],
        bass=["offbeat", "syncopated", "rolling"], chords=["stab", "offstab", "sustain", "arp"],
        swing=(0, 30), lead=(0.15, 0.45), mutate=False, ghost=False),
    "techno": dict(
        bpm=(126, 142), modes=["minor", "phrygian", "locrian", "harmonic_minor", "dorian"],
        kicks=FOUR, snares=[[4, 12], [12], []], hats=["sixteenths", "euclid", "offbeat"],
        bass=["rolling", "offbeat", "syncopated", "sub"], chords=["none", "stab", "sustain"],
        swing=(0, 15), lead=(0.10, 0.35), mutate=False, ghost=False),
    "trance": dict(
        bpm=(134, 142), modes=["minor", "harmonic_minor", "phrygian", "major", "lydian"],
        kicks=FOUR, snares=[[4, 12]], hats=["offbeat"],
        bass=["rolling"], chords=["arp", "sustain", "stab"],
        swing=(0, 0), lead=(0.45, 0.75), mutate=False, ghost=False),
    "psytrance": dict(
        bpm=(140, 148), modes=["phrygian", "phrygian_dominant", "minor", "harmonic_minor"],
        kicks=FOUR, snares=[[4, 12], []], hats=["offbeat"],
        bass=["rolling"], chords=["none", "arp"],
        swing=(0, 0), lead=(0.40, 0.70), mutate=False, ghost=False),
    "dnb": dict(
        bpm=(170, 178), modes=["minor", "phrygian", "dorian", "harmonic_minor", "locrian"],
        kicks=[[0, 10], [0, 10, 11], [0, 6, 10], [0, 7, 10], [0, 2, 10]], snares=[[4, 12]],
        snare_notes=[[38]], hats=["sixteenths", "euclid", "sparse"],
        bass=["reese", "syncopated", "sub"], chords=["sustain", "none", "stab", "offstab"],
        swing=(0, 20), lead=(0.15, 0.40), mutate=True, ghost=True),
    "dubstep": dict(
        bpm=(138, 146), modes=["minor", "phrygian", "harmonic_minor", "locrian"],
        kicks=[[0], [0, 10], [0, 7], [0, 3, 10]], snares=[[8]], snare_notes=[[38], [38, 39]],
        hats=["euclid", "sparse", "rolls"], bass=["wobble", "sub"], chords=["none", "sustain"],
        swing=(0, 10), lead=(0.05, 0.25), mutate=False, ghost=False),
    "trap": dict(
        bpm=(130, 160), modes=["minor", "phrygian", "harmonic_minor", "dorian"],
        kicks=[[0, 7, 10], [0, 3, 10, 13], [0, 6, 11]], snares=[[8]], snare_notes=[[38], [39], [38, 39]],
        hats=["rolls"], bass=["sub"], chords=["sustain", "stab", "none"],
        swing=(0, 0), lead=(0.10, 0.30), mutate=False, ghost=False),
    "breaks": dict(
        bpm=(125, 140), modes=["minor", "dorian", "mixolydian", "phrygian"],
        kicks=[[0, 6, 10], [0, 5, 10, 13], [0, 3, 10]], snares=[[4, 12], [4, 11, 14], [4, 12, 14]],
        hats=["sixteenths", "euclid"], bass=["syncopated", "rolling", "sub"],
        chords=["stab", "offstab", "sustain"],
        swing=(0, 30), lead=(0.15, 0.45), mutate=True, ghost=True),
    "garage": dict(
        bpm=(128, 136), modes=["minor", "dorian", "mixolydian", "major"],
        kicks=[[0, 10], [0, 7, 10], [0, 10, 13]], snares=[[4, 12]],
        hats=["euclid", "offbeat", "sixteenths"], bass=["syncopated", "sub"],
        chords=["stab", "offstab"],
        swing=(30, 55), lead=(0.15, 0.40), mutate=False, ghost=True),
    "electro": dict(
        bpm=(118, 132), modes=["minor", "phrygian", "harmonic_minor", "dorian"],
        kicks=[[0, 3, 8, 11], [0, 6, 8, 14], [0, 3, 6, 10]], snares=[[4, 12]],
        hats=["sixteenths", "sparse", "euclid"], bass=["syncopated", "rolling", "offbeat"],
        chords=["stab", "none", "arp"],
        swing=(0, 20), lead=(0.20, 0.50), mutate=False, ghost=False),
}

BASS_STYLES = ["offbeat", "rolling", "syncopated", "sub", "reese", "wobble"]
CHORD_STYLES = ["none", "sustain", "stab", "offstab", "arp"]
STEM_NAMES = ["drums", "bass", "chords", "lead"]

CH = {"drums": 9, "bass": 0, "chords": 1, "lead": 2}


# ---------- small helpers ----------

def euclid(k, n=16):
    return [(i * k) % n < k for i in range(n)]


def rot(lst, n):
    return lst[n:] + lst[:n]


def fit(hits):
    """Sort, drop duplicate steps, and trim lengths so notes never overlap."""
    hits = sorted(hits, key=lambda h: h[0])
    uniq, seen = [], set()
    for h in hits:
        if h[0] not in seen:
            seen.add(h[0])
            uniq.append(h)
    out = []
    for i, h in enumerate(uniq):
        nxt = uniq[i + 1][0] if i + 1 < len(uniq) else 16
        ln = max(1, min(h[1], nxt - h[0], 16 - h[0]))
        out.append((h[0], ln) + tuple(h[2:]))
    return out


# ---------- pattern makers ----------

def hat_pattern(kind, rng):
    pat = [None] * 16  # each entry: (note, velocity, double_hit)
    if kind == "offbeat":
        for s in range(16):
            if s % 4 == 2:
                pat[s] = (46, 80, False)
            elif rng.random() < 0.25:
                pat[s] = (42, 50, False)
    elif kind == "sixteenths":
        for s in range(16):
            pat[s] = (42, 90 if s % 4 == 2 else 70 if s % 2 == 0 else 55, False)
    elif kind == "euclid":
        e = rot(euclid(rng.randint(5, 13)), rng.randint(0, 15))
        for s in range(16):
            if e[s]:
                pat[s] = (42, rng.randint(60, 90), False)
    elif kind == "rolls":
        for s in range(16):
            pat[s] = (42, rng.randint(55, 85), rng.random() < 0.18)
    elif kind == "sparse":
        for s in range(0, 16, 2):
            pat[s] = (42, 75, False)
    return pat


def bass_pattern(kind, rng):
    """Returns (step, length_in_steps, scale_degree_offset_from_chord_root)."""
    if kind == "offbeat":
        return [(s, 1, 0) for s in (2, 6, 10, 14)]
    if kind == "rolling":
        return [(s, 1, rng.choice([0, 0, 0, 7])) for s in range(16) if s % 4 != 0]
    if kind == "syncopated":
        pat = rot(euclid(rng.randint(4, 9)), rng.randint(0, 15))
        return [(s, rng.choice([1, 1, 2]), rng.choice([0, 0, 0, 4, 7])) for s in range(16) if pat[s]]
    if kind == "sub":
        hits = [(0, rng.choice([6, 8, 12, 16]), 0)]
        if rng.random() < 0.8:
            hits.append((rng.choice([8, 10, 11, 14]), rng.choice([2, 3, 4]), rng.choice([0, 0, 3, 4])))
        return hits
    if kind == "reese":
        return [(0, rng.choice([8, 10]), 0), (rng.choice([8, 10, 11]), 6, rng.choice([0, 0, 4, 5]))]
    if kind == "wobble":
        return [(s, 2, rng.choice([0, 0, 0, 7])) for s in range(0, 16, 2) if rng.random() < 0.85]
    return []


def chord_pattern(kind, rng):
    """Returns (step, length_in_steps, [scale degree offsets])."""
    tones = [0, 2, 4] + ([6] if rng.random() < 0.45 else [])
    if kind == "none":
        return []
    if kind == "sustain":
        return [(0, 16, tones)]
    if kind == "stab":
        pat = rot(euclid(rng.randint(3, 7)), rng.randint(0, 15))
        return [(s, 2, tones) for s in range(16) if pat[s]]
    if kind == "offstab":
        return [(s, 2, tones) for s in (2, 6, 10, 14) if rng.random() < 0.8]
    if kind == "arp":
        arp_tones = tones + [7]
        style = rng.choice(["up", "updown", "random"])
        order = list(range(len(arp_tones)))
        if style == "updown":
            order += order[-2:0:-1]
        hits = []
        for s in range(16):
            t = rng.choice(arp_tones) if style == "random" else arp_tones[order[s % len(order)]]
            hits.append((s, 1, [t]))
        return hits
    return []


# ---------- the main builder ----------

def build(
    seed,
    genre=None,
    key=None,
    mode=None,
    bpm=None,
    bars=16,
    bass_style=None,
    chord_style=None,
    swing_override=None,
    solo=None,
    mute_drums=False,
    mute_bass=False,
    mute_chords=False,
    mute_lead=False,
    humanize=1.0,
    cc_enabled=False,
    cc_num=74,
    cc_rate=1,
    bend_enabled=False,
    bend_depth=1.0,
    fill_density=None,
    transpose=0,
    gate=1.0,
):
    if solo is not None:
        mute_drums = mute_drums or (solo != "drums")
        mute_bass = mute_bass or (solo != "bass")
        mute_chords = mute_chords or (solo != "chords")
        mute_lead = mute_lead or (solo != "lead")

    semi = int(transpose)
    gate_scale = max(0.05, float(gate))
    rng = random.Random(seed)
    genre = genre or rng.choice(list(GENRES))
    g = GENRES[genre]
    key = key or rng.choice(KEYS)
    mode = mode or rng.choice(g["modes"])
    bpm = bpm or rng.randint(*g["bpm"])
    root, sc = KEYS.index(key), MODES[mode]

    def pitch(deg, anchor):
        octv, idx = divmod(deg, 7)
        root_p = anchor + ((root - anchor) % 12)
        return root_p + 12 * octv + sc[idx]

    # drums
    kick_steps = list(rng.choice(g["kicks"]))
    if g["mutate"] and rng.random() < 0.4:
        extra = rng.choice([3, 6, 7, 11, 14, 15])
        if extra not in kick_steps:
            kick_steps.append(extra)
    snare_steps = list(rng.choice(g["snares"]))
    backbeat = list(rng.choice(g.get("snare_notes", [[38], [39], [38, 39]])))
    hat_kind = rng.choice(g["hats"])
    hats = hat_pattern(hat_kind, rng)
    perc_note = rng.choice([37, 70, 75, 56, 54])
    perc_pat = rot(euclid(rng.randint(3, 6)), rng.randint(0, 15)) if rng.random() < 0.7 else [False] * 16
    fill_style = rng.choice(["roll", "toms", "none"])
    fill_start = rng.choice([12, 13, 14])
    effective_fill_density = (
        max(0.0, min(1.0, float(fill_density)))
        if fill_density is not None
        else round(rng.uniform(0.35, 0.90), 3)
    )
    swing = swing_override if swing_override is not None else rng.randint(*g["swing"])

    # harmony
    n = rng.choice([1, 2, 4, 4, 4])
    prog = [0] + [rng.choice([0, 2, 3, 4, 5, 5, 6]) for _ in range(n - 1)]
    chord_len = rng.choice([1, 1, 2])
    bass_kind = bass_style or rng.choice(g["bass"])
    chord_kind = chord_style or rng.choice(g["chords"])
    bass_hits = fit(bass_pattern(bass_kind, rng))
    chord_hits = fit(chord_pattern(chord_kind, rng))

    # lead
    density = rng.uniform(*g["lead"])
    follow = rng.random() < 0.6

    def make_motif():
        notes, deg, s = [], rng.choice([2, 4, 5, 7]), 0
        while s < 16:
            if rng.random() < density:
                ln = rng.choice([1, 1, 2, 3])
                deg = max(0, min(9, deg + rng.choice([-3, -2, -1, -1, 0, 1, 1, 2, 3])))
                notes.append((s, ln, deg))
                s += ln
            else:
                s += 1
        return notes

    motif_a, motif_b = make_motif(), make_motif()

    # arrangement
    bass_in = rng.choice([0, 0, 2])
    chord_in = rng.choice([0, 0, 2, 4])
    lead_in = rng.choice([0, 2, 4, 8])

    # optional CC LFO setup
    cc_ctrl = max(0, min(127, int(cc_num)))
    cc_step_div = max(1, int(cc_rate))
    cc_phase_off = rng.uniform(0, 2 * math.pi)
    cc_cycles_per_bar = rng.choice([0.25, 0.5, 1.0, 2.0])

    # optional pitch-bend glide setup
    bend_scale = max(0.0, float(bend_depth))

    ev = {k: [] for k in CH}

    def human_vel(base_vel, spread):
        delta = rng.randint(-spread, spread) * float(humanize)
        return max(1, min(127, int(round(base_vel + delta))))

    def add(name, t, dur, note, vel):
        shifted = note + semi if name != "drums" else note
        if not 0 <= shifted <= 127:
            return
        vel = max(1, min(127, int(vel)))
        t = int(t)
        gated_dur = max(1, int(round(dur * gate_scale)))
        ev[name].append((t, mido.Message("note_on", channel=CH[name], note=shifted, velocity=vel)))
        ev[name].append((t + gated_dur, mido.Message("note_off", channel=CH[name], note=shifted, velocity=0)))

    def add_glide(name, t_start, dur, direction=1):
        """Emit a short stepped pitchwheel glide and return wheel value to 0."""
        if not bend_enabled or dur < 24:
            return
        glide_span = min(dur // 2, STEP // 2)
        steps = 4
        dt = max(1, glide_span // steps)
        max_wheel = int(min(8191, round(4096 * bend_scale * direction)))
        for idx in range(1, steps + 1):
            frac = idx / steps
            w = max(-8192, min(8191, int(round(max_wheel * frac))))
            ev[name].append((int(t_start + idx * dt), mido.Message("pitchwheel", channel=CH[name], pitch=w)))
        ev[name].append((int(t_start + dur), mido.Message("pitchwheel", channel=CH[name], pitch=0)))

    def when(t0, s):
        return t0 + s * STEP + (swing if s % 2 else 0)

    for bar in range(bars):
        t0 = bar * 16 * STEP
        cd = prog[(bar // chord_len) % len(prog)]
        fill = bar % 4 == 3 and fill_style != "none"

        if cc_enabled:
            for s in range(0, 16, cc_step_div):
                t_cc = when(t0, s)
                pos_in_bars = bar + (s / 16.0)
                wave = 0.5 + 0.5 * math.sin(2 * math.pi * cc_cycles_per_bar * pos_in_bars + cc_phase_off)
                cc_val = max(0, min(127, int(round(wave * 127))))
                for name in ("bass", "chords", "lead"):
                    if (name == "bass" and not mute_bass) or (name == "chords" and not mute_chords) or (name == "lead" and not mute_lead):
                        ev[name].append((int(t_cc), mido.Message("control_change", channel=CH[name], control=cc_ctrl, value=cc_val)))

        if not mute_drums:
            if bar % 8 == 0:
                add("drums", t0, STEP * 4, 49, human_vel(95, 6))  # crash

            for s in range(16):
                t = when(t0, s)

                if s in kick_steps:
                    base_k = 118 if s % 4 == 0 else 100
                    add("drums", t, STEP - 10, 36, human_vel(base_k, 5))

                if s in snare_steps:
                    for nn in backbeat:
                        base_s = 108 if nn == 38 else 100
                        add("drums", t, STEP - 10, nn, human_vel(base_s, 6))
                elif g["ghost"] and s % 2 == 1 and rng.random() < 0.07:
                    add("drums", t, STEP - 10, 38, human_vel(40, 8))

                if fill and s >= fill_start and rng.random() < effective_fill_density:
                    if fill_style == "roll":
                        add("drums", t, STEP - 10, 38, human_vel(50 + (s - fill_start) * 22, 6))
                    else:
                        add("drums", t, STEP - 10, rng.choice([45, 47, 50]), human_vel(95, 8))

                h = hats[s]
                if h and rng.random() > 0.05:
                    note, hv, dbl = h
                    dur = STEP - 10 if note == 46 else STEP // 2 - 5
                    add("drums", t, dur, note, human_vel(hv, 8))
                    if dbl:
                        add("drums", t + STEP // 2, STEP // 2 - 5, note, human_vel(hv - 20, 8))

                if perc_pat[s]:
                    add("drums", t, STEP - 10, perc_note, human_vel(50, 10))

        if not mute_chords and bar >= chord_in:
            for step, ln, tones in chord_hits:
                ps = [pitch(cd + x, 57) for x in tones]
                if len(tones) == 1:
                    ps = [p + 12 for p in ps]
                while max(ps) > 79:
                    ps = [p - 12 for p in ps]
                for p in ps:
                    add("chords", when(t0, step), ln * STEP - 15, p, human_vel(72, 8))

        if not mute_bass and bar >= bass_in:
            for idx_b, (step, ln, off) in enumerate(bass_hits):
                if rng.random() < 0.06:
                    continue
                p = pitch(cd + off, 28)
                while p > 52:
                    p -= 12
                t_b = when(t0, step)
                dur_b = ln * STEP - 15
                add("bass", t_b, dur_b, p, human_vel(100, 8))
                if bend_enabled and idx_b + 1 < len(bass_hits) and rng.random() < 0.35:
                    nxt_off = bass_hits[idx_b + 1][2]
                    glide_dir = 1 if nxt_off >= off else -1
                    add_glide("bass", t_b + max(0, dur_b - STEP // 2), min(dur_b, STEP // 2), glide_dir)

        if not mute_lead and bar >= lead_in and rng.random() > 0.07:
            motif = motif_b if bar % 4 == 3 else motif_a
            varied = []
            for s, ln, d in motif:
                r = rng.random()
                if r < 0.10:
                    continue
                if r < 0.30:
                    d = max(0, min(9, d + rng.choice([-1, 1])))
                varied.append((s, ln, d))
            fitted_lead = fit(varied)
            for idx_l, (step, ln, d) in enumerate(fitted_lead):
                p = pitch(d + (cd if follow else 0), 64)
                while p > 88:
                    p -= 12
                t_l = when(t0, step)
                dur_l = ln * STEP - 15
                add("lead", t_l, dur_l, p, human_vel(90, 15))
                if bend_enabled and idx_l + 1 < len(fitted_lead) and rng.random() < 0.30:
                    nxt_d = fitted_lead[idx_l + 1][2]
                    glide_dir = 1 if nxt_d >= d else -1
                    add_glide("lead", t_l + max(0, dur_l - STEP // 2), min(dur_l, STEP // 2), glide_dir)

    parts = []
    for name, events in ev.items():
        # Order: control_change / pitchwheel -> note_off -> note_on at identical tick
        priority = {"control_change": 0, "pitchwheel": 0, "note_off": 1, "note_on": 2}
        events.sort(key=lambda e: (e[0], priority.get(e[1].type, 9)))
        parts.append((name, events))

    info = {
        "seed": seed,
        "genre": genre,
        "key": key,
        "mode": mode.replace("_", " "),
        "mode_id": mode,
        "scale_intervals": sc,
        "bpm": bpm,
        "bars": bars,
        "swing": swing,
        "transpose": semi,
        "gate": gate_scale,
        "humanize": float(humanize),
        "cc": {
            "enabled": bool(cc_enabled),
            "control": cc_ctrl,
            "step_rate": cc_step_div,
            "cycles_per_bar": cc_cycles_per_bar,
        },
        "bend": {
            "enabled": bool(bend_enabled),
            "depth": bend_scale,
        },
        "bass": bass_kind,
        "chords": chord_kind,
        "hats": hat_kind,
        "progression": prog,
        "chord_len": chord_len,
        "lead_follow_chords": follow,
        "lead_density": round(density, 4),
        "kick_steps": kick_steps,
        "snare_steps": snare_steps,
        "backbeat": backbeat,
        "fill_style": fill_style,
        "fill_start": fill_start,
        "fill_density": effective_fill_density,
        "bass_in": bass_in,
        "chord_in": chord_in,
        "lead_in": lead_in,
        "solo": solo,
        "muted": {
            "drums": mute_drums,
            "bass": mute_bass,
            "chords": mute_chords,
            "lead": mute_lead,
        },
    }
    return parts, info


def to_midi(bpm, parts):
    mid = mido.MidiFile(ticks_per_beat=TPB)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    meta.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    mid.tracks.append(meta)
    for name, events in parts:
        trk = mido.MidiTrack()
        trk.append(mido.MetaMessage("track_name", name=name, time=0))
        last = 0
        for t, msg in events:
            trk.append(msg.copy(time=t - last))
            last = t
        mid.tracks.append(trk)
    return mid


def print_catalog():
    print("\nGenres:")
    for name, cfg in GENRES.items():
        lo, hi = cfg["bpm"]
        print(f"  {name:<12} ({lo}-{hi} BPM)")
    print("\nKeys:")
    print("  " + ", ".join(KEYS))
    print("\nModes:")
    for mode in MODES:
        print(f"  {mode}")
    print("\nBass styles:")
    print("  " + ", ".join(BASS_STYLES))
    print("\nChord styles:")
    print("  " + ", ".join(CHORD_STYLES))
    print()


def load_meta(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    muted = data.get("muted", {})
    cc = data.get("cc", {})
    bend = data.get("bend", {})
    return {
        "seed": data.get("seed"),
        "genre": data.get("genre"),
        "key": data.get("key"),
        "mode": data.get("mode_id") or (data["mode"].replace(" ", "_") if "mode" in data else None),
        "bpm": data.get("bpm"),
        "bars": data.get("bars", 16),
        "bass_style": data.get("bass"),
        "chord_style": data.get("chords"),
        "swing_override": data.get("swing"),
        "transpose": data.get("transpose", 0),
        "gate": data.get("gate", 1.0),
        "humanize": data.get("humanize", 1.0),
        "cc_enabled": bool(cc.get("enabled", False)),
        "cc_num": cc.get("control", 74),
        "cc_rate": cc.get("step_rate", 1),
        "bend_enabled": bool(bend.get("enabled", False)),
        "bend_depth": bend.get("depth", 1.0),
        "fill_density": data.get("fill_density"),
        "solo": data.get("solo"),
        "mute_drums": bool(muted.get("drums", False)),
        "mute_bass": bool(muted.get("bass", False)),
        "mute_chords": bool(muted.get("chords", False)),
        "mute_lead": bool(muted.get("lead", False)),
    }


def run_once(a, cfg, fixed_seed):
    seed = fixed_seed if fixed_seed is not None else random.randrange(1_000_000)
    bars = a.bars if a.bars is not None else cfg.get("bars", 16)
    transpose = a.transpose if a.transpose is not None else cfg.get("transpose", 0)
    gate = a.gate if a.gate is not None else cfg.get("gate", 1.0)
    humanize = a.humanize if a.humanize is not None else cfg.get("humanize", 1.0)
    cc_enabled = True if a.cc else cfg.get("cc_enabled", False)
    cc_num = a.cc_num if a.cc_num is not None else cfg.get("cc_num", 74)
    cc_rate = a.cc_rate if a.cc_rate is not None else cfg.get("cc_rate", 1)
    bend_enabled = True if a.bend else cfg.get("bend_enabled", False)
    bend_depth = a.bend_depth if a.bend_depth is not None else cfg.get("bend_depth", 1.0)
    fill_density = a.fill_density if a.fill_density is not None else cfg.get("fill_density")
    solo = a.solo if a.solo is not None else cfg.get("solo")

    parts, info = build(
        seed,
        a.genre if a.genre is not None else cfg.get("genre"),
        a.key if a.key is not None else cfg.get("key"),
        a.mode if a.mode is not None else cfg.get("mode"),
        a.bpm if a.bpm is not None else cfg.get("bpm"),
        bars,
        bass_style=a.bass_style if a.bass_style is not None else cfg.get("bass_style"),
        chord_style=a.chord_style if a.chord_style is not None else cfg.get("chord_style"),
        swing_override=a.swing_override if a.swing_override is not None else cfg.get("swing_override"),
        solo=solo,
        mute_drums=a.no_drums or cfg.get("mute_drums", False),
        mute_bass=a.no_bass or cfg.get("mute_bass", False),
        mute_chords=a.no_chords or cfg.get("mute_chords", False),
        mute_lead=a.no_lead or cfg.get("mute_lead", False),
        humanize=humanize,
        cc_enabled=cc_enabled,
        cc_num=cc_num,
        cc_rate=cc_rate,
        bend_enabled=bend_enabled,
        bend_depth=bend_depth,
        fill_density=fill_density,
        transpose=transpose,
        gate=gate,
    )

    meta_path = os.path.splitext(a.out)[0] + ".json"

    if not a.dry_run:
        to_midi(info["bpm"], parts).save(a.out)

        stem_dir = os.path.join(os.path.dirname(os.path.abspath(a.out)), "stems")
        os.makedirs(stem_dir, exist_ok=True)
        for name, events in parts:
            path = os.path.join(stem_dir, f"{name}.mid")
            if events:
                to_midi(info["bpm"], [(name, events)]).save(path)
            elif os.path.exists(path):
                os.remove(path)

        if a.meta:
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(info, f, indent=2)

    print()
    print(f"  {info['genre'].upper()}  |  {info['key']} {info['mode']}  |  {info['bpm']} BPM  |  seed {info['seed']}")
    print(f"  bass: {info['bass']}  chords: {info['chords']}  swing: {info['swing']}  transpose: {info['transpose']:+d}  gate: {info['gate']}")
    print(f"  humanize: {info['humanize']}  fill-dens: {info['fill_density']}")
    if info["solo"]:
        print(f"  solo: {info['solo']}")
    if info["cc"]["enabled"]:
        print(f"  cc: #{info['cc']['control']} every {info['cc']['step_rate']} step(s) ({info['cc']['cycles_per_bar']} cyc/bar)")
    if info["bend"]["enabled"]:
        print(f"  bend: depth {info['bend']['depth']}")
    print(f"  bass in at bar {info['bass_in']}, chords at {info['chord_in']}, lead at {info['lead_in']}")
    if a.dry_run:
        print("  dry-run: no files written")
    else:
        written = f"{a.out}, {meta_path}, and stems\\" if a.meta else f"{a.out} and stems\\"
        print(f"  wrote {written}")
    print()


def main():
    p = argparse.ArgumentParser(description="Generative EDM MIDI -> Ableton")
    p.add_argument("--list", action="store_true", help="print available genres, keys, modes, and styles")
    p.add_argument("--dry-run", action="store_true", help="print track summary without writing MIDI or JSON files")
    p.add_argument("--meta", action="store_true", help="write JSON metadata alongside the output MIDI file")
    p.add_argument("--from-meta", metavar="FILE", help="load parameters from a saved JSON metadata file")
    p.add_argument(
        "--watch",
        nargs="?",
        const=5.0,
        type=float,
        metavar="SEC",
        help="continuously regenerate every SEC seconds (default: 5.0)",
    )
    p.add_argument(
        "--humanize",
        nargs="?",
        const=1.0,
        type=float,
        metavar="SCALE",
        help="scale velocity humanization jitter (default: 1.0)",
    )
    p.add_argument("--cc", action="store_true", help="emit modulated MIDI CC messages on synth tracks")
    p.add_argument("--cc-num", type=int, metavar="CC", help="MIDI CC controller number (default: 74)")
    p.add_argument("--cc-rate", type=int, metavar="STEPS", help="16th-note step interval between CC events (default: 1)")
    p.add_argument("--bend", action="store_true", help="emit stepped pitch-bend glide events on bass and lead")
    p.add_argument("--bend-depth", type=float, metavar="DEPTH", help="pitch-bend glide depth multiplier (default: 1.0)")
    p.add_argument("--fill-density", type=float, metavar="PROB", help="probability of each drum-fill step firing (0.0-1.0)")
    p.add_argument("--transpose", type=int, metavar="SEMITONES", help="shift melodic and harmonic note pitches by semitones")
    p.add_argument("--gate", type=float, metavar="SCALE", help="scale note durations shorter or longer (default: 1.0)")
    p.add_argument("--seed", type=int, help="reuse a seed to recreate a run")
    p.add_argument("--genre", choices=list(GENRES))
    p.add_argument("--key", choices=KEYS)
    p.add_argument("--mode", "--scale", dest="mode", choices=list(MODES))
    p.add_argument("--bpm", type=int)
    p.add_argument("--bars", type=int)
    p.add_argument("--bass", dest="bass_style", choices=BASS_STYLES)
    p.add_argument("--chords", dest="chord_style", choices=CHORD_STYLES)
    p.add_argument("--swing", type=int, dest="swing_override", help="fixed 16th-note swing in MIDI ticks")
    p.add_argument("--solo", choices=STEM_NAMES, help="mute all stems except the selected part")
    p.add_argument("--no-drums", action="store_true", help="skip drum events")
    p.add_argument("--no-bass", action="store_true", help="skip bass events")
    p.add_argument("--no-chords", action="store_true", help="skip chord events")
    p.add_argument("--no-lead", action="store_true", help="skip lead events")
    p.add_argument("--out", default="track.mid", help="always overwritten")
    a = p.parse_args()

    if a.list:
        print_catalog()
        return

    cfg = load_meta(a.from_meta) if a.from_meta else {}
    fixed_seed = a.seed if a.seed is not None else cfg.get("seed")

    if a.watch is None:
        run_once(a, cfg, fixed_seed)
        return

    interval = max(0.1, a.watch)
    print(f"Watching every {interval}s (Ctrl+C to stop)...")
    try:
        while True:
            run_once(a, cfg, fixed_seed)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()