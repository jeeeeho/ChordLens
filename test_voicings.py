"""Run with: python -m unittest -v"""
import unittest
from voicings import NOTES, QUALITIES, TUNING, chord_tones, find_voicings

class VoicingTests(unittest.TestCase):
    def test_bm7_tones(self):
        self.assertEqual([n for _, _, n in chord_tones('B', 'm7')], ['B', 'D', 'F#', 'A'])

    def test_c_major_open_shape(self):
        self.assertIn((-1, 3, 2, 0, 1, 0), [v.frets for v in find_voicings('C', 'Major')])

    def test_bm7_barre(self):
        self.assertIn((-1, 2, 4, 2, 3, 2), [v.frets for v in find_voicings('B', 'm7')])

    def test_all_120_chords(self):
        for root in NOTES:
            for quality in QUALITIES:
                with self.subTest(root=root, quality=quality):
                    target = {pc for pc, _, _ in chord_tones(root, quality)}
                    results = find_voicings(root, quality)
                    self.assertTrue(results)
                    self.assertEqual(len(results), len({v.frets for v in results}))
                    self.assertEqual([v.score for v in results], sorted(v.score for v in results))
                    for v in results:
                        pitches = [base + f for base, f in zip(TUNING, v.frets) if f >= 0]
                        self.assertEqual({p % 12 for p in pitches}, target)
                        self.assertEqual(min(pitches) % 12, NOTES.index(root))
                        self.assertLessEqual(v.span, 3)
                        self.assertTrue(all(-1 <= f <= 12 for f in v.frets))

    def test_inversions(self):
        results = find_voicings('C', 'Major', root_bass=False)
        self.assertTrue(any(v.bass != 0 for v in results))

    def test_span_filter(self):
        narrow = find_voicings('B', 'm7', max_span=2)
        wide = find_voicings('B', 'm7', max_span=4)
        self.assertTrue(set(v.frets for v in narrow) <= set(v.frets for v in wide))

if __name__ == '__main__':
    unittest.main()
