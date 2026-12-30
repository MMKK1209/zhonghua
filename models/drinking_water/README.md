# 饮水机

[近景](../../previews/Drinking_Water/Hero.jpg) · [正面](../../previews/Drinking_Water/Front.jpg) · [侧面](../../previews/Drinking_Water/Side.jpg) · [面板](../../previews/Drinking_Water/Panel.jpg) · [接水盘](../../previews/Drinking_Water/Tray.jpg) · [排水管](../../previews/Drinking_Water/Pipes.jpg) · [远景](../../previews/Drinking_Water/LOD1.jpg) · [检查记录](../../previews/Drinking_Water/check.txt)

![黑色机身，不锈钢接水处](../../previews/Drinking_Water/Hero.jpg)

全校通用的一款立式直饮水机，照 A.O. 史密斯“黑金刚” BZR800-T6H 做。[WaterDispenser.blend](assets/WaterDispenser.blend) 里有近景 LOD0 和远景 LOD1，贴图内嵌，可以单独拿走。GLB 在 [glb](glb/)。教学楼 0.2.6 用同一套构造放了 6 台，布置见 `scripts/teaching_water_0_2_6.py`，其他楼还没有摆。

## 部件

| 对象 | 内容 | 面数（近景 / 远景三角面） |
| --- | --- | --- |
| `SM_饮水机` | 主机，503 × 495 × 1660 mm | 10316 / 2184 |
| `SM_饮水机_前置滤芯` | 挂墙滤瓶，在主机左侧 | 1176 / 440 |
| `SM_饮水机_进水软管` | 墙上角阀到滤芯，再到机背 | 1488 / 492 |
| `SM_饮水机_排水管` | 机背到主机右侧的地面接口 | 2328 / 284 |

## 用法

- **原点。** 米制，Z 向上。墙面为 Y = 0，朝 −Y 伸出，原点在墙根地面、机身中线。机背离墙 50 mm，留给水管，所以从墙面算占地深 545 mm。
- **宽度。** 主机宽 503 mm。带滤芯和水管时，左侧到 −0.55 m，右侧到 +0.38 m。
- **不要水管时。** 隐藏或删掉三个子对象。滤芯和进水软管要一起去掉，否则软管会断开；排水管可以单独去掉。
- **换颜色。** 机身是单独的材质 `饮水机 | 机身 · 黑色喷涂(可换色)`。
- **改屏幕或标识。** 改 `scripts/drinking_water_art.py`，重画后重建。

## 依据

- **用户说明（2026-12-30）。** A.O. 史密斯，黑色机身，出水口和接水处是不锈钢，确认为这一机型。
- **厂家参数页。** 宽、深、高，取水高 397 mm，开档 183 mm；外形和面板照产品图。
- **换算。** 其余尺寸按参数页的正、侧面剪影量，误差约 ±5 mm。模型里背板到接水盘前沿是 193 mm，与“开档 183”差 10 mm，参数页没有说明量法。
- **推定。** 脚轮细部、扣手内部、机背接口、防烫标识的位置和样式；前置滤芯、进水软管和排水管有没有、样式和走向。
- **按用户同意没有做。** 品牌字和二维码。

没有本校照片，本校机器的实测尺寸、位置和水管接法都没有核实。截图和来源索引在仓库外 `references/饮水机/`。每个对象的“依据”“可信度”“未核实”写在属性里。

## 没做

碰撞体、柜门开合、机内零件、电源线。没有导入 UE5 或 CS2，没有引擎测试。

## 重建

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-P')
python scripts/drinking_water_art.py
& $blender @flags scripts/drinking_water.py
& $blender @flags scripts/check_drinking_water.py -- log
```

`-- saveonly` 只写模型，`-- shots Front Tray` 只出指定的图。重建会覆盖同名文件，手工改过的先另存。构建脚本用到 `restroom_set.py` 和 `classroom_set.py` 的构造函数。
