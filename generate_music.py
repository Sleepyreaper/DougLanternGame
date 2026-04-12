#!/usr/bin/env python3
"""
Lanterns: The Harvest Festival — Music Composer v2
Two MIDI files with proper composition, expression, and full instrumentation.

Lobby:  "Reflections on Still Water"  — D pentatonic, 72 BPM, meditative
InGame: "Festival of Lanterns"        — G pentatonic, 96 BPM, joyful/active
"""

from midiutil import MIDIFile
import math
import random

random.seed(2026)

# ─── MIDI CC Constants ──────────────────────────────────────────────
CC_VOLUME     = 7
CC_PAN        = 10
CC_EXPRESSION = 11
CC_REVERB     = 91

# ─── Helper: add note with humanized timing ─────────────────────────
def hnote(midi, track, ch, time, pitch, dur, vel):
    """Add note with humanized timing and velocity."""
    t = max(0, time + random.uniform(-0.02, 0.02))
    v = max(1, min(127, vel + random.randint(-2, 2)))
    midi.addNote(track, ch, pitch, t, dur, v)

def cnote(midi, track, ch, time, pitch, dur, vel):
    """Add note clean (no humanize)."""
    midi.addNote(track, ch, pitch, max(0, time), dur, max(1, min(127, vel)))

def cctrl(midi, track, ch, time, controller, value):
    midi.addControllerEvent(track, ch, max(0, time), controller, min(127, max(0, value)))

def pbend(midi, track, ch, time, value):
    midi.addPitchWheelEvent(track, ch, max(0, time), max(-8192, min(8191, value)))


# ═══════════════════════════════════════════════════════════════════════
#  LOBBY — "Reflections on Still Water"
#  72 BPM, 40 bars (4/4), D pentatonic
#  Form: Intro(4) → A(8) → B(8) → A'(8) → C(8) → Outro(4)
#  8 tracks: Harp, Koto, Strings, Shakuhachi, Erhu, Glockenspiel, Bells, Choir
# ═══════════════════════════════════════════════════════════════════════

