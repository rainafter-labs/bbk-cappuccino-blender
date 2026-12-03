# BBK i518 Model Assets

[![Blender](https://img.shields.io/badge/Blender-5.3%2B-E87D0D?logo=blender&logoColor=white)](#quick-start)
[![Asset](https://img.shields.io/badge/Asset-BBK%20i518-2f6f9f)](#scope)
[![中文 README](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87-blue)](README.md)

[中文](README.md) | English

This repository is part of the **bbk-cappuccino** series. It provides reusable Blender models, material textures, and validation renders for the BBK i518 music phone.

The series is split into cooperating projects:

- [`qemu`](../../qemu/README.md) simulates the i518B firmware, devices, and system behavior. It serves as the series backend.
- This repository owns the phone's visual and presentation assets for a future frontend to load, render, and interact with.
- The future frontend will combine emulator output with these assets to create an interactive desktop experience.

This repository focuses on asset production and validation. It does not contain the emulator runtime or the frontend application.

## Scope

The current deliverables include:

- `i518.blend`, a complete phone model in white and black colorways.
- Detailed geometry for the front glass, display, earpiece, keypad, navigation pad, soft keys, and rear camera.
- Bottom details including the Micro-USB port, 3.5 mm headphone jack, microphone, and lanyard opening.
- Cairo-generated textures for the branding, keypad, navigation controls, rear markings, and screen.
- Real-device reference photos, multi-angle Cycles renders, and comparison boards.

The model uses real-world dimensions. The body is approximately `47 × 113 × 13.6 mm`, and the active display area is approximately `38 × 50 mm`. One Blender unit represents one meter, with script constants expressed through meter and millimeter conversions.

## Preview

| Dual-color front | Dual-color back |
| :---: | :---: |
| ![BBK i518 front](validation/hero_dual_front.png) | ![BBK i518 back](validation/hero_dual_back.png) |

| White front | Black front |
| :---: | :---: |
| ![White BBK i518](validation/white_front.png) | ![Black BBK i518](validation/black_front.png) |

Validation images are stored in [`validation/`](validation/). The `compare_*.png` files place reference photos beside renders to check proportions, ports, keypad details, and the curved shell.

## Quick start

### Requirements

- Blender `5.3` or newer
- Python packages `cairo` and `Pillow` for texture generation and comparison boards
- A Cycles render device. The validation script can also render on the CPU

Run the Blender scripts with Blender's bundled Python environment. If modules are missing, install `pycairo` and `Pillow` in the environment used by Blender.

### Generate textures

```bash
blender --background --python scripts/generate_textures.py
```

The script writes textures to [`textures/`](textures/) and uses the bundled fonts in [`assets/fonts/`](assets/fonts/) so generation does not depend on the host font configuration.

### Build the Blender model

```bash
blender --background --python scripts/build_i518.py
```

The script clears managed scene objects, rebuilds both colorways with studio lighting and cameras, and overwrites [`i518.blend`](i518.blend).

### Render validation views

```bash
blender --background i518.blend --python scripts/render_validation.py
```

The script renders front, back, side, bottom, and detail views for each colorway, then builds comparison boards against the reference photos. Outputs go to [`validation/`](validation/).

After changing modeling parameters, run texture generation, model building, and validation rendering in that order so the `.blend` file, textures, and validation outputs stay aligned.

## Repository layout

```text
.
├── i518.blend                  # Current Blender scene
├── scripts/
│   ├── build_i518.py           # Parametric model, materials, lights, and cameras
│   ├── generate_textures.py    # Cairo texture generation
│   └── render_validation.py    # Cycles renders and reference comparisons
├── textures/                   # PNG textures used by the model
├── assets/
│   ├── references/             # White, black, and detail reference photos
│   └── fonts/                  # Fonts used for textures and validation boards
├── validation/                 # Renders and comparison boards
└── .blender_project/project.toml
```

## Modeling conventions

- The `X` axis runs left to right. Negative values are the phone's left side and positive values are its right side.
- The `Y` axis runs front to back. Negative values face the front and positive values face the rear.
- The `Z` axis is the phone height. The bottom is `0` and the top is approximately `113 mm`.
- The white and black variants live in `BBK_i518_White` and `BBK_i518_Black` collections.
- Texture files use the `T_i518_` prefix. The build script clears and reloads these textures before rebuilding the scene.

## Boundary with the bbk-cappuccino series

The model assets are stable inputs for the frontend. A frontend can load `i518.blend` directly or use selected textures and validation images from `textures/`. The qemu backend owns display frames, device state, and user input. The frontend maps those outputs onto the three-dimensional phone model and its interaction layer.

When model structure, material names, or texture paths change, check the future frontend's asset loading code at the same time. Firmware, emulator behavior, and transport protocols belong in the qemu project.

## References and licensing

`assets/references/` contains the reference photos used for modeling and validation. The modeling scripts and generated project assets are part of this repository. Their exact use is governed by the license added to the repository and by the licenses of third-party materials. Record the source and permission when adding new reference photos or fonts.

## Current status

The model, textures, and validation renders are checked into the repository. The frontend project has not been added yet. The current focus is keeping asset names, proportions, and the scripted build process stable for frontend integration.
