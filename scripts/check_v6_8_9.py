"""Run all inherited regressions on V6.8.9. Same checks and arguments as check_v6_8_8:
STREAM | Zhonghua_Yuhua | kit side by side, then 'pair'."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8_8 as previous
from stream_v6_8_9 import NEW

previous.NEW = NEW
previous.STORE = Path(tempfile.gettempdir())/'stream_v6_8_9_check'

if __name__ == '__main__':
    what = sys.argv[-1]
    if what == 'pair':
        text = StringIO()
        with redirect_stdout(text):
            previous.pair()
        print(text.getvalue().replace('V6.8.8', 'V6.8.9'), end='', flush=True)
    else:
        {'kit': previous.previous.kit, 'shell': previous.shell}.get(what, lambda: previous.one(what))()
