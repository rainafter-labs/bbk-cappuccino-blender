# 步步高（BBK）i518 音乐手机模型

[![Blender](https://img.shields.io/badge/Blender-5.3%2B-E87D0D?logo=blender&logoColor=white)](#快速开始)
[![Scale](https://img.shields.io/badge/Scale-1%3A1-6b7280)](#尺寸与坐标约定)
[![Render](https://img.shields.io/badge/Render-Cycles-2f6f9f)](#渲染与对照)
[![Scripts: GPL-2.0-or-later](https://img.shields.io/badge/Scripts-GPL--2.0--or--later-blue.svg)](#许可证)
[![Assets: CC-BY-SA-4.0 / GPL-2.0-or-later](https://img.shields.io/badge/Assets-CC--BY--SA--4.0%20%2F%20GPL--2.0--or--later-green.svg)](#许可证)
[![English README](https://img.shields.io/badge/README-English-blue)](README_en.md)

简体中文 | [English](README_en.md)

本仓库提供 **bbk-cappuccino** 系列中 BBK i518 音乐手机的 Blender 模型、材质、程序化纹理与预览渲染图，供系列前端加载与使用。

模型按实机尺寸制作，机身 `47 × 113 × 13.6 mm`，屏幕显示区 `38 × 50 mm`。机身、按键、底部接口与背面细节均依据实机照片测量；`scripts/` 中的脚本负责生成纹理、重建模型并输出渲染图。

> 本仓库仅维护手机外观资产，包括模型、材质、纹理与预览渲染图。固件、设备模拟、桌面渲染壳与多仓库发版编排不在本仓库范围内，详见[在 bbk-cappuccino 系列中的定位与四仓库协作](#在-bbk-cappuccino-系列中的定位与四仓库协作)。

## 效果预览

| 白色与黑色机型（正面） | 白色与黑色机型（背面） | 白色机型正面 | 黑色机型正面 |
| :---: | :---: | :---: | :---: |
| <a href="docs/assets/hero_dual_front.png"><img src="docs/assets/hero_dual_front.png" width="240" alt="白色与黑色机型正面"></a> | <a href="docs/assets/hero_dual_back.png"><img src="docs/assets/hero_dual_back.png" width="240" alt="白色与黑色机型背面"></a> | <a href="docs/assets/white_front.png"><img src="docs/assets/white_front.png" width="240" alt="白色机型正面"></a> | <a href="docs/assets/black_front.png"><img src="docs/assets/black_front.png" width="240" alt="黑色机型正面"></a> |

| 白色键盘特写 | 黑色键盘特写 | 白色底部接口 | 底部接口面板 |
| :---: | :---: | :---: | :---: |
| <a href="docs/assets/white_keypad_macro.png"><img src="docs/assets/white_keypad_macro.png" width="240" alt="白色键盘特写"></a> | <a href="docs/assets/black_keypad_macro.png"><img src="docs/assets/black_keypad_macro.png" width="240" alt="黑色键盘特写"></a> | <a href="docs/assets/white_bottom.png"><img src="docs/assets/white_bottom.png" width="240" alt="白色底部接口"></a> | <a href="docs/assets/dual_back_bottom_check.png"><img src="docs/assets/dual_back_bottom_check.png" width="240" alt="底部接口面板"></a> |

以上图片均为 `render_validation.py` 输出并同步至 `docs/assets/` 的预览渲染图。白色机型为亮屏状态，黑色机型为熄屏状态。若本地存在 `assets/references/` 参考照片，脚本还会在仅本地保留的 `validation/` 目录额外合成 `compare_*.png` 实机对照板。

## 概述

模型主要面向 bbk-cappuccino 系列前端，可直接加载 `i518.blend`，也可单独使用 `textures/` 中的纹理与 `docs/assets/` 中的预览渲染图。白色与黑色机型共用同一套构建参数，换色或调整镜头无需重新建模。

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

底部接口面板从完整背壳切出。`3.5 mm` 耳机孔周围保留一圈与中框底边齐平的窄平面，以圆角过渡到背壳。Micro-USB 孔口沿背壳收弧。两处开孔的内缘均与机身同色，深色插座略向内收。

背壳左、上、右三边保留 `0.12 mm` 的 U 形细缝，延伸至背面。中框底部设有两个缺口，分别让出 Micro-USB 与耳机孔，正面保留连续的铜色或橙色边。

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

渲染脚本依次探测 OptiX 和 CUDA，找不到兼容的 GPU 或设置了 `CUDA_VISIBLE_DEVICES=""` 时使用 CPU。

`render_validation.py` 默认使用 64 次采样与 OpenImageDenoise，在 `validation/` 目录渲染 25 张机位图，焦距覆盖 `68–100 mm`。两种配色均包含摄像头正视、斜视和侧视微距，便于检查金属内环宽度、镜片反光与遮挡。脚本会将 8 张预览图同步至 `docs/assets/`。本地 `assets/references/` 中的参考照片齐全时，Pillow 还会合成 6 张照片对照板与 1 张展示板。

对照板标签优先使用 Noto Sans SC Bold，缺失时回退 Liberation Sans Bold；两种字体均随仓库提供。

## 模型组成

| 部分 | 内容 |
| --- | --- |
| 机身 | 白色与黑色两种配色，圆角直板造型 |
| 屏幕 | 显示区、非全贴合结构、听筒开孔与冲孔网罩 |
| 键盘 | 数字键、左右软键、方向键与 OK 键；双层透明键帽 |
| 底部 | Micro-USB、`3.5 mm` 耳机孔、麦克风、挂绳孔 |
| 背面 | 200 万像素摄像头（保护玻璃、三片式镜组、光阑与滤光片）、C 环、扬声器网罩、麦克风孔与品牌标识 |
| 材质 | 白色/黑色机身、铜色/橙色中框、亚克力玻璃、透明键帽 |
| 纹理 | 13 张 PNG，Cairo 程序化生成 |

## 目录结构

[模型维护指南](docs/modeling.md) 说明模块职责、实机照片与参数的对应关系，以及贴图、场景和导出的验证步骤。

- `i518.blend`：Blender 场景，包含两种配色、灯光与相机；纹理已打包进文件。
- `scripts/build_i518.py`：生成模型、材质、灯光与相机。
- `scripts/generate_textures.py`：使用 Cairo 生成 13 张纹理。
- `scripts/render_validation.py`：输出本地验证渲染、按需合成对照板，并同步 8 张预览图至 `docs/assets/`。
- `scripts/export_web.py`：只读 `i518.blend`，在内存中拆分数字键、置中按键枢轴、烘焙缝隙 AO / 粗糙度 / 声学网贴图并生成锚点，导出未压缩原始 Web 资产包（`dist/web/`、`bbk-i518-web-<ver>.zip` 与 `SHA256SUMS`）。
- `scripts/verify_web_export.py`：不依赖 Blender 的纯 Python 校验脚本，核对 GLB 节点、`manifest.json`、三角面数、屏幕 UV、锚点朝向、KHR 扩展、UV2 AO 与打包哈希。
- `textures/`：`T_i518_*.png` 纹理。
- `docs/assets/`：README 中展示的 8 张预览渲染图（由 `render_validation.py` 自动同步）。
- `assets/fonts/`：3 个 SIL Open Font License 1.1 开源字体（`LiberationSans-Regular.ttf`、`LiberationSans-Bold.ttf`、`NotoSansSC-Bold.otf`）、`fonts.conf`、`OFL.txt` 与 `NOTICE.txt`。
- `assets/references/`（仅本地，已忽略）保存实机参考照片，目录为 `white/`、`black/` 和 `details/`。
- `validation/`（仅本地，已 `.gitignore`）保存 25 张机位图、展示板与对照板，不随仓库分发。
- `dist/`（仅本地，已 `.gitignore`）：Web 资产包导出产物目录，不随仓库提交，以 GitHub Release 附件形式发布。
- `.blender_project/project.toml`：Blender 项目信息。
- `AGENTS.md`、`.agents/skills/`：协作规范与提交信息技能。
- `README.md`、`README_en.md`：中英文说明。
- `LICENSE`、`LICENSES/`：项目根目录 GPLv2 许可证，以及 `GPL-2.0-or-later`、`CC-BY-SA-4.0` 与 `OFL-1.1` 完整文本。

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

默认渲染全部 25 个机位，再恢复场景相机、分辨率与采样设置。镜组的片数与内部尺寸按真机外观建模，供渲染使用。

修改纹理后，应按 1 → 2 → 3 的顺序重新执行。仅替换 `textures/` 中的文件不会更新 `.blend` 内已打包的纹理；仅重建模型而不重新渲染，则无法发现视觉回归。

### 4. 导出 Web 资产包

```bash
blender --background i518.blend --python-exit-code 1 --python scripts/export_web.py -- --out dist/web --version 1.0.0
python3 scripts/verify_web_export.py --dir dist/web --zip dist/bbk-i518-web-1.0.0.zip --sums dist/SHA256SUMS --blend i518.blend
```

`export_web.py` 只读取 `i518.blend`，在内存中执行按键拆分与材质烘焙后输出至 `dist/web/` 并打包 `dist/bbk-i518-web-1.0.0.zip` 与 `dist/SHA256SUMS`，**不会回写 `i518.blend`**，也不影响 Cycles 验证渲染路径。

## Web 资产包契约与公开节点 API

导出的资产包面向 `bbk-cappuccino` 桌面壳等实时 3D 前端消费，保持原始未压缩 GLB 与 PNG 贴图（meshopt / Draco / KTX2 压缩由下游桌面壳工具链完成）：

- **包内文件**：`i518.glb`、`manifest.json`、`LICENSE`、`LICENSES/*.txt`、`ATTRIBUTION.md`、`previews/*.png`。
- **版本与兼容约定**：`manifestVersion: 1`；下列节点命名规则与语义映射视为公开 API，重命名或破坏性结构调整必须升级 `manifestVersion` 并在发布说明中给出迁移表。
- **坐标系与根节点**：导出 glTF 为 Y-up（`+Y` 向上、`+Z` 为屏幕正面，米制 1:1）。`Root_BBK_i518_White` 与 `Root_BBK_i518_Black` 两个变体根节点位置均已归零 `(0, 0, 0)`。
- **按键节点与枢轴**：
  - 数字键按连通岛拆分为 12 个独立节点 `i518_{V}_Key_<id>_{Base,CrystalCap}`（`<id>` 为 `0`–`9`、`STAR`、`HASH`），每个键的 `Base` 与 `CrystalCap` 共用同一键中心枢轴。
  - 方向环与 OK 键为 `i518_{V}_DpadRing_{Base,CrystalCap}`（`mode: "angular"`）与 `i518_{V}_DpadOK_{Base,CrystalCap}`；左右一体双键软键保持胶囊整体网格并用垂直翘板模式映射：`i518_{V}_SoftkeyL_{Base,CrystalCap}`（`mode: "rocker_v"` → `["LSK", "SEND"]`）与 `i518_{V}_SoftkeyR_{Base,CrystalCap}`（`mode: "rocker_v"` → `["RSK", "POWER"]`）。所有按键枢轴均已置中，且 `manifest.json` 同时记录 `node`（透明键帽）与 `baseNode`（底印底座）。
- **屏幕占位**：`i518_{V}_ScreenLCD` 使用占位材质 `M_i518_{V}_Screen`（`240 × 320` 比例，glTF 实测 `uvFlipY: false`），前端运行时可直接替换屏幕纹理/着色器。
- **锚点规范**：每个变体根下提供 5 个空物体 `i518_{V}_Anchor_{USB,Jack,Speaker,Earpiece,Camera}`，统一约定其**局部 `+Z` 轴指向端口、声学孔或镜头的外法线方向**（供音频空间化遮挡与外设插拔使用）。实机 TF / MicroSD 卡槽位于后盖内电池仓右下方，`v1` 暂不导出 `sd` 锚点，将在后续补齐可拆卸后盖与电池仓结构时一并纳入。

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
| 细节特写 | 两款机型的键盘、背面字带和三组镜头微距，另含白色机型侧面、屏幕斜视、底部前后斜视和双机底部检查 |
| 双机主视觉 | `hero_dual_front.png`、`hero_dual_back.png` |
| 照片对照 | 本地参考照片齐全时生成 6 张，覆盖正面、背面、键盘、屏幕侧面、底部和摄像头 |
| 展示板 | `hero_showcase.png` |

完整验证图位于本地 `validation/`（已忽略，不随仓库提交），文件名前缀为 `white_`、`black_`、`compare_` 或 `hero_`；仓库仅在 `docs/assets/` 保留 README 展示所需的 8 张预览渲染图。

## 在 bbk-cappuccino 系列中的定位与四仓库协作

本仓库负责 **bbk-cappuccino** 四仓库体系中的**手机外观资产与 Web 资产包导出管线**，各仓库物理与许可证解耦，通过版本化制品和公开节点契约协同：

| 仓库 | 角色 | 与本仓库的协作方式 | 许可证 |
| --- | --- | --- | --- |
| **bbk-cappuccino-blender**（本仓库） | 1:1 实测外观资产与导出管线 | 生成 `i518.blend` 与 13 张纹理，并通过 `export_web.py` / `verify_web_export.py` 导出未压缩 `bbk-i518-web-<ver>.zip`（含 `i518.glb`、`manifestVersion: 1`、16 组按键、屏幕占位与 5 个锚点） | 脚本 `GPL-2.0-or-later`；模型纹理 `CC-BY-SA-4.0 OR GPL-2.0-or-later`；字体 `OFL-1.1` |
| [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) | 3D 桌面壳与资产消费端 | 在 `upstreams.toml` 声明兼容范围，拉取（或通过 `upstreams.local.toml` 读取）本仓库 Web 资产包，执行 `gltf-transform`（meshopt）优化、校验关键节点留存，并在运行时替换屏幕材质与驱动按键/锚点 | `GPL-3.0-or-later` |
| [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) | MT6235B 硬件与固件模拟引擎 | 通过 `mtk6235-sidecar` 输出 `240×320` 帧缓冲、背光/按键灯与音频指令，经由桌面端映射到本仓库导出的屏幕、水晶键帽与锚点 | `GPL-2.0-only` |
| [bbk-cappuccino](https://github.com/rainafter-labs/bbk-cappuccino) | 多仓库工作区与产品发布中心 | 通过 `just bootstrap` / `just assets` 自动调用本仓库导出与校验脚本完成本地联调；本仓库发布带 `v*` 标签的 GitHub Release 后，通过 `upstream-release` dispatch 通知根仓库触发联合验证并锁定进 `release.lock.json` | `GPL-3.0-or-later` |

下游消费端应将模型与 `manifest.json` 视为只读契约。零件、材质或公开节点调整应在 `scripts/` 中修改并保持 `manifestVersion` 语义兼容，不应在前端或直接手工修改 `.blend` 中临时打补丁。

## 开发

修改脚本或模型前，请先阅读 `AGENTS.md`。Blender 脚本的改动需使用对应的后台脚本重新生成并检查；文档与 Skill 改动无需运行渲染流程。提交信息遵循 `.agents/skills/` 中的规范，`.claude/skills/` 为指向同一目录的软链接。

## 素材、字体与版权

- **参考照片**：第三方实机参考照片仅在本地用于尺寸测量、取色与对照，**不随本仓库分发**（`assets/references/` 与 `validation/` 均已加入 `.gitignore`）。
- **字体**：`assets/fonts/` 仅随仓库打包 3 个遵循 **SIL Open Font License 1.1（OFL-1.1）** 的开源字体（`LiberationSans-Regular.ttf`、`LiberationSans-Bold.ttf` 与 `NotoSansSC-Bold.otf`），完整许可与上游版权声明见 [assets/fonts/OFL.txt](assets/fonts/OFL.txt) 与 [assets/fonts/NOTICE.txt](assets/fonts/NOTICE.txt)。
- **商标声明**：文中及模型表面提及的 BBK、SRS、WOW HD 等名称与标识归各自权利人所有。本仓库开源许可仅涵盖作者原创代码与三维/纹理作品的著作权，不授予上述第三方商标的任何许可；本项目为对已停产功能机外观的独立复原，与上述厂商不存在隶属、合作或授权关系。
- **纯净内容**：仓库不包含原厂固件、系统镜像、商业字体或第三方版权照片。

## 许可证

模型双重许可仅覆盖作者有权授权的原创部分。复刻的第三方图形标识及商标由各自权利人保留权利。字体文件适用 OFL，使用字体生成的按键和屏幕纹理按下表中的资产许可分发。

Copyright (C) 2026 IceTeacher。本仓库按资产类型采用分层开源许可（完整文本见 [LICENSE](LICENSE) 与 `LICENSES/` 目录）：

| 范围 | 许可证（SPDX） | 说明 |
| --- | --- | --- |
| `scripts/`（建模、纹理与渲染脚本） | `GPL-2.0-or-later` | 兼顾与 Blender 5.3（`GPL-3.0-or-later`）及 [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator)（`GPL-2.0-only`）的双向兼容性，全文见 [LICENSES/GPL-2.0-or-later.txt](LICENSES/GPL-2.0-or-later.txt) |
| `i518.blend`、`textures/`、`docs/assets/`（原创模型、纹理与渲染图） | `CC-BY-SA-4.0 OR GPL-2.0-or-later` | 双重许可：可按知识共享署名-相同方式共享 4.0 协议（[LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt)）用于三维/设计复用，或按 `GPL-2.0-or-later` 与模拟器/代码仓库集成 |
| `assets/fonts/`（随仓库打包的第三方字体） | `OFL-1.1` | 独立第三方聚合组件，仍受上游 SIL Open Font License 1.1 约束，不可并入 GPL 重新授权，详见 [LICENSES/OFL-1.1.txt](LICENSES/OFL-1.1.txt) 与 [assets/fonts/NOTICE.txt](assets/fonts/NOTICE.txt) |
