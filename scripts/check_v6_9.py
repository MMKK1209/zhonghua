"""Run all inherited regressions on V6.9 under the earlier names. Arguments as before:
STREAM | Zhonghua_Yuhua | kit side by side, then 'pair'."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8_8 as previous
from stream_v6_9 import NEW
from tidy_v6_9 import legacy

previous.NEW = NEW
previous.STORE = Path(tempfile.gettempdir())/'stream_v6_9_check'

if __name__ == '__main__':
    what = sys.argv[-1]
    legacy()
    if what == 'pair':
        text = StringIO()
        with redirect_stdout(text):
            previous.pair()
        print(text.getvalue().replace('V6.8.8', 'V6.9'), end='', flush=True)
    else:
        {'kit': previous.previous.kit, 'shell': previous.shell}.get(what, lambda: previous.one(what))()
