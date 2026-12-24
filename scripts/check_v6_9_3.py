"""Run all inherited regressions on V6.9.3 under the earlier names. Arguments as before:
STREAM, or 'shell'. The campus file is checked by audit_campus_0_1_1.py. The parts library is still V6.9, so 'kit' is not repeated."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8_8 as previous
from stream_v6_9_3 import NEW
from tidy_v6_9 import legacy

previous.NEW = NEW
previous.STORE = Path(tempfile.gettempdir())/'stream_v6_9_3_check'

if __name__ == '__main__':
    what = sys.argv[-1]
    legacy()
    if what in ('STREAM', 'Zhonghua_Yuhua'):                  # a failed run must not leave an older result for 'pair'
        (previous.STORE/(what+'.pkl')).unlink(missing_ok=True)
    {'pair': previous.pair, 'shell': previous.shell}.get(what, lambda: previous.one(what))()
