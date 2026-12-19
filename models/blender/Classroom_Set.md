# 中华中学通用课桌椅

以雨花校区教室里的灰色课桌椅为准。款式已由项目负责人对照照片确认,尺寸是按国标和照片比例估算的,没有实测。

## 文件

| 用途 | 文件 |
|---|---|
| Blender 源文件 | [Classroom_Set.blend](Classroom_Set.blend) |
| 通用导出 | `models/export/Classroom_Desk_LOD0.glb`、`Classroom_Chair_LOD0.glb`,以及各自的 LOD1 |
| 生成脚本 | [classroom_set.py](../../scripts/classroom_set.py) |
| 检查脚本 | [check_classroom_set.py](../../scripts/check_classroom_set.py) |
| 预览 | [Set.png](../../previews/Classroom_Set/Set.png) 等 11 张 |

Blender 文件里有三个集合:`单体`(高模)、`LOD1`(低模)、`双人组`(两桌两椅的摆放)。高模的桌、椅和双人组已标记为资产,可以在资产浏览器里直接拖用。
单位为米,原点在落地中心,+Y 朝讲台。

| | LOD0 三角面 | LOD1 三角面 |
|---|---|---|
| 课桌 | 5,220 | 2,088 |
| 课椅 | 30,328 | 3,288 |

LOD0 的靠背和座面圆孔都是真孔,各 196 个。LOD1 用贴图画孔,适合中远景和整间教室。

## 尺寸

| 部位 | 数值 | 来源 |
|---|---|---|
| 桌面 | 600 × 400 mm,高 730 mm | GB/T 3976-2014 的 2 号 |
| 座面高 | 420 mm | GB/T 3976-2014 的 2 号 |
| 椅壳曲线 | 见下表 | 按 GB/T 3976-2014 的 2 号和常用坐姿要求设计 |
| 靠背上缘高 | 820 mm | 按照片估算。比国标 2 号的 750 mm 高 |
| 书斗 | 宽 470 mm,高 145 mm | 按照片估算 |
| 书斗下净空 | 560 mm | 由书斗高度得出。国标 2 号要求不少于 600 mm |

靠背上缘高和书斗下净空这两处和国标对不上,模型以照片为准。实物也可能是更大的型号,需要量一下才能定。

## 椅子的人机尺寸

数值由检查脚本从成品网格上量出。

| 项目 | 模型 | 国标 2 号 |
|---|---|---|
| 腰部支撑点距座面 | 232 mm | 220 mm |
| 座面有效深 | 380 mm | 380 mm |
| 座面宽 | 404 mm | 不少于 360 mm |
| 座面后倾 | 1.1° | 0–2° |
| 支撑点以上后倾 | 9.0° | 6–12° |
| 座面左右凹面半径 | 1350 mm | 大于 500 mm |
| 骶骨处让空 | 18 mm | 无规定 |
| 腰部左右包裹半径 | 约 600 mm | 无规定 |

座面前缘向下圆弧过渡,减少对大腿后侧的压迫。

## 依据

| 部位 | 情况 |
|---|---|
| 单人桌面、灰色书斗、双挂钩、立柱、弧顶靠背、交错圆孔、背后双支撑 | 雨花校区照片直接可见 |
| 套管、横梁与网篮的细节,书斗开口,椅子弯管、斜腿和低位横杆 | 初一课堂照片可见。那张照片没有注明校区 |
| 桌面内凹弧边 | 初一课堂照片可见,雨花校区照片看不清 |
| 课桌落地脚管、桌面和座面下的连接件、脚垫形状、靠背圆孔区下沿 | 推定 |
| 座面有通风孔 | 项目负责人说明。孔的位置、数量和孔径按靠背的样式推定 |
| 椅壳侧面曲线 | 按人机尺寸设计,照片里看不清真实曲线 |

照片来源:

- 雨花校区教室:[听江苏,2022-08](https://www.vojs.cn/2014new/c/b/a/content_6162.shtml)、[三菱重工空调案例](http://static.chinaiol.com/upload/image/202211/22/6380473721140229747973389.jpg)
- 初一课堂:[南京艺术学院,2024-05](https://media.nua.edu.cn/2024/0529/c3550a107053/page.htm)

## 重新生成

在 `CS2-Map` 目录运行。会覆盖 `Classroom_Set.blend`、GLB 和预览,手工改过的文件请先另存。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/classroom_set.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_classroom_set.py
```

尺寸集中在生成脚本开头。拿到实测数据后改那几行,重新运行即可。`-- draft` 只出草图,`-- saveonly` 只写模型。
