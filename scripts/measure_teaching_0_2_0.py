"""教学楼 0.2.0 样板间与照片的量测比对。普通 Python（要 numpy）。

python scripts/measure_teaching_0_2_0.py        写 previews/Teaching_0_2_0/measure.csv

把人工读的像素沿视线投到物件所在的面，读出坐标，与构建数据比。讲台一侧用 IMG_7455，北窗用 IMG_7454。照片是另一间同型教室，坐标换到样板间。
只比不受楼层影响的位置和大小；格栅、灯、门窗顶的高度在二层改过，不比。多数项参与过定尺寸，只说明自洽。
"""
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_teaching_0_2_0 as C
import teaching_room_0_2_0 as R
from teaching_plan import F

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_2_0/measure.csv'
Z = F[R.K]
rows = []


def add(what, cam, uv, plane, at, axis, model, used=True):
    p = C.ray(cam, *uv, plane, at)
    v = float(p['xyz'.index(axis)])-(Z if axis == 'z' else 0)
    rows.append((what, {'RoomFront': 'IMG_7455', 'RoomBack': 'IMG_7454'}[cam], round(v, 2), round(model, 2), round(v-model, 2), '是' if used else '否'))


A, N = 'RoomFront', 'RoomBack'
k, y0, z0 = R.K_BOARD, R.BOARD_Y, R.BOARD_Z
w = R.XF
add('白板左边', A, (883, 430), 'x', w, 'y', y0+2.7*k)
add('白板右边', A, (1750, 430), 'x', w, 'y', y0-2.7*k)
add('白板顶', A, (1318, 324), 'x', w, 'z', z0+1.29*k)
add('白板底', A, (1318, 540), 'x', w, 'z', z0)
add('白板窄边板与书写板的接缝', A, (988, 430), 'x', w, 'y', y0+(.17+2.13)*k, False)
add('白板中缝', A, (1343, 430), 'x', w, 'y', y0+(2.13-2.22)*k, False)
add('墙裙顶', A, (1780, 488), 'x', w, 'z', R.DADO)
add('国旗左边', A, (1276, 278), 'x', w, 'y', y0+.24*k)
add('国旗右边', A, (1352, 278), 'x', w, 'y', y0-.24*k)
add('国旗底', A, (1314, 304), 'x', w, 'z', R.SIGN_Z+1.37*k)
add('国旗顶', A, (1314, 252), 'x', w, 'z', R.SIGN_Z+1.69*k)
add('电子钟左边', A, (1684, 287), 'x', w, 'y', R.CLOCK_Y+.255)
add('电子钟右边', A, (1768, 287), 'x', w, 'y', R.CLOCK_Y-.255)
add('挂屏左边', A, (1749, 440), 'x', w, 'y', R.TV_Y+.62*R.K_TV)
add('挂屏右边', A, (1913, 440), 'x', w, 'y', R.TV_Y-.62*R.K_TV)
add('挂屏顶', A, (1830, 391), 'x', w, 'z', R.TV_Z+.355*R.K_TV)
add('挂屏底', A, (1830, 487), 'x', w, 'z', R.TV_Z-.355*R.K_TV)
f = R.LECTERN[0]-.36*R.K_LECTERN
add('讲桌左边', A, (1187, 680), 'x', f, 'y', R.LECTERN[1]+.7*R.K_LECTERN)
add('讲桌右边', A, (1450, 680), 'x', f, 'y', R.LECTERN[1]-.7*R.K_LECTERN)
add('讲桌顶', A, (1318, 551), 'x', f, 'z', 1.068*R.K_LECTERN)
add('讲台左端', A, (892, 730), 'x', R.STAGE['x'], 'y', R.STAGE['y1'], False)
n = 17.70
add('北窗西边', N, (1214, 450), 'y', n, 'x', -78.436, False)
add('北窗粗竖梃', N, (1290, 450), 'y', n, 'x', R.UNITS_N[0][0][1])
add('北面白墙垛西边', N, (1472, 480), 'y', n, 'x', R.PIER_N[0])
add('北面白墙垛东边', N, (1503, 480), 'y', n, 'x', R.PIER_N[1])
add('北窗东边', N, (1728, 480), 'y', n, 'x', -73.73, False)
add('北窗窗台', N, (1380, 520), 'y', n, 'z', .75, False)

if __name__ == '__main__':
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        c = csv.writer(f, lineterminator='\n')
        c.writerow(('项目', '照片', '照片量得', '模型', '差', '定尺寸用过'))
        c.writerows(rows)
    bad = [r for r in rows if abs(r[4]) > .10]
    print(len(rows), '项，', len(rows)-len(bad), '项在 0.10 m 内')
    for r in rows:
        print(*r)