def create_lobby():
    midi = MIDIFile(numTracks=8, ticks_per_quarternote=960)
    bpm = 72

    # Track/channel map
    TR_HARP, CH_HARP       = 0, 0
    TR_KOTO, CH_KOTO       = 1, 1
    TR_STR,  CH_STR        = 2, 2
    TR_FLUTE, CH_FLUTE     = 3, 3
    TR_ERHU, CH_ERHU       = 4, 4
    TR_GLOCK, CH_GLOCK     = 5, 5
    TR_BELLS, CH_BELLS     = 6, 6
    TR_CHOIR, CH_CHOIR     = 7, 7

    trk_info = [
        ("Harp",            46,  CH_HARP,  45,  80, 90),
        ("Koto",            107, CH_KOTO,  55,  70, 95),
        ("String Ensemble", 48,  CH_STR,   64,  90, 75),
        ("Shakuhachi",      75,  CH_FLUTE, 80,  85, 85),
        ("Erhu (Violin)",   40,  CH_ERHU,  90,  75, 80),
        ("Glockenspiel",    9,   CH_GLOCK, 100, 95, 70),
        ("Tubular Bells",   14,  CH_BELLS, 30,  100, 65),
        ("Choir Aahs",      52,  CH_CHOIR, 64,  100, 60),
    ]

    for t, (name, prog, ch, pan, reverb, vol) in enumerate(trk_info):
        midi.addTempo(t, 0, bpm)
        midi.addTrackName(t, 0, name)
        midi.addProgramChange(t, ch, 0, prog)
        cctrl(midi, t, ch, 0, CC_PAN, pan)
        cctrl(midi, t, ch, 0, CC_REVERB, reverb)
        cctrl(midi, t, ch, 0, CC_VOLUME, vol)

    def bt(bar, beat=0.0):
        return bar * 4.0 + beat

    # ── Pitch names (D pentatonic: D E F# A B) ──
    D3, E3, Fs3, A3, B3 = 50, 52, 54, 57, 59
    D4, E4, Fs4, A4, B4 = 62, 64, 66, 69, 71
    D5, E5, Fs5, A5, B5 = 74, 76, 78, 81, 83
    D6 = 86

    # ─────────────────────────────────────────────────────────────
    # HARP — flowing water arpeggios
    # ─────────────────────────────────────────────────────────────

    # Chord voicings per bar (root included for harmonic clarity)
    harp_prog = [
        # Intro (0-3): sparse → flowing
        ([D3, A3, D4, Fs4, A4], 'sparse'),
        ([D3, A3, D4, Fs4, A4], 'sparse'),
        ([D3, A3, D4, Fs4, A4], 'wave'),
        ([D3, A3, E4, A4, D5], 'wave'),
        # A (4-11)
        ([D3, A3, D4, Fs4, A4], 'wave'),
        ([B3, D4, Fs4, A4, D5], 'wave'),
        ([A3, D4, E4, A4, D5], 'ripple'),
        ([E3, A3, D4, E4, A4], 'wave'),
        ([D3, A3, D4, Fs4, A4], 'wave'),
        ([B3, D4, Fs4, A4, D5], 'ripple'),
        ([A3, D4, E4, A4, D5], 'wave'),
        ([E3, A3, D4, E4, B4], 'wave'),
        # B (12-19)
        ([Fs3, A3, D4, Fs4, A4], 'ripple'),
        ([D3, A3, D4, A4, D5], 'wave'),
        ([B3, E4, A4, B4, E5], 'ripple'),
        ([A3, D4, Fs4, A4, D5], 'wave'),
        ([Fs3, A3, D4, Fs4, A4], 'ripple'),
        ([D3, A3, D4, A4, D5], 'ripple'),
        ([B3, E4, A4, B4, E5], 'wave'),
        ([A3, D4, Fs4, A4, D5], 'wave'),
        # A' (20-27)
        ([D3, A3, D4, Fs4, A4], 'wave'),
        ([B3, D4, Fs4, A4, D5], 'wave'),
        ([A3, D4, E4, A4, D5], 'ripple'),
        ([E3, A3, D4, E4, A4], 'wave'),
        ([D3, A3, D4, Fs4, A4], 'wave'),
        ([B3, D4, Fs4, A4, D5], 'wave'),
        ([A3, D4, E4, A4, D5], 'sparse'),
        ([E3, A3, D4, E4, A4], 'sparse'),
        # C climax (28-35)
        ([D3, A3, D4, Fs4, A4], 'ripple'),
        ([D3, A3, D4, A4, D5], 'ripple'),
        ([B3, E4, A4, B4, E5], 'ripple'),
        ([A3, D4, Fs4, A4, D5], 'wave'),
        ([D3, A3, D4, Fs4, A4], 'wave'),
        ([B3, D4, Fs4, A4, D5], 'wave'),
        ([A3, D4, E4, A4, D5], 'sparse'),
        ([D3, A3, D4, Fs4, A4], 'sparse'),
        # Outro (36-39)
        ([D3, A3, D4, Fs4, A4], 'sparse'),
        ([D3, A3, D4, Fs4, A4], 'sparse'),
        ([D3, A3, D4, A4], 'sparse'),
        ([D3, A3, D4], 'sparse'),
    ]

    vel_curve_40 = (
        [35]*2 + [38]*2 +          # intro
        [48,50,52,50, 52,55,52,48] + # A
        [55,58,60,58, 60,62,58,55] + # B
        [50,48,50,48, 45,45,42,40] + # A'
        [58,60,62,60, 55,50,42,38] + # C
        [35,32,28,25]                # outro
    )

    for bar_idx in range(40):
        if bar_idx >= len(harp_prog):
            break
        chord, pattern = harp_prog[bar_idx]
        vb = vel_curve_40[bar_idx]
        btime = bt(bar_idx)

        if pattern == 'sparse':
            for i, p in enumerate(chord[:4]):
                hnote(midi, TR_HARP, CH_HARP, btime + i * 1.0, p, 1.8, vb - 5)
        elif pattern == 'wave':
            up = chord[:5]
            down = list(reversed(chord[1:4]))
            seq = up + down  # 8 notes per bar = 8th notes
            for i, p in enumerate(seq):
                v = vb + (5 if i in (0, 4) else -3 if i % 2 else 0)
                hnote(midi, TR_HARP, CH_HARP, btime + i * 0.5, p, 0.9, v)
        elif pattern == 'ripple':
            # Triplet groups of 3: 12 notes per bar
            seq = chord[:3] + chord[2::-1] + chord[:3] + chord[2::-1]
            for i, p in enumerate(seq[:12]):
                v = vb - 3 + (6 if i % 3 == 0 else 0)
                hnote(midi, TR_HARP, CH_HARP, btime + i * (4.0/12), p, 0.6, v)

    # ─────────────────────────────────────────────────────────────
    # KOTO — main melody with grace-note ornaments
    # Core motif: D-E-A (question) → B-A-E-D (answer)
    # ─────────────────────────────────────────────────────────────

    def koto(time, pitch, dur, vel, grace=False):
        if grace:
            cnote(midi, TR_KOTO, CH_KOTO, time - 0.12, pitch - 2, 0.12, int(vel * 0.55))
        hnote(midi, TR_KOTO, CH_KOTO, time, pitch, dur, vel)

    # Section A: Main theme (bars 4-11)
    # Phrase 1 (4-5): Rising question
    koto(bt(4,0),   D4,  1.0,  68)
    koto(bt(4,1),   E4,  0.75, 65)
    koto(bt(4,2),   A4,  1.5,  78, grace=True)   # ★ THE HOOK
    koto(bt(4,3.5), B4,  0.5,  62)
    koto(bt(5,0),   A4,  2.0,  72)
    koto(bt(5,2.5), E4,  0.5,  55)
    koto(bt(5,3),   D4,  1.0,  60)

    # Phrase 2 (6-7): Falling answer
    koto(bt(6,0),   Fs4, 1.0,  70, grace=True)
    koto(bt(6,1),   E4,  0.75, 65)
    koto(bt(6,2),   D4,  1.5,  68)
    koto(bt(7,0),   E4,  1.0,  62)
    koto(bt(7,1.5), D4,  2.5,  58)

    # Phrase 3 (8-9): Hook again, up an octave
    koto(bt(8,0),   A4,  0.75, 72)
    koto(bt(8,1),   B4,  0.5,  70)
    koto(bt(8,1.5), D5,  1.5,  82, grace=True)
    koto(bt(8,3),   E5,  1.0,  78)
    koto(bt(9,0),   D5,  1.5,  75)
    koto(bt(9,2),   B4,  1.0,  68)
    koto(bt(9,3),   A4,  1.0,  65)

    # Phrase 4 (10-11): Gentle close
    koto(bt(10,0),   Fs4, 1.5, 68, grace=True)
    koto(bt(10,2),   E4,  1.0, 62)
    koto(bt(10,3),   D4,  0.5, 58)
    koto(bt(10,3.5), E4,  0.5, 55)
    koto(bt(11,0),   D4,  3.0, 65)

    # Section B: Development (12-19)
    koto(bt(12,0),   Fs4, 0.5, 72)
    koto(bt(12,0.5), A4,  0.5, 68)
    koto(bt(12,1),   B4,  1.0, 75, grace=True)
    koto(bt(12,2),   D5,  0.5, 78)
    koto(bt(12,2.5), B4,  0.5, 70)
    koto(bt(12,3),   A4,  1.0, 72)
    koto(bt(13,0),   D5,  1.5, 78)
    koto(bt(13,2),   E5,  1.0, 82, grace=True)
    koto(bt(13,3),   D5,  0.5, 72)
    koto(bt(13,3.5), B4,  0.5, 68)

    koto(bt(14,0),   A4,  1.0, 72)
    koto(bt(14,1),   B4,  0.5, 68)
    koto(bt(14,1.5), A4,  0.5, 65)
    koto(bt(14,2),   Fs4, 1.5, 70, grace=True)
    koto(bt(14,3.5), E4,  0.5, 60)
    koto(bt(15,0),   D4,  1.5, 65)
    koto(bt(15,2),   E4,  1.0, 62)
    koto(bt(15,3.5), Fs4, 0.5, 58)

    # B climax (16-17)
    koto(bt(16,0),   A4,  0.5, 78)
    koto(bt(16,0.5), B4,  0.5, 80)
    koto(bt(16,1),   D5,  1.0, 85, grace=True)
    koto(bt(16,2),   E5,  0.5, 82)
    koto(bt(16,2.5), Fs5, 1.5, 90, grace=True)   # ★ HIGH POINT
    koto(bt(17,0),   E5,  1.0, 82)
    koto(bt(17,1),   D5,  1.0, 78)
    koto(bt(17,2),   B4,  1.0, 72)
    koto(bt(17,3),   A4,  1.0, 68)

    # B descent (18-19)
    koto(bt(18,0),   Fs4, 1.5, 68, grace=True)
    koto(bt(18,2),   E4,  1.0, 62)
    koto(bt(18,3.5), D4,  0.5, 55)
    koto(bt(19,0),   E4,  1.5, 60)
    koto(bt(19,2),   D4,  2.0, 55)

    # Section A' (20-27): Theme return with variation
    koto(bt(20,0),   D4,  1.0, 65)
    koto(bt(20,1),   E4,  0.75, 62)
    koto(bt(20,2),   A4,  1.5, 72, grace=True)
    koto(bt(20,3.5), B4,  0.5, 60)
    koto(bt(21,0),   D5,  2.0, 75, grace=True)   # variation: rises further
    koto(bt(21,2.5), B4,  0.5, 62)
    koto(bt(21,3),   A4,  1.0, 65)

    koto(bt(22,0),   Fs4, 0.75, 68, grace=True)
    koto(bt(22,1),   A4,  0.5, 65)
    koto(bt(22,1.5), Fs4, 0.5, 62)
    koto(bt(22,2),   E4,  1.0, 65)
    koto(bt(22,3.5), D4,  0.5, 58)
    koto(bt(23,0),   E4,  2.5, 62)

    koto(bt(24,0),   A4,  1.0, 58)
    koto(bt(24,1.5), B4,  1.0, 55)
    koto(bt(24,3),   A4,  1.0, 52)
    koto(bt(25,0),   Fs4, 1.5, 52)
    koto(bt(25,2),   E4,  1.0, 48)
    koto(bt(25,3.5), D4,  0.5, 42)
    koto(bt(26,0),   E4,  1.5, 48, grace=True)
    koto(bt(26,2),   D4,  2.0, 45)
    koto(bt(27,0),   D4,  3.0, 42)

    # Section C: Climax duet (28-35)
    koto(bt(28,0),   D4,  0.5, 70)
    koto(bt(28,0.5), E4,  0.5, 68)
    koto(bt(28,1),   A4,  1.0, 75, grace=True)
    koto(bt(28,2),   B4,  0.5, 72)
    koto(bt(28,2.5), D5,  1.5, 80, grace=True)
    koto(bt(29,0),   E5,  1.0, 82)
    koto(bt(29,1),   Fs5, 1.5, 88, grace=True)   # ★ PEAK
    koto(bt(29,3),   E5,  1.0, 78)

    koto(bt(30,0),   D5,  1.0, 78)
    koto(bt(30,1),   B4,  0.5, 72)
    koto(bt(30,1.5), A4,  0.5, 70)
    koto(bt(30,2),   B4,  1.0, 75)
    koto(bt(30,3),   D5,  1.0, 78, grace=True)
    koto(bt(31,0),   A4,  2.0, 72)
    koto(bt(31,2.5), Fs4, 1.5, 65)

    koto(bt(32,0),   A4,  0.5, 68)
    koto(bt(32,0.5), B4,  0.5, 70)
    koto(bt(32,1),   D5,  2.0, 75, grace=True)
    koto(bt(32,3),   B4,  0.5, 65)
    koto(bt(32,3.5), A4,  0.5, 62)
    koto(bt(33,0),   Fs4, 1.5, 65)
    koto(bt(33,2),   E4,  1.0, 58)
    koto(bt(33,3),   D4,  1.0, 55)

    koto(bt(34,0),   E4,  1.5, 52)
    koto(bt(34,2),   D4,  2.0, 48)
    koto(bt(35,0),   D4,  3.5, 42)

    # Outro: hook fragment, fading (36-39)
    koto(bt(36,0),   D4,  1.0, 40)
    koto(bt(36,1),   E4,  0.75, 35)
    koto(bt(36,2),   A4,  2.0, 38, grace=True)
    koto(bt(38,0),   D4,  4.0, 30)

    # ─────────────────────────────────────────────────────────────
    # ERHU (Violin) — soulful counter-melody with vibrato bends
    # Enters bar 12 (Section B), duets in Section C
    # ─────────────────────────────────────────────────────────────

    erhu_notes = [
        # B section (12-19)
        (bt(12,2),   D5,  2.0, 55),
        (bt(13,0.5), E5,  1.5, 60),
        (bt(13,2.5), Fs5, 1.5, 65),
        (bt(14,0),   E5,  2.5, 62),
        (bt(14,3),   D5,  1.0, 55),
        (bt(15,0),   B4,  3.0, 58),
        (bt(16,0),   D5,  1.0, 68),
        (bt(16,1.5), E5,  1.5, 72),
        (bt(16,3),   Fs5, 1.0, 75),
        (bt(17,0),   A5,  2.5, 80),   # soaring
        (bt(17,3),   Fs5, 1.0, 70),
        (bt(18,0),   E5,  1.5, 65),
        (bt(18,2),   D5,  2.0, 60),
        (bt(19,0),   B4,  2.0, 55),
        (bt(19,2.5), A4,  1.5, 48),

        # C section duet (28-35)
        (bt(28,0),   A4,  2.0, 62),
        (bt(28,2.5), B4,  1.5, 65),
        (bt(29,0),   D5,  2.0, 72),
        (bt(29,2.5), E5,  1.5, 75),
        (bt(30,0),   Fs5, 2.0, 80),
        (bt(30,2.5), E5,  1.5, 72),
        (bt(31,0),   D5,  2.0, 68),
        (bt(31,2.5), B4,  1.5, 60),
        (bt(32,0),   D5,  1.5, 65),
        (bt(32,2),   E5,  2.0, 70),
        (bt(33,0),   Fs5, 2.5, 72),
        (bt(33,3),   E5,  1.0, 65),
        (bt(34,0),   D5,  2.0, 60),
        (bt(34,2.5), B4,  1.5, 55),
        (bt(35,0),   A4,  3.5, 48),
    ]

    for t, p, d, v in erhu_notes:
        hnote(midi, TR_ERHU, CH_ERHU, t, p, d, v)
        # Vibrato on sustained notes
        if d >= 2.0:
            steps = int(d * 6)
            for i in range(steps):
                vt = t + i * (d / steps)
                bval = int(300 * math.sin(i * 1.3))
                pbend(midi, TR_ERHU, CH_ERHU, vt, bval)
            pbend(midi, TR_ERHU, CH_ERHU, t + d, 0)

    # ─────────────────────────────────────────────────────────────
    # SHAKUHACHI (Pan Flute) — breathy, ethereal phrases
    # Enters bar 8
    # ─────────────────────────────────────────────────────────────

    flute_phrases = [
        # A section echo (8-11)
        (bt(8,2),   D5,  2.0, 55),
        (bt(9,0.5), E5,  1.5, 58),
        (bt(9,2.5), D5,  1.5, 52),
        (bt(10,1),  A4,  2.0, 50),
        (bt(11,0),  B4,  1.5, 48),
        (bt(11,2),  A4,  2.0, 45),

        # B section (14-19)
        (bt(14,2),  A4,  2.0, 55),
        (bt(15,0.5),B4,  1.5, 58),
        (bt(15,2.5),D5,  1.5, 62),
        (bt(16,1),  E5,  2.0, 65),
        (bt(17,0),  D5,  1.5, 60),
        (bt(17,2),  B4,  2.0, 55),
        (bt(18,1),  A4,  1.5, 52),
        (bt(19,0),  D4,  3.0, 48),

        # A' section (22-27)
        (bt(22,2),  D5,  2.0, 52),
        (bt(23,1),  B4,  2.0, 48),
        (bt(24,0),  A4,  1.5, 50),
        (bt(24,2),  E4,  2.0, 45),
        (bt(25,1),  Fs4, 2.0, 48),
        (bt(26,0),  D4,  2.0, 42),
        (bt(27,0),  E4,  2.0, 38),

        # C section (30-33)
        (bt(30,0),  A5,  2.0, 68),
        (bt(30,2.5),Fs5, 1.5, 62),
        (bt(31,0.5),E5,  2.0, 58),
        (bt(31,3),  D5,  1.0, 55),
        (bt(32,0.5),E5,  1.5, 55),
        (bt(32,2.5),D5,  1.5, 50),
        (bt(33,0.5),B4,  2.0, 48),
        (bt(34,0),  A4,  3.0, 42),
    ]

    for t, p, d, v in flute_phrases:
        hnote(midi, TR_FLUTE, CH_FLUTE, t, p, d, v)

    # ─────────────────────────────────────────────────────────────
    # STRINGS — warm sustained pads with expression swells
    # ─────────────────────────────────────────────────────────────

    string_pads = [
        # (bar, [pitches], dur_bars, vel_start, vel_peak)
        (4,  [D3, A3, Fs4], 4, 35, 50),
        (8,  [D3, A3, D4],  4, 40, 55),
        (12, [Fs3,A3, D4],  4, 45, 62),
        (16, [D3, A3, Fs4], 4, 52, 70),
        (20, [D3, A3, D4],  4, 45, 55),
        (24, [B3, D4, Fs4], 4, 40, 50),
        (28, [D3, A3, D4],  4, 50, 72),   # climax
        (32, [Fs3,A3, D4],  4, 45, 58),
        (36, [D3, A3, D4],  4, 32, 32),
    ]

    for bar, pitches, dur_bars, v0, vp in string_pads:
        for p in pitches:
            hnote(midi, TR_STR, CH_STR, bt(bar), p, dur_bars * 4.0, v0)
        # Expression swell: up 60%, down 40%
        steps = dur_bars * 8
        for i in range(steps):
            frac = i / steps
            val = v0 + (vp - v0) * (math.sin(frac * math.pi) ** 0.7)
            cctrl(midi, TR_STR, CH_STR, bt(bar) + i * 0.5,
                  CC_EXPRESSION, int(val * 127 / 100))

    # ─────────────────────────────────────────────────────────────
    # GLOCKENSPIEL — water-droplet sparkles (very sparse)
    # ─────────────────────────────────────────────────────────────

    glock = [
        (bt(2,3),   D6,  0.5, 42),
        (bt(5,0),   A5,  0.5, 48),  (bt(5,3.5),  Fs5, 0.3, 38),
        (bt(7,2),   D6,  0.5, 45),
        (bt(9,0.5), B5,  0.5, 50),  (bt(9,3),    E5,  0.3, 40),
        (bt(11,1),  A5,  0.5, 42),
        (bt(13,0),  Fs5, 0.5, 52),  (bt(13,3),   D6,  0.3, 45),
        (bt(15,2),  B5,  0.5, 48),
        (bt(16,0.5),D6,  0.5, 55),  (bt(16,3.5), A5,  0.3, 48),
        (bt(18,1),  E5,  0.5, 45),
        (bt(20,0),  D6,  0.5, 48),  (bt(20,3),   Fs5, 0.3, 40),
        (bt(22,2),  A5,  0.5, 42),
        (bt(24,1),  B5,  0.5, 45),
        (bt(26,0.5),D6,  0.5, 40),
        (bt(28,0),  A5,  0.5, 52),  (bt(28,2.5), D6,  0.3, 48),
        (bt(29,1.5),Fs5, 0.5, 50),
        (bt(30,3),  B5,  0.3, 48),  (bt(31,0.5), E5,  0.5, 45),
        (bt(32,2),  D6,  0.5, 45),
        (bt(34,0),  A5,  0.5, 38),
        (bt(36,1),  D6,  0.5, 32),
        (bt(38,0),  A5,  0.5, 28),
    ]

    for t, p, d, v in glock:
        hnote(midi, TR_GLOCK, CH_GLOCK, t, p, d, v)

    # ─────────────────────────────────────────────────────────────
    # TUBULAR BELLS — deep chimes at structural points
    # ─────────────────────────────────────────────────────────────

    bells = [
        (bt(0),  D4,  4.0, 48),
        (bt(4),  D3,  4.0, 42),
        (bt(12), Fs3, 4.0, 45),
        (bt(16), D3,  4.0, 52),
        (bt(20), D4,  4.0, 45),
        (bt(28), D3,  4.0, 55),
        (bt(32), A3,  4.0, 48),
        (bt(36), D4,  6.0, 38),
    ]

    for t, p, d, v in bells:
        hnote(midi, TR_BELLS, CH_BELLS, t, p, d, v)

    # ─────────────────────────────────────────────────────────────
    # CHOIR AAHS — warm bed (bars 16+)
    # ─────────────────────────────────────────────────────────────

    choir = [
        (bt(16), [D3, A3, D4], 16.0, 35),
        (bt(20), [D3,Fs3,A3], 16.0, 30),
        (bt(24), [B3, D4,Fs4],16.0, 28),
        (bt(28), [D3, A3, D4], 16.0, 42),
        (bt(32), [D3,Fs3,A3], 16.0, 32),
        (bt(36), [D3, A3, D4], 16.0, 22),
    ]

    for t, pitches, d, v in choir:
        for p in pitches:
            hnote(midi, TR_CHOIR, CH_CHOIR, t, p, d, v)

    return midi


