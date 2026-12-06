"""Pitch-class calculations and constrained guitar-voicing search."""
from dataclasses import dataclass
from itertools import product
from functools import lru_cache

NOTES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')
# MIDI pitches, low E to high E, standard tuning.
TUNING = (40, 45, 50, 55, 59, 64)
STRINGS = ('E', 'A', 'D', 'G', 'B', 'e')
QUALITIES = {
    'Major': ('', (0, 4, 7), ('1', '3', '5')),
    'Minor': ('m', (0, 3, 7), ('1', 'b3', '5')),
    '7': ('7', (0, 4, 7, 10), ('1', '3', '5', 'b7')),
    'maj7': ('maj7', (0, 4, 7, 11), ('1', '3', '5', '7')),
    'm7': ('m7', (0, 3, 7, 10), ('1', 'b3', '5', 'b7')),
    'm9': ('m9', (0, 3, 7, 10, 14), ('1', 'b3', '5', 'b7', '9')),
    'dim': ('dim', (0, 3, 6), ('1', 'b3', 'b5')),
    'dim7': ('dim7', (0, 3, 6, 9), ('1', 'b3', 'b5', 'bb7')),
    'sus2': ('sus2', (0, 2, 7), ('1', '2', '5')),
    'sus4': ('sus4', (0, 5, 7), ('1', '4', '5')),
}
# Diatonic letter spelling (e.g. Bb major uses Bb, D, F).
LETTERS = 'CDEFGAB'
NATURAL = (0, 2, 4, 5, 7, 9, 11)

def chord_tones(root, quality):
    """Return pitch classes, interval labels and correctly spelled note names."""
    if root not in NOTES or quality not in QUALITIES:
        raise ValueError('Unknown root or chord quality')
    r = NOTES.index(root)
    _, intervals, labels = QUALITIES[quality]
    result = []
    for semitones, label in zip(intervals, labels):
        pc = (r + semitones) % 12
        degree = int(label.lstrip('b#'))
        letter = (LETTERS.index(root[0]) + degree - 1) % 7
        accidental = (pc - NATURAL[letter] + 6) % 12 - 6
        name = LETTERS[letter] + ('#' * accidental if accidental >= 0 else 'b' * -accidental)
        result.append((pc, label, name))
    return tuple(result)

@dataclass(frozen=True)
class Voicing:
    frets: tuple
    bass: int
    span: int
    score: int

    @property
    def position(self):
        return min((f for f in self.frets if f > 0), default=0)

    @property
    def tab(self):
        return ' '.join('x' if f < 0 else str(f) for f in self.frets)

@lru_cache(maxsize=128)
def find_voicings(root, quality, max_fret=12, max_span=3, root_bass=True):
    """Enumerate all chord-tone-only shapes, with full pitch-class coverage.

    -1 means muted, 0 means open. max_span is highest minus lowest fretted
    note (open strings excluded). Score is a playability heuristic, not a
    guarantee that a human can finger a shape.
    """
    if not 1 <= max_fret <= 15 or not 0 <= max_span <= 5:
        raise ValueError('Unsupported fret range or span')
    tones = {pc for pc, _, _ in chord_tones(root, quality)}
    root_pc = NOTES.index(root)
    choices = [[-1] + [f for f in range(max_fret + 1)
                      if (base + f) % 12 in tones] for base in TUNING]
    results = []
    for frets in product(*choices):
        used = [(i, f) for i, f in enumerate(frets) if f >= 0]
        if len(used) < len(tones):
            continue
        pitches = [TUNING[i] + f for i, f in used]
        if {p % 12 for p in pitches} != tones:
            continue
        bass = min(pitches) % 12
        if root_bass and bass != root_pc:
            continue
        pressed = [f for _, f in used if f > 0]
        span = max(pressed) - min(pressed) if pressed else 0
        if span > max_span:
            continue
        # A conservative, rough finger-count estimate: a lowest-fret barre
        # can share one finger only when it does not cross an open string.
        fingers = len(pressed)
        if pressed:
            low = min(pressed)
            barre = [i for i, f in used if f == low]
            if len(barre) > 1 and all(frets[i] != 0 for i in range(barre[0], barre[-1] + 1)):
                fingers -= len(barre) - 1
        if fingers > 4:
            continue
        holes = sum(frets[i] < 0 for i in range(used[0][0], used[-1][0] + 1))
        pos = min(pressed, default=0)
        score = span * 5 + fingers * 3 + holes * 6 + pos + (6 - len(used)) * 2
        results.append(Voicing(frets, bass, span, score))
    return tuple(sorted(results, key=lambda v: (v.score, v.position, v.frets)))
