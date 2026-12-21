"""Run all inherited regressions on V6.8.5 and the unchanged V6.8.1 library."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8_1 as previous
from stream_v6_8_5 import NEW


if __name__ == '__main__':
    suite = previous.old
    base = suite.prev.previous.previous.previous.baseline
    base.compare(version=NEW, south=list(base.south_doors()), test_heads=previous.full)
    assert len(suite.pairs) == 2 and suite.pairs[0] == suite.pairs[1]
    assert len(suite.prev.signatures) == 2 and suite.prev.signatures[0] == suite.prev.signatures[1]
    print('PASS V6.8.5 pair', flush=True)
    previous.kit()
