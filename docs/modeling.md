# i518 模型维护

## 从哪里改

五个命令入口保留在 `scripts/`。实现位于 `scripts/i518/`，建模、贴图、导出和验证分别加载所需依赖。纯数学轮廓和尺寸可以直接在 Python 中测试。

| 需求 | 修改位置 | 复核重点 |
| --- | --- | --- |
| 调整机身尺寸或键距 | `dimensions.py` | 实体、贴图与导出锚点使用同一组坐标 |
| 修改轮廓、拉伸或法线处理 | `geometry/profiles.py`、`solids.py`、`mesh.py` | 单位、顶点绕序、锐边和 UV |
| 改前壳、键帽、方向键或镜组 | `components/` 对应部件 | 装配顺序、按键可分离性和透明件间隙 |
| 修改背壳与底部接口 | `components/back.py`、`frame.py`、`ports.py` | 接缝宽度、端部侧影和开孔通路 |
| 修改配色或表面反光 | `materials/variants.py`、`surfaces.py`、`optics.py` | 同一材质槽在两款机型上的语义一致 |
| 重绘字印 | `textures/glyphs.py`、`keypad.py`、`navigation.py`、`logos.py`、`back.py` | 字符比例、键缝留白和透明区域 |
| 调整场景 | `assembly.py`、`studio.py` | 层级、命名、黑白机型间距和布光 |
| 修改实时资产 | `export/` | 网格岛、锚点、烘焙、材质转换与清单 |
| 增加对照视角或导出断言 | `validation/` | 渲染机位、对照图及 GLB 契约分别维护 |

## 尺寸与贴图

单机原点在底端中线，X 向右，Z 向上，正面朝 −Y，背面朝 +Y。建模参数以毫米书写，乘 `MM` 换算为米。装配时黑色款整体横移 68 mm，导出时两款根节点分别归零。修改部件位置时应使用单机坐标。

- **键盘**以细节图 1、8 定位，以白色 1、4 和黑色 1 检查反光及背光下的字形。每颗键的中心由 `KEY_COLUMNS` 与 `KEY_ROWS` 求得。数字和字母独立定位。1～5 键右侧的输入法笔画按墨迹外廓填充，保留起笔、收笔和转折处的粗细变化。0 键右侧的四个空心方框中，左上方框最大。路径在屏幕坐标系中绘制，Y 向下，因此高度要从键盘上沿反算。
- **背面字带**参照细节图 2 和白色 3。整张背图宽高对应 47 × 113 mm，两个方向的像素密度不同。先给画布设置分轴比例，再将文字旋转 90°，保证字形、轨迹和圆心的物理比例。SRS 轮廓由曲线构成，微型副标按实际字形边界缩放。
- **背壳**以细节图 2、3、9 估算中央拱高和收弧范围。通过 `SIDE_ROLL`、`END_ROLL` 分别调整横向和纵向过渡，`BACK_CROWN` 控制中央起伏。每个圆角沿中框轮廓采样 24 段，向内逐渐过渡到四次曲线，避免等高线在圆心汇成尖点。用条形灯斜照四角，检查反射亮带是否平滑。镜头外圈、网孔和底板共用背壳高度函数，也需核对贴合情况。
- **接口**参照白色 8、黑色 6 及细节图 5、9。底板由背壳母体求交得到，外轮廓向内缩出装配缝。耳机孔座的窄平面与中框底边共用 `Z_SHELL_BOT`，后半圈以圆角接入背壳。Micro-USB 的孔口通过 `bottom_surface_z` 贴合底板弧面。两处孔口均沿用机身材质，深色卷边相对各自孔口内收约 0.36 mm，深度按照片估算。

## 重建和回归

在 Blender 仓库根目录执行以下步骤。生成脚本会更新贴图和场景，渲染脚本会同步 README 预览图。

```bash
blender --background --python-exit-code 1 --python scripts/generate_textures.py
python3 -m unittest discover -s tests -v
blender --background --python-exit-code 1 --python scripts/build_i518.py
blender --background i518.blend --python-exit-code 1 --python tests/check_blend.py
blender --background i518.blend --python-exit-code 1 --python scripts/render_validation.py
```

单测使用 Python 和 Pillow。场景检查会核对封闭网格、法线方向、接口射线的首个命中物体，以及内嵌贴图和磁盘 PNG 的字节一致性。渲染检查可通过 `BBK_VALIDATION_SAMPLES` 调整采样数。重点查看 `*_keypad_macro.png`、`*_back_print.png`、`white_left_profile.png` 和 `compare_bottom_detail.png`。

回到联合工作区运行 `just assets`，等本地资产同步完成后运行 `just test-contracts`。若几何修改改变了面数，先核对两个机型的实际三角面数、按键拆分前后面数和网格完整性，再更新 `validation/contract.py` 中的固定值。只改文字或材质时，面数应保持不变。
