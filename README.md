# 步步高（BBK）i518 音乐手机模型

[![Blender](https://img.shields.io/badge/Blender-5.3%2B-E87D0D?logo=blender&logoColor=white)](#快速开始)
[![Scale](https://img.shields.io/badge/Scale-1%3A1-6b7280)](#尺寸与坐标约定)
[![Render](https://img.shields.io/badge/Render-Cycles-2f6f9f)](#渲染与对照)
[![License: GPL-2.0-only](https://img.shields.io/badge/License-GPL--2.0--only-blue.svg)](#许可证)
[![English README](https://img.shields.io/badge/README-English-blue)](README_en.md)

简体中文 | [English](README_en.md)

本仓库提供 **bbk-cappuccino** 系列中 BBK i518 音乐手机的 Blender 模型、材质、程序化纹理与验证渲染，供系列前端加载与使用。

模型按实机尺寸制作，机身 `47 × 113 × 13.6 mm`，屏幕显示区 `38 × 50 mm`。机身、按键、底部接口与背面细节均依据实机照片测量；`scripts/` 中的脚本负责生成纹理、重建模型并输出渲染图。

> 本仓库仅维护手机外观资产，包括模型、材质、纹理与渲染图。固件、设备模拟与交互前端不在本仓库范围内，详见[与 bbk-cappuccino-emulator 的关系](#与-bbk-cappuccino-emulator-的关系)。

## 效果预览

| 白色与黑色机型（正面） | 白色与黑色机型（背面） | 白色机型正面 | 黑色机型正面 |
| :---: | :---: | :---: | :---: |
| <a href="validation/hero_dual_front.png"><img src="validation/hero_dual_front.png" width="240" alt="白色与黑色机型正面"></a> | <a href="validation/hero_dual_back.png"><img src="validation/hero_dual_back.png" width="240" alt="白色与黑色机型背面"></a> | <a href="validation/white_front.png"><img src="validation/white_front.png" width="240" alt="白色机型正面"></a> | <a href="validation/black_front.png"><img src="validation/black_front.png" width="240" alt="黑色机型正面"></a> |

| 白色键盘特写 | 黑色键盘特写 | 白色底部接口 | 底部接口面板 |
| :---: | :---: | :---: | :---: |
| <a href="validation/white_keypad_macro.png"><img src="validation/white_keypad_macro.png" width="240" alt="白色键盘特写"></a> | <a href="validation/black_keypad_macro.png"><img src="validation/black_keypad_macro.png" width="240" alt="黑色键盘特写"></a> | <a href="validation/white_bottom.png"><img src="validation/white_bottom.png" width="240" alt="白色底部接口"></a> | <a href="validation/dual_back_bottom_check.png"><img src="validation/dual_back_bottom_check.png" width="240" alt="底部接口面板"></a> |

以上图片均为 `render_validation.py` 输出的渲染图。白色机型为亮屏状态，黑色机型为熄屏状态。`compare_*.png` 将实机照片与渲染图并排排列，用于核对比例与细节。

## 概述

模型主要面向 bbk-cappuccino 系列前端，可直接加载 `i518.blend`，也可单独使用 `textures/` 中的纹理与 `validation/` 中的渲染图。白色与黑色机型共用同一套构建参数，换色或调整镜头无需重新建模。

模型同时用于 i518 的外观存档。该机型已停产，实体设备会持续老化；模型依据实机照片逐项测量，并通过渲染与照片的并排对照核对尺寸、按键与接口。

模型由脚本生成，`i518.blend` 为构建产物。尺寸、材质或键位的修改应落在 `scripts/` 中；直接修改 `.blend` 的内容会在下次构建时被覆盖。

## 建模流程

建模流程分为三步：以实机照片确定尺寸与配色，由脚本生成纹理并构建模型，最后将渲染结果放回照片旁进行核对。

```mermaid
flowchart LR
    A["实机照片"] --> B["generate_textures.py"]
    A --> C["build_i518.py"]
    B --> C
    C --> D["i518.blend"]
    D --> E["render_validation.py"]
    E --> F["渲染图"]
    F -. "对照" .-> A
```

### 背壳与底部接口

背壳为一整块连续曲面。构建时先生成完整的背壳基体，再由该曲面切出底部接口面板，使底板与背壳自然衔接，不产生台阶。底部仅在 `3.5 mm` 耳机孔处向下拱起，其余区域保持平齐。

背壳左、上、右三边保留 `0.09 mm` 的 U 形细缝，延伸至背面。中框底部设有两个缺口，分别让出 Micro-USB 与耳机孔，正面保留连续的铜色或橙色边。

键盘采用分层结构：数字键与软键均由底座和透明键帽组成，方向键由外环、底座、透明盖与 OK 键同轴叠合。字印由纹理提供，不通过几何雕刻实现。

### 非全贴合屏幕

屏幕未与盖板玻璃贴合。正面为一整块亚克力玻璃（折射率 `1.49`），覆盖整个前面板；屏幕相对前壳下沉 `0.30 mm`，计入玻璃厚度后，玻璃表面到液晶层约有 `0.76 mm` 的空气层。这一结构即当时常见的非全贴合屏幕，侧面观察可见分层。

玻璃在听筒、方向键、软键与键盘位置开孔，并对阴影射线透明，避免玻璃压暗按键与屏幕。听筒由环形护圈与冲孔网罩组成。白色机型的屏幕使用待机时钟纹理并启用自发光，黑色机型使用深色高光漆面。

机身内部设有深色遮光内衬，填充屏幕、按键与接口背后的腔体，避免渲染漏光。

### 纹理与字体

纹理由 `generate_textures.py` 使用 Cairo 程序化生成，共 13 张 PNG：正面 Logo、数字键盘、左右软键、OK 键与背图各两套配色，另有一张共用的待机时钟。

键帽纹理按 `60 px/mm` 绘制，数字键盘为 `2232 × 1314`；背图为 `2048 × 4096`，覆盖整个背面；待机时钟为 `480 × 640`，是 `240 × 320` 屏幕的两倍。数字、字母与中文笔画分别绘制，白色键盘使用铜色字印，黑色键盘使用浅色字印。

脚本将 `FONTCONFIG_FILE` 指向 `assets/fonts/fonts.conf`，字体查找仅限仓库目录，纹理生成结果不依赖宿主机的字体配置。

### 渲染与对照

`build_i518.py` 同时生成摄影棚场景：`1.2 m` 背景板、六盏矩形面积灯、AgX 色彩管理与 Medium High Contrast look。Cycles 的最大反弹次数为 `12`，透射与透明反弹同为 `12`，以避免透明键帽与前玻璃在低反弹预算下发黑。

渲染设备按 CUDA、OptiX、CPU 的顺序探测；存在非 CPU 设备时启用 GPU，否则使用 CPU。`render_validation.py` 以 `64` 采样与 OpenImageDenoise 渲染 17 张机位图，镜头焦距覆盖 `68–100 mm`，每个镜头仅显示所需配色。随后使用 Pillow 合成 5 张照片对照板与 1 张展示板。

对照板标签优先使用 Noto Sans CJK，缺失时回退 Liberation Sans；两种字体均随仓库提供。

## 模型组成

| 部分 | 内容 |
| --- | --- |
| 机身 | 白色与黑色两种配色，圆角直板造型 |
| 屏幕 | 显示区、非全贴合结构、听筒开孔与冲孔网罩 |
| 键盘 | 数字键、左右软键、方向键与 OK 键；双层透明键帽 |
| 底部 | Micro-USB、`3.5 mm` 耳机孔、麦克风、挂绳孔 |
| 背面 | 200 万像素摄像头、C 环、扬声器网罩、麦克风孔与品牌标识 |
| 材质 | 白色/黑色机身、铜色/橙色中框、亚克力玻璃、透明键帽 |
| 纹理 | 13 张 PNG，Cairo 程序化生成 |

## 目录结构

- `i518.blend`：Blender 场景，包含两种配色、灯光与相机；纹理已打包进文件。
- `scripts/build_i518.py`：生成模型、材质、灯光与相机。
- `scripts/generate_textures.py`：使用 Cairo 生成 13 张纹理。
- `scripts/render_validation.py`：渲染机位图并合成对照板。
- `textures/`：`T_i518_*.png` 纹理。
- `assets/references/`：43 张实机照片，分为白色、黑色与细节三组。
- `assets/fonts/`：7 个字体文件与 `fonts.conf`。
- `validation/`：23 张渲染图与对照板。
- `.blender_project/project.toml`：Blender 项目信息。
- `AGENTS.md`、`.agents/skills/`：协作规范与提交信息技能。
- `README.md`、`README_en.md`：中英文说明。
- `LICENSE`：GPL-2.0-only 许可证全文。

## 快速开始

### 环境要求

- Blender `5.3` 或更高版本。
- Blender 自带 Python 环境中的 `pycairo` 与 `Pillow`。
- 可用的 Cycles 渲染环境；无 GPU 时自动使用 CPU。
- 无需安装系统字体。

### 1. 生成纹理

```bash
blender --background --python scripts/generate_textures.py
```

输出至 `textures/`，并在终端打印各纹理尺寸。

### 2. 构建模型

```bash
blender --background --python scripts/build_i518.py
```

清理旧的 `BBK_i518_White`、`BBK_i518_Black` 与 `Studio_Lookdev` 集合，重建两种配色，并将纹理打包进 `i518.blend`。

### 3. 渲染验证

```bash
blender --background i518.blend --python scripts/render_validation.py
```

向 `validation/` 输出 17 张机位图与 6 张合成图。渲染结束后恢复场景的相机、分辨率与采样设置。

修改纹理后，应按 1 → 2 → 3 的顺序重新执行。仅替换 `textures/` 中的文件不会更新 `.blend` 内已打包的纹理；仅重建模型而不重新渲染，则无法发现视觉回归。

## 尺寸与坐标约定

| 项目 | 约定 |
| --- | --- |
| 机身 | `47 × 113 × 13.6 mm`，四角 `R3.40 mm` |
| 屏幕 | `38 × 50 mm` |
| X 轴 | 左右方向；负值为左侧，正值为右侧 |
| Y 轴 | 前后方向；负值为正面，正值为背面；键帽最高约 `-7.18 mm` |
| Z 轴 | 高度方向；底部为 `0`，顶部约 `113 mm` |
| 单位 | 1 Blender 单位 = 1 米；脚本中使用 `MM = 0.001` |
| 布局 | 白色机型位于 `X=0`，黑色机型位于 `X=+68 mm` |
| 命名 | 零件 `i518_<Variant>_*`，材质 `M_i518_<Variant>_*`，纹理 `T_i518_*` |
| 集合 | `BBK_i518_White`、`BBK_i518_Black`、`Studio_Lookdev` |

## 渲染输出

| 输出 | 内容 |
| --- | --- |
| 单色整机 | 白色与黑色各 4 张：正面、背面、右侧、底部 |
| 细节特写 | 两种配色的键盘微距、白色左侧面、屏幕斜视、底部 3/4、背面 3/4、双机底部检查 |
| 双机主视觉 | `hero_dual_front.png`、`hero_dual_back.png` |
| 照片对照 | 5 张，覆盖正面、背面、键盘、屏幕侧面与底部 |
| 展示板 | `hero_showcase.png` |

文件均位于 `validation/`，文件名前缀为 `white_`、`black_`、`compare_` 或 `hero_`。

## 与 bbk-cappuccino-emulator 的关系

- [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) 负责 i518B 的固件、设备与系统模拟，输出屏幕画面、设备状态与按键输入。
- 本仓库负责手机外观，包括模型、材质、纹理与渲染图。
- 前端将模拟器画面映射到模型的屏幕材质，可加载 `i518.blend`，或按需引用 `textures/`。

前端应将模型视为只读资源。零件、材质或纹理路径变更时，需同步调整前端的加载与映射逻辑；结构性修改应回到 `scripts/`，不应在前端或 `.blend` 中临时处理。

## 开发

修改脚本或模型前，请先阅读 `AGENTS.md`。Blender 脚本的改动需使用对应的后台脚本重新生成并检查；文档与 Skill 改动无需运行渲染流程。提交信息遵循 `.agents/skills/` 中的规范，`.claude/skills/` 为指向同一目录的软链接。

## 素材、字体与版权

`assets/references/` 中的照片仅用于尺寸测量、取色与渲染对照，版权归原拍摄者或权利人所有，不包含在本仓库的授权范围内。

`assets/fonts/` 中的字体分别遵循其上游许可证：Noto Sans CJK 与 Liberation 使用 SIL Open Font License，FreeSans 使用 GPL 加字体嵌入例外，DejaVu 使用 Bitstream Vera 系许可。`MicrosoftYaHei.ttc` 为微软随附字体，仓库内副本仅用于本地纹理生成；再分发或商用前，应替换为开源字体或取得相应授权。

文中提及的 BBK、SRS、WOW HD 等名称与标识归各自权利人所有。本项目为对已停产功能机外观的独立复原，与上述厂商不存在隶属、合作或授权关系。

仓库不包含原厂固件、系统镜像或商业素材，仅包含建模脚本、程序化纹理、渲染图与参考照片。

## 许可证

Copyright (C) 2026 IceTeacher。本仓库采用 GNU General Public License v2.0（GPL-2.0-only）发布，与 [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) 一致。使用者可修改与再分发，但衍生作品须继续以 GPL-2.0-only 公开源代码，并保留版权与许可声明。完整文本见 [LICENSE](LICENSE)。参考照片与字体不适用 GPL，仍受各自版权约束。
