# BBK i518 模型资产

[![Blender](https://img.shields.io/badge/Blender-5.3%2B-E87D0D?logo=blender&logoColor=white)](#快速开始)
[![Asset](https://img.shields.io/badge/Asset-BBK%20i518-2f6f9f)](#项目范围)
[![English README](https://img.shields.io/badge/README-English-blue)](README_en.md)

简体中文 | [English](README_en.md)

这是 **bbk-cappuccino** 系列的模型资产仓库，为步步高（BBK）i518 音乐手机提供可复用的 Blender 模型、材质纹理和验证渲染。

系列项目由几个相互配合的部分组成：

- [`qemu`](../../qemu/README.md) 负责 i518B 固件、设备和系统行为的模拟，可视为系列的后端。
- 本仓库负责手机外观与展示资产，供未来的前端项目加载、渲染和交互。
- 未来的前端项目将把模拟器输出与本仓库的模型资产组合成可操作的桌面体验。

当前仓库专注于资产生产和验证，不包含模拟器运行时或前端应用。

## 项目范围

当前交付内容包括：

- `i518.blend`，白色和黑色两种配色的完整手机模型。
- 正面屏幕、听筒、按键、方向键、软键和背面摄像头等细节几何体。
- 底部 Micro-USB、3.5 mm 耳机孔、麦克风和挂绳孔等结构细节。
- 由 Cairo 生成的品牌标志、键盘、导航键、背面标识和屏幕纹理。
- 基于实机照片的参考资料，以及多角度 Cycles 验证图和对比图。

模型采用真实尺寸建模。机身约为 `47 × 113 × 13.6 mm`，屏幕活动区域约为 `38 × 50 mm`。Blender 中 1 个单位对应 1 米，脚本中的尺寸常量统一使用米和毫米换算。

## 预览

| 双配色正面 | 双配色背面 |
| :---: | :---: |
| ![BBK i518 front](validation/hero_dual_front.png) | ![BBK i518 back](validation/hero_dual_back.png) |

| 白色正面 | 黑色正面 |
| :---: | :---: |
| ![White BBK i518](validation/white_front.png) | ![Black BBK i518](validation/black_front.png) |

验证图片保存在 [`validation/`](validation/)。`compare_*.png` 文件将参考照片与渲染结果并排展示，用于检查比例、接口、按键和曲面外壳等细节。

## 快速开始

### 环境准备

- Blender `5.3` 或更高版本
- Python 依赖 `cairo` 和 `Pillow`，用于生成纹理和验证对比图
- 可用的 Cycles 渲染设备。验证脚本也可以使用 CPU 渲染

Blender 脚本需要在 Blender 自带的 Python 环境中运行。若 Blender 环境缺少 Python 模块，请在对应环境中安装 `pycairo` 和 `Pillow`。

### 生成纹理

```bash
blender --background --python scripts/generate_textures.py
```

脚本会把纹理写入 [`textures/`](textures/)，并使用仓库内 [`assets/fonts/`](assets/fonts/) 的字体，避免依赖宿主机字体配置。

### 构建 Blender 模型

```bash
blender --background --python scripts/build_i518.py
```

脚本会清理受管理的场景对象，重新生成白色和黑色模型、摄影棚灯光与相机，并覆盖保存 [`i518.blend`](i518.blend)。

### 生成验证渲染

```bash
blender --background i518.blend --python scripts/render_validation.py
```

脚本会生成单色正面、背面、侧面、底部和细节特写，并构建参考照片对比图。输出默认写入 [`validation/`](validation/)。

建议在修改建模参数后依次运行纹理生成、模型构建和验证渲染，确保 `.blend`、纹理和验证结果保持同步。

## 项目结构

```text
.
├── i518.blend                  # 当前可加载的 Blender 主文件
├── scripts/
│   ├── build_i518.py           # 参数化建模、材质、灯光和相机
│   ├── generate_textures.py    # Cairo 纹理生成
│   └── render_validation.py    # Cycles 渲染和参考图对比
├── textures/                   # 模型使用的 PNG 纹理
├── assets/
│   ├── references/             # 白色、黑色和细节参考照片
│   └── fonts/                  # 纹理与验证图使用的字体
├── validation/                 # 渲染结果与对比图
└── .blender_project/project.toml
```

## 建模约定

- `X` 轴表示手机左右方向，负值为手机左侧，正值为手机右侧。
- `Y` 轴表示前后方向，负值为正面，正值为背面。
- `Z` 轴表示手机高度，底部为 `0`，顶部约为 `113 mm`。
- 白色和黑色机型分别放在 `BBK_i518_White` 与 `BBK_i518_Black` 集合中。
- 纹理文件使用 `T_i518_` 前缀，脚本会在构建场景前清理并重新加载这些纹理。

## 与 bbk-cappuccino 系列的协作边界

模型资产是面向前端的稳定输入。前端可以直接加载 `i518.blend`，也可以按需使用 `textures/` 中的贴图和验证图。qemu 后端输出的屏幕帧、设备状态和用户输入由后端项目负责，前端负责把这些数据映射到三维手机模型和交互界面。

当模型结构、材质命名或纹理路径发生变化时，应同步检查未来前端的加载逻辑。后端固件、模拟器行为和通信协议的改动应在 qemu 项目中维护。

## 参考资料与版权

`assets/references/` 保存本项目建模和验证使用的参考照片。模型脚本与生成的项目资产属于本仓库内容，具体使用范围以仓库后续补充的许可证和第三方素材授权为准。提交新的参考照片或字体时，请同时记录来源和授权信息。

## 当前状态

模型、纹理和验证渲染已经纳入仓库。前端项目尚未加入，当前工作重点是保持资产命名、比例和脚本生成流程稳定，为后续前端集成提供一致的输入。
