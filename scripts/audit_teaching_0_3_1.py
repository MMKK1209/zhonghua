"""教学楼 0.3.1 的回归：沿用 audit_teaching_0_3_0.py 的各项任务，只改输出目录。屋面本身由 check_roof_farm.py 检查。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_3_1.py -- 任务
"""
from pathlib import Path

f = Path(__file__).resolve().parent/'audit_teaching_0_3_0.py'
t = f.read_text(encoding='utf-8')
a = "HERE = 'previews/Teaching_0_3_0'"
assert t.count(a) == 1
exec(compile(t.replace(a, "HERE = 'previews/Teaching_0_3_1'"), str(f), 'exec'), {**globals(), '__file__': str(f)})
