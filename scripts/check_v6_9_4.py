"""Run all inherited regressions on V6.9.4 under the earlier names. Arguments as in check_v6_9_3: STREAM, or 'shell'."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8_8 as previous
from stream_v6_9_4 import NEW
from tidy_v6_9 import legacy

previous.NEW = NEW
previous.STORE = Path(tempfile.gettempdir())/'stream_v6_9_4_check'

if __name__ == '__main__':
    what = sys.argv[-1]
    legacy()
    if what == 'STREAM':
        (previous.STORE/(what+'.pkl')).unlink(missing_ok=True)
    {'shell': previous.shell}.get(what, lambda: previous.one(what))()