# ═══════════════════════════════════════════════════════════════════════
#  IN-GAME — "Festival of Lanterns"
#  96 BPM, 56 bars (4/4), G pentatonic
#  Form: Intro(4) → A(8) → B(8) → C(8) → D/Peak(8) → A'(8) → Bridge(8) → Outro(4)
#  8 tracks: Koto, Flute, Shamisen, Strings, Kalimba, Celesta, Perc, Bass
# ═══════════════════════════════════════════════════════════════════════

def create_ingame():
    midi = MIDIFile(numTracks=8, ticks_per_quarternote=960)
    bpm = 96
    BARS = 56

    TR_KOTO,  CH_KOTO     = 0, 0
    TR_FLUTE, CH_FLUTE    = 1, 1
    TR_GUIT,  CH_GUIT     = 2, 2
    TR_STR,   CH_STR      = 3, 3
    TR_KALIMBA, CH_KALIMBA= 4, 4
    TR_CELESTA, CH_CELESTA= 5, 5
    TR_PERC,  CH_PERC     = 6, 9   # GM percussion
    TR_BASS,  CH_BASS     = 7, 6

    trk_info = [
        ("Koto",              107, CH_KOTO,    55, 70, 95),
        ("Dizi Flute",        73,  CH_FLUTE,   80, 80, 85),
        ("Shamisen (Guitar)", 25,  CH_GUIT,    40, 60, 85),
        ("String Ensemble",   48,  CH_STR,     64, 90, 72),
        ("Kalimba",           108, CH_KALIMBA, 90, 85, 70),
        ("Celesta",           8,   CH_CELESTA, 100, 95, 68),
        ("Percussion",        0,   CH_PERC,    64, 50, 90),
        ("Acoustic Bass",     32,  CH_BASS,    64, 40, 85),
    ]

    for t, (name, prog, ch, pan, reverb, vol) in enumerate(trk_info):
        midi.addTempo(t, 0, bpm)
        midi.addTrackName(t, 0, name)
        if ch != 9:
            midi.addProgramChange(t, ch, 0, prog)
        cctrl(midi, t, ch, 0, CC_PAN, pan)
        cctrl(midi, t, ch, 0, CC_REVERB, reverb)
        cctrl(midi, t, ch, 0, CC_VOLUME, vol)

    def bt(bar, beat=0.0):
        return bar * 4.0 + beat

    # G pentatonic: G A B D E
    G2, A2, B2 = 43, 45, 47
    G3, A3, B3, D3, E3 = 55, 57, 59, 50, 52
    D4, E4, G4, A4, B4 = 62, 64, 67, 69, 71
    D5, E5, G5, A5, B5 = 74, 76, 79, 81, 83
    G6, D6, E6, A6 = 91, 86, 88, 93

    # Section map for dynamics
    def section_of(bar):
        if bar < 4: return 'intro'
        if bar < 12: return 'A'
        if bar < 20: return 'B'
        if bar < 28: return 'C'
        if bar < 36: return 'D'
        if bar < 44: return 'Ap'
        if bar < 52: return 'bridge'
        return 'outro'

    sec_vel = {'intro':35, 'A':52, 'B':58, 'C':62, 'D':72,
               'Ap':50, 'bridge':40, 'outro':28}

    # ─────────────────────────────────────────────────────────────
    # BASS — foundational pulse
    # ─────────────────────────────────────────────────────────────

    bass_roots = {
        'G': G2, 'Em': E3-12, 'D': D3-12, 'Am': A2, 'Bm': B2, 'C': 48
    }
    chord_seq = (
        ['G']*2 + ['Em','G'] +                         # intro (4)
        ['G','Em','D','G','Am','Em','D','G'] +          # A (8)
        ['Em','G','D','Am','G','Em','D','G'] +          # B (8)
        ['Am','D','G','Em','Am','D','Em','G'] +         # C (8)
        ['G','D','Em','Am','D','G','Em','G'] +          # D peak (8)
        ['G','Em','D','G','Am','Em','D','G'] +          # A' (8)
        ['Em','Am','D','G','Em','Am','D','G'] +         # bridge (8)
        ['G','Em','G','G']                              # outro (4)
    )

    for bar in range(BARS):
        sec = section_of(bar)
        vb = sec_vel[sec]
        chord = chord_seq[bar] if bar < len(chord_seq) else 'G'
        root = bass_roots.get(chord, G2)

        if sec == 'intro':
            hnote(midi, TR_BASS, CH_BASS, bt(bar), root, 3.5, vb)
        elif sec == 'outro':
            if bar == BARS - 1:
                hnote(midi, TR_BASS, CH_BASS, bt(bar), G2, 4.0, vb)
            else:
                hnote(midi, TR_BASS, CH_BASS, bt(bar), root, 2.0, vb)
        else:
            # Rhythmic bass: root on 1, fifth on 3, walk on &4
            fifth = root + 7
            hnote(midi, TR_BASS, CH_BASS, bt(bar, 0), root,  1.5, vb)
            hnote(midi, TR_BASS, CH_BASS, bt(bar, 2), fifth, 1.0, vb - 6)
            hnote(midi, TR_BASS, CH_BASS, bt(bar, 3.5), root, 0.5, vb - 10)

    # ─────────────────────────────────────────────────────────────
    # SHAMISEN (Guitar) — rhythmic ostinato
    # ─────────────────────────────────────────────────────────────

    guit_voicings = {
        'G':  (G3, B3, D4),  'Em': (E3, B3, E4),
        'D':  (D4, A4, D5),  'Am': (A3, E4, A4),
        'Bm': (B3, D4, B4),  'C':  (48, G3, 60),
    }

    for bar in range(BARS):
        sec = section_of(bar)
        if sec == 'intro' and bar < 2:
            continue
        chord = chord_seq[bar] if bar < len(chord_seq) else 'G'
        r, f, o = guit_voicings.get(chord, guit_voicings['G'])
        vb = sec_vel[sec]

        if sec in ('intro', 'bridge', 'outro'):
            # Gentle quarters
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 0), r, 1.5, vb - 8)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 2), f, 1.5, vb - 10)
        elif sec in ('C', 'D'):
            # Driving 8th note strums
            seq = [r, f, o, f, r, o, f, r]
            for i, p in enumerate(seq):
                v = vb if i % 2 == 0 else vb - 8
                hnote(midi, TR_GUIT, CH_GUIT, bt(bar, i * 0.5), p, 0.4, v)
        else:
            # Standard syncopated
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 0),   r, 0.75, vb)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 0),   f, 0.75, vb - 8)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 1),   o, 0.5,  vb - 5)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 1.5), f, 0.5,  vb - 8)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 2.5), r, 0.5,  vb - 3)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 3),   o, 0.5,  vb)
            hnote(midi, TR_GUIT, CH_GUIT, bt(bar, 3.5), f, 0.5,  vb - 5)

    # ─────────────────────────────────────────────────────────────
    # KOTO — THE HOOK: G-A-B-D (rising) with rhythmic snap
    # ─────────────────────────────────────────────────────────────

    def k(time, pitch, dur, vel, grace=False):
        if grace:
            cnote(midi, TR_KOTO, CH_KOTO, time - 0.12, pitch - 2, 0.12, int(vel * 0.55))
        hnote(midi, TR_KOTO, CH_KOTO, time, pitch, dur, vel)

    # Section A (bars 4-11): THE THEME
    # Phrase 1 (4-5): ★ "dah da-da DAH dah"
    k(bt(4,0),   G4,  0.75, 78)
    k(bt(4,1),   A4,  0.5,  72)
    k(bt(4,1.5), B4,  0.5,  75)
    k(bt(4,2),   D5,  1.5,  88, grace=True)  # ★ THE note
    k(bt(4,3.5), B4,  0.5,  68)
    k(bt(5,0),   A4,  1.0,  75)
    k(bt(5,1.5), G4,  0.5,  68)
    k(bt(5,2),   A4,  1.0,  72)
    k(bt(5,3),   G4,  1.0,  65)

    # Phrase 2 (6-7): Answer
    k(bt(6,0),   B4,  1.0,  78, grace=True)
    k(bt(6,1),   A4,  0.75, 72)
    k(bt(6,2),   G4,  0.5,  70)
    k(bt(6,2.5), E4,  0.5,  65)
    k(bt(6,3),   D4,  1.0,  68)
    k(bt(7,0),   E4,  1.0,  72)
    k(bt(7,1),   G4,  0.5,  68)
    k(bt(7,1.5), A4,  0.5,  65)
    k(bt(7,2),   G4,  2.0,  70)

    # Phrase 3 (8-9): Hook + higher ending
    k(bt(8,0),   G4,  0.75, 80)
    k(bt(8,1),   A4,  0.5,  75)
    k(bt(8,1.5), B4,  0.5,  78)
    k(bt(8,2),   D5,  1.5,  90, grace=True)
    k(bt(8,3.5), E5,  0.5,  82)
    k(bt(9,0),   D5,  1.0,  82)
    k(bt(9,1),   B4,  0.75, 75)
    k(bt(9,2),   A4,  1.0,  72)
    k(bt(9,3.5), G4,  0.5,  65)

    # Phrase 4 (10-11): Resolution
    k(bt(10,0),   A4,  1.0, 72)
    k(bt(10,1),   G4,  0.5, 68)
    k(bt(10,1.5), E4,  0.5, 65)
    k(bt(10,2),   D4,  1.5, 70)
    k(bt(10,3.5), E4,  0.5, 62)
    k(bt(11,0),   G4,  3.0, 68)

    # Section B (12-19): Development
    k(bt(12,0),   E4,  0.5, 70)
    k(bt(12,0.5), G4,  0.5, 72)
    k(bt(12,1),   A4,  0.5, 75)
    k(bt(12,1.5), B4,  0.5, 78)
    k(bt(12,2),   D5,  1.0, 82, grace=True)
    k(bt(12,3),   E5,  1.0, 85)
    k(bt(13,0),   D5,  1.5, 80)
    k(bt(13,2),   B4,  0.5, 72)
    k(bt(13,2.5), A4,  0.5, 68)
    k(bt(13,3),   G4,  1.0, 70)

    k(bt(14,0),   A4,  0.75, 72)
    k(bt(14,1),   B4,  0.5,  75)
    k(bt(14,1.5), D5,  1.5,  80, grace=True)
    k(bt(14,3),   B4,  0.5,  72)
    k(bt(14,3.5), A4,  0.5,  68)
    k(bt(15,0),   G4,  2.0,  72)
    k(bt(15,2.5), E4,  1.0,  62)
    k(bt(15,3.5), D4,  0.5,  58)

    k(bt(16,0),   G4,  0.5, 75)
    k(bt(16,0.5), A4,  0.5, 72)
    k(bt(16,1),   B4,  1.0, 78, grace=True)
    k(bt(16,2),   A4,  0.5, 70)
    k(bt(16,2.5), G4,  0.5, 68)
    k(bt(16,3),   E4,  0.5, 65)
    k(bt(16,3.5), G4,  0.5, 68)
    k(bt(17,0),   A4,  1.5, 75)
    k(bt(17,2),   B4,  1.0, 72)
    k(bt(17,3),   A4,  1.0, 68)

    k(bt(18,0),   G4,  1.5, 72)
    k(bt(18,2),   E4,  1.0, 65)
    k(bt(18,3),   D4,  0.5, 60)
    k(bt(18,3.5), E4,  0.5, 62)
    k(bt(19,0),   G4,  2.5, 68)
    k(bt(19,3),   A4,  1.0, 62)

    # Section C (20-27): New energy
    k(bt(20,0),   A4,  0.5, 78)
    k(bt(20,0.5), B4,  0.5, 80)
    k(bt(20,1),   D5,  0.5, 82)
    k(bt(20,1.5), E5,  1.5, 88, grace=True)
    k(bt(20,3),   D5,  0.5, 78)
    k(bt(20,3.5), B4,  0.5, 75)
    k(bt(21,0),   A4,  1.0, 75)
    k(bt(21,1),   G4,  0.5, 70)
    k(bt(21,1.5), A4,  0.5, 72)
    k(bt(21,2),   B4,  1.0, 78, grace=True)
    k(bt(21,3),   A4,  0.5, 70)
    k(bt(21,3.5), G4,  0.5, 68)

    k(bt(22,0),   E4,  1.0, 72)
    k(bt(22,1),   G4,  0.5, 70)
    k(bt(22,1.5), A4,  1.0, 75)
    k(bt(22,2.5), B4,  0.5, 72)
    k(bt(22,3),   D5,  1.0, 78, grace=True)
    k(bt(23,0),   B4,  1.5, 72)
    k(bt(23,2),   A4,  1.0, 68)
    k(bt(23,3),   G4,  1.0, 65)

    k(bt(24,0),   A4,  0.75, 75)
    k(bt(24,1),   B4,  0.5,  78)
    k(bt(24,1.5), D5,  1.0,  82, grace=True)
    k(bt(24,2.5), E5,  0.5,  80)
    k(bt(24,3),   D5,  0.5,  78)
    k(bt(24,3.5), B4,  0.5,  72)
    k(bt(25,0),   A4,  1.5,  72)
    k(bt(25,2),   G4,  1.0,  68)
    k(bt(25,3),   A4,  1.0,  65)

    k(bt(26,0),   B4,  0.5, 72)
    k(bt(26,0.5), D5,  0.5, 75)
    k(bt(26,1),   E5,  1.5, 80, grace=True)
    k(bt(26,2.5), D5,  0.5, 75)
    k(bt(26,3),   B4,  0.5, 70)
    k(bt(26,3.5), A4,  0.5, 68)
    k(bt(27,0),   G4,  2.0, 72)
    k(bt(27,2.5), A4,  1.5, 65)

    # Section D (28-35): ★ PEAK — full power
    k(bt(28,0),   G4,  0.5,  85)
    k(bt(28,0.5), A4,  0.5,  82)
    k(bt(28,1),   B4,  0.5,  85)
    k(bt(28,1.5), D5,  1.0,  92, grace=True)
    k(bt(28,2.5), E5,  0.5,  88)
    k(bt(28,3),   G5,  1.0,  95, grace=True)   # ★★ PEAK NOTE
    k(bt(29,0),   E5,  1.0,  88)
    k(bt(29,1),   D5,  0.5,  82)
    k(bt(29,1.5), B4,  0.5,  78)
    k(bt(29,2),   A4,  1.0,  80)
    k(bt(29,3),   G4,  0.5,  75)
    k(bt(29,3.5), A4,  0.5,  72)

    k(bt(30,0),   B4,  1.0,  82, grace=True)
    k(bt(30,1),   D5,  0.75, 85)
    k(bt(30,2),   E5,  1.0,  88, grace=True)
    k(bt(30,3),   D5,  0.5,  80)
    k(bt(30,3.5), B4,  0.5,  78)
    k(bt(31,0),   A4,  1.0,  78)
    k(bt(31,1),   G4,  1.0,  75)
    k(bt(31,2),   A4,  0.5,  72)
    k(bt(31,2.5), B4,  0.5,  75)
    k(bt(31,3),   G4,  1.0,  70)

    # D 2nd half: descending
    k(bt(32,0),   D5,  0.5, 82)
    k(bt(32,0.5), E5,  0.5, 85)
    k(bt(32,1),   G5,  2.0, 90, grace=True)
    k(bt(32,3),   E5,  0.5, 82)
    k(bt(32,3.5), D5,  0.5, 78)
    k(bt(33,0),   B4,  1.5, 78)
    k(bt(33,2),   A4,  1.0, 72)
    k(bt(33,3),   G4,  0.5, 68)
    k(bt(33,3.5), A4,  0.5, 72)

    k(bt(34,0),   B4,  1.0, 75)
    k(bt(34,1),   A4,  0.75,70)
    k(bt(34,2),   G4,  1.0, 68)
    k(bt(34,3),   E4,  0.5, 62)
    k(bt(34,3.5), G4,  0.5, 65)
    k(bt(35,0),   A4,  1.5, 72)
    k(bt(35,2),   G4,  2.0, 68)

    # A' (36-43): Theme return
    k(bt(36,0),   G4,  0.75, 72)
    k(bt(36,1),   A4,  0.5,  68)
    k(bt(36,1.5), B4,  0.5,  70)
    k(bt(36,2),   D5,  1.5,  78, grace=True)
    k(bt(36,3.5), B4,  0.5,  65)
    k(bt(37,0),   A4,  1.0,  70)
    k(bt(37,1.5), G4,  0.5,  65)
    k(bt(37,2),   A4,  1.0,  68)
    k(bt(37,3),   G4,  1.0,  62)

    k(bt(38,0),   B4,  1.0, 72, grace=True)
    k(bt(38,1),   A4,  0.75,68)
    k(bt(38,2),   G4,  0.5, 65)
    k(bt(38,2.5), E4,  0.5, 60)
    k(bt(38,3),   D4,  1.0, 62)
    k(bt(39,0),   E4,  1.0, 65)
    k(bt(39,1),   G4,  0.5, 62)
    k(bt(39,1.5), A4,  0.5, 60)
    k(bt(39,2),   G4,  2.0, 65)

    k(bt(40,0),   G4,  0.75,65)
    k(bt(40,1),   A4,  0.5, 62)
    k(bt(40,1.5), B4,  0.5, 65)
    k(bt(40,2),   D5,  1.5, 72, grace=True)
    k(bt(40,3.5), E5,  0.5, 70)
    k(bt(41,0),   D5,  1.0, 70)
    k(bt(41,1),   B4,  0.75,65)
    k(bt(41,2),   A4,  1.0, 62)
    k(bt(41,3.5), G4,  0.5, 58)

    k(bt(42,0),   A4,  1.0, 62)
    k(bt(42,1),   G4,  0.5, 58)
    k(bt(42,1.5), E4,  0.5, 55)
    k(bt(42,2),   D4,  1.5, 58)
    k(bt(42,3.5), E4,  0.5, 52)
    k(bt(43,0),   G4,  3.0, 58)

    # Bridge (44-51): Atmospheric
    k(bt(44,0),   E4,  2.0, 52)
    k(bt(44,2.5), G4,  1.5, 50)
    k(bt(45,1),   A4,  2.0, 52)
    k(bt(45,3.5), G4,  0.5, 45)
    k(bt(46,0),   B4,  1.5, 55)
    k(bt(46,2),   A4,  1.0, 50)
    k(bt(46,3.5), G4,  0.5, 48)
    k(bt(47,0),   A4,  2.5, 52)
    k(bt(47,3),   G4,  1.0, 48)

    k(bt(48,0),   E4,  1.5, 50)
    k(bt(48,2),   G4,  1.0, 48)
    k(bt(48,3.5), A4,  0.5, 45)
    k(bt(49,0),   B4,  2.0, 50)
    k(bt(49,2.5), A4,  1.5, 48)
    k(bt(50,0),   G4,  2.0, 48)
    k(bt(50,2.5), E4,  1.5, 42)
    k(bt(51,0),   G4,  3.0, 45)

    # Outro (52-55): Hook fading
    k(bt(52,0),   G4,  0.75, 45)
    k(bt(52,1),   A4,  0.5,  42)
    k(bt(52,1.5), B4,  0.5,  40)
    k(bt(52,2),   D5,  2.0,  48, grace=True)
    k(bt(53,0),   B4,  1.5,  40)
    k(bt(53,2),   G4,  2.0,  38)
    k(bt(54,0),   A4,  2.0,  35)
    k(bt(54,2.5), G4,  1.5,  32)
    k(bt(55,0),   G4,  4.0,  28)

    # ─────────────────────────────────────────────────────────────
    # FLUTE — counter-melody & harmony
    # ─────────────────────────────────────────────────────────────

    fl = [
        # Echo hook (8-11)
        (bt(8,2),   D5, 1.5, 58),
        (bt(9,0),   E5, 1.0, 62), (bt(9,1.5), D5, 0.5, 55),
        (bt(9,2),   B4, 1.0, 58), (bt(9,3.5), A4, 0.5, 52),
        (bt(10,0),  G4, 2.0, 55), (bt(10,2.5),A4, 1.5, 50),
        (bt(11,0),  B4, 2.0, 52),

        # B section (12-19)
        (bt(12,0),  B4, 1.0, 58), (bt(12,1.5),D5, 1.5, 62),
        (bt(13,0),  E5, 2.0, 65), (bt(13,2.5),D5, 1.5, 58),
        (bt(14,0),  B4, 1.0, 58), (bt(14,1.5),A4, 1.5, 55),
        (bt(15,0),  G4, 2.0, 52),
        (bt(16,2),  E5, 1.0, 60), (bt(16,3.5),G5, 0.5, 58),
        (bt(17,0),  E5, 1.5, 62), (bt(17,2),  D5, 1.0, 58),
        (bt(18,0),  B4, 1.5, 55), (bt(18,2.5),A4, 1.5, 50),
        (bt(19,0),  G4, 2.0, 48),

        # C section (20-27)
        (bt(20,0),  E5, 0.5, 68), (bt(20,0.5),G5, 0.5, 72),
        (bt(20,1),  A5, 1.5, 75),
        (bt(20,3),  G5, 0.5, 68), (bt(20,3.5),E5, 0.5, 65),
        (bt(21,0),  D5, 1.5, 68), (bt(21,2),  B4, 1.0, 62),
        (bt(22,0),  A4, 1.0, 60), (bt(22,1.5),B4, 1.0, 62),
        (bt(22,3),  D5, 1.0, 65),
        (bt(23,0),  E5, 1.5, 68), (bt(23,2),  D5, 1.0, 62),
        (bt(24,0),  D5, 1.0, 65), (bt(24,1.5),E5, 1.5, 68),
        (bt(25,0),  G5, 2.0, 72), (bt(25,2.5),E5, 1.5, 65),
        (bt(26,0),  D5, 1.5, 62), (bt(26,2),  B4, 1.0, 58),
        (bt(27,0),  A4, 2.0, 55),

        # D peak duet (28-35)
        (bt(28,0),  D5, 0.5, 75), (bt(28,0.5),E5, 0.5, 78),
        (bt(28,1),  G5, 1.5, 82),
        (bt(28,3),  A5, 1.0, 85),
        (bt(29,0),  G5, 1.5, 80), (bt(29,2),  E5, 1.0, 75),
        (bt(29,3),  D5, 0.5, 70), (bt(29,3.5),E5, 0.5, 72),
        (bt(30,0),  G5, 1.0, 78), (bt(30,1.5),A5, 1.0, 82),
        (bt(30,3),  G5, 0.5, 75), (bt(30,3.5),E5, 0.5, 72),
        (bt(31,0),  D5, 1.5, 72), (bt(31,2),  B4, 1.0, 68),
        (bt(32,0),  B4, 0.5, 72), (bt(32,0.5),D5, 0.5, 75),
        (bt(32,1),  E5, 2.0, 78),
        (bt(33,0),  D5, 1.5, 72), (bt(33,2),  B4, 1.0, 68),
        (bt(34,0),  A4, 1.5, 65), (bt(34,2),  G4, 1.0, 60),
        (bt(35,0),  A4, 2.0, 58),

        # A' echoes (38-43)
        (bt(38,2),  D5, 1.5, 52),
        (bt(39,0),  B4, 1.5, 50), (bt(39,2.5),A4, 1.5, 48),
        (bt(41,0),  E5, 2.0, 50), (bt(41,2.5),D5, 1.5, 48),
        (bt(43,0),  B4, 2.0, 42),

        # Bridge (46-51)
        (bt(46,0),  D5, 3.0, 42),
        (bt(48,0),  B4, 3.0, 38),
        (bt(50,0),  G4, 3.0, 35),
    ]

    for t, p, d, v in fl:
        hnote(midi, TR_FLUTE, CH_FLUTE, t, p, d, v)

    # ─────────────────────────────────────────────────────────────
    # STRINGS — harmonic bed with expression swells
    # ─────────────────────────────────────────────────────────────

    str_pads = [
        (0,  [G2, D4-12, G3], 4, 30, 38),
        (4,  [G2, B3, G3],    4, 38, 48),
        (8,  [E3, B3, E4],    4, 42, 52),
        (12, [G2, D4-12, B3], 4, 48, 58),
        (16, [A3, E4, A4],    4, 48, 58),
        (20, [A3, E4, A4],    4, 52, 65),
        (24, [G2, D4-12, G3], 4, 55, 68),
        (28, [G2, B3, D4],    4, 60, 78),   # peak
        (32, [E3, B3, E4],    4, 58, 72),
        (36, [G2, B3, G3],    4, 48, 55),
        (40, [A3, E4, G3],    4, 42, 50),
        (44, [E3, B3, G3],    4, 38, 45),
        (48, [G2, D4-12, B3], 4, 35, 42),
        (52, [G2, B3, G3],    4, 25, 25),
    ]

    for bar, pitches, dur_bars, v0, vp in str_pads:
        for p in pitches:
            hnote(midi, TR_STR, CH_STR, bt(bar), p, dur_bars * 4.0, v0)
        steps = dur_bars * 8
        for i in range(steps):
            frac = i / steps
            val = v0 + (vp - v0) * (math.sin(frac * math.pi) ** 0.7)
            cctrl(midi, TR_STR, CH_STR, bt(bar) + i * 0.5,
                  CC_EXPRESSION, min(127, int(val * 127 / 100)))

    # ─────────────────────────────────────────────────────────────
    # KALIMBA — rhythmic sparkle (bars 12-43)
    # ─────────────────────────────────────────────────────────────

    kalimba_scale = [G4, A4, B4, D5, E5, D5, B4, A4]
    ki = 0
    for bar in range(12, 44):
        vb = 42
        if 28 <= bar < 36: vb = 55
        elif bar >= 36: vb = 38

        if bar % 2 == 0:
            placements = [(0.5, 0.4), (2.5, 0.4)]
        else:
            placements = [(1, 0.4), (3, 0.4), (3.5, 0.3)]

        for beat, dur in placements:
            p = kalimba_scale[ki % len(kalimba_scale)]
            ki += 1
            hnote(midi, TR_KALIMBA, CH_KALIMBA, bt(bar, beat), p, dur,
                  vb + random.randint(-3, 3))

    # ─────────────────────────────────────────────────────────────
    # CELESTA — high sparkle accents
    # ─────────────────────────────────────────────────────────────

    cel = [
        (bt(4,0),   G5, 0.5, 40),  (bt(4,3.5),  D6, 0.3, 35),
        (bt(8,0),   G5, 0.5, 48),  (bt(8,3),    E6, 0.3, 42),
        (bt(12,2),  B5, 0.5, 50),
        (bt(16,0),  D6, 0.5, 52),  (bt(16,3),   G5, 0.3, 48),
        (bt(20,0.5),A5, 0.5, 55),  (bt(20,2),   D6, 0.3, 50),
        (bt(22,1),  E6, 0.5, 52),
        (bt(24,3.5),G5, 0.3, 50),
        (bt(28,0),  D6, 0.5, 58),  (bt(28,2.5), G5, 0.5, 52),
        (bt(29,1.5),A5, 0.3, 55),
        (bt(30,3),  B5, 0.5, 55),
        (bt(32,0),  G6, 0.5, 58),  (bt(32,3),   D6, 0.3, 52),
        (bt(34,2),  A5, 0.5, 48),
        (bt(36,0.5),G5, 0.5, 42),
        (bt(40,0),  D6, 0.5, 38),
        (bt(44,2),  G5, 0.5, 32),
        (bt(48,0),  B5, 0.5, 28),
        (bt(52,0),  G5, 0.5, 25),
    ]

    for t, p, d, v in cel:
        hnote(midi, TR_CELESTA, CH_CELESTA, t, p, d, v)

    # ─────────────────────────────────────────────────────────────
    # PERCUSSION — festival groove
    # GM Perc: 45=Low Tom (taiko sub), 76=Hi Woodblock, 77=Lo Woodblock,
    #          81=Triangle, 70=Maracas, 54=Tambourine, 49=Crash
    # ─────────────────────────────────────────────────────────────

    LOW_TOM, WOOD_HI, WOOD_LO = 45, 76, 77
    TRIANGLE, SHAKER, TAMB, CRASH = 81, 70, 54, 49

    for bar in range(BARS):
        sec = section_of(bar)
        vb = sec_vel[sec]
        if vb < 30:
            continue

        btime = bt(bar)

        # Taiko: 1 and 3 in active sections
        if sec in ('B', 'C', 'D', 'Ap'):
            hnote(midi, TR_PERC, CH_PERC, btime, LOW_TOM, 0.5, vb)
            if sec in ('C', 'D'):
                hnote(midi, TR_PERC, CH_PERC, btime + 2, LOW_TOM, 0.5, vb - 8)

        # Woodblock: rhythmic backbone
        hnote(midi, TR_PERC, CH_PERC, btime, WOOD_LO, 0.25, vb - 5)
        if sec not in ('bridge', 'outro'):
            hnote(midi, TR_PERC, CH_PERC, btime + 1, WOOD_HI, 0.25, vb - 10)
            hnote(midi, TR_PERC, CH_PERC, btime + 2, WOOD_LO, 0.25, vb - 8)
            hnote(midi, TR_PERC, CH_PERC, btime + 3, WOOD_HI, 0.25, vb - 10)

        # Shaker offbeats
        if sec in ('B', 'C', 'D', 'Ap'):
            for beat in [0.5, 1.5, 2.5, 3.5]:
                hnote(midi, TR_PERC, CH_PERC, btime + beat, SHAKER, 0.2, vb - 15)

        # Triangle every 2 bars
        if bar % 2 == 0 and sec not in ('intro', 'outro'):
            hnote(midi, TR_PERC, CH_PERC, btime, TRIANGLE, 1.5, vb - 5)

        # Tambourine
        if sec in ('C', 'D'):
            hnote(midi, TR_PERC, CH_PERC, btime, TAMB, 0.5, vb - 8)
            hnote(midi, TR_PERC, CH_PERC, btime + 2, TAMB, 0.5, vb - 12)
            if sec == 'D':
                hnote(midi, TR_PERC, CH_PERC, btime + 1, TAMB, 0.5, vb - 15)
                hnote(midi, TR_PERC, CH_PERC, btime + 3, TAMB, 0.5, vb - 15)

        # Crash at section transitions
        if bar in (4, 12, 20, 28, 36):
            hnote(midi, TR_PERC, CH_PERC, btime, CRASH, 2.0, vb + 5)

    return midi


# ─── Write files ─────────────────────────────────────────────────────

if __name__ == "__main__":
    import os

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "assets")
    os.makedirs(out, exist_ok=True)

    lobby = create_lobby()
    lp = os.path.join(out, "lobby_loop.mid")
    with open(lp, "wb") as f:
        lobby.writeFile(f)
    print(f"✓ Lobby:  {lp}")
    print(f"  72 BPM · 40 bars · ~2:13 · D pentatonic")
    print(f"  8 tracks: Harp, Koto, Strings, Shakuhachi, Erhu, Glockenspiel, Bells, Choir\n")

    ingame = create_ingame()
    ip = os.path.join(out, "ingame_loop.mid")
    with open(ip, "wb") as f:
        ingame.writeFile(f)
    print(f"✓ InGame: {ip}")
    print(f"  96 BPM · 56 bars · ~2:20 · G pentatonic")
    print(f"  8 tracks: Koto, Flute, Shamisen, Strings, Kalimba, Celesta, Percussion, Bass\n")

    print("Open in GarageBand → map instruments → export m4a")
