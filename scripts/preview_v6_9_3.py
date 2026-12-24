"""Render V6.9.3 from fixed cameras, before (V6.9.2) and after. Options as in preview_v6_9_2: draft, only KEY..., old | new, gpu."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_v6_9_2 as base
from stream_v6_9_3 import NEW, OLD, OUT

base.OLD, base.NEW, base.OUT = OLD, NEW, OUT
# Building frame, metres: eye, target, lens in mm, lamp in watts (0 outdoors).
base.SHOTS = {
    'Corner': ((-12.5, -31, 7.0), (6, -3, 9.0), 26, 0),       # references/stream_39
    'WestStair': ((-1.1, -20.5, 7.1), (-1.1, -5, 7.9), 24, 0),
    'Edge': ((15, -15, 12.9), (4, 1, 8.8), 22, 0),
    'Entry': ((21, -17, 5.7), (37, -2, 7.7), 26, 0),          # references/stream_53
    'Deck': ((4.5, 1.2, 10.6), (34, -3.4, 9.6), 20, 0),
    'Doors': ((40.6, 1.0, 10.7), (44.5, 9.2, 9.5), 18, 0),
    'EastDoors': ((58.9, 1.0, 10.7), (65, 10.5, 9.7), 18, 0),
    'EastEnd': ((66, -1.0, 10.7), (80, 0, 9.4), 20, 0),
    'Under': ((-10, -13, 5.4), (3, 0, 7.4), 20, 0)}

if __name__ == '__main__':
    base.main()
