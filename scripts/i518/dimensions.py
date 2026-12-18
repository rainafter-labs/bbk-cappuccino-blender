# SPDX-FileCopyrightText: 2026 IceTeacher
# SPDX-License-Identifier: GPL-2.0-or-later
"""正面朝向 −Y，底端为 Z 原点。尺寸写作毫米，进入网格和导出锚点前统一换算为米。"""

import math

MM = 0.001

# 机身包围尺寸。装配原点在底部，X 轴沿机身宽度，Z 轴指向听筒。
W = 47.0 * MM
H = 113.0 * MM
T = 13.6 * MM
HALF_W = W * 0.5
HALF_T = T * 0.5
R_CORNER = 3.40 * MM

# 按正面到背面的顺序排列。相邻层保留接缝，避免共面闪烁。
Y_FRONT = -6.80 * MM
Y_GLASS_BACK = -6.38 * MM
Y_RIM_BACK = -6.36 * MM
Y_SHELL_FRONT = -6.34 * MM
Y_SHELL_BACK = -2.28 * MM
Y_MID_FRONT = -2.24 * MM
Y_MID_BACK = +0.26 * MM
Y_BACK_BASE = +0.30 * MM
Y_BACK_CREST = +6.80 * MM

# 正面以细节图 1 为基准，屏幕开窗比键盘略宽。
EAR_CX, EAR_CZ = 0.0 * MM, 107.80 * MM
EAR_W, EAR_H = 7.40 * MM, 1.05 * MM

SCR_CX, SCR_CZ = 0.0 * MM, 77.30 * MM
SCR_WIN_W, SCR_WIN_H = 38.00 * MM, 50.00 * MM
SCR_LCD_W, SCR_LCD_H = 36.90 * MM, 49.20 * MM  # Exact 3:4 QVGA active opening inside black inner bezel
Y_LCD_FRONT = -5.64 * MM  # 0.70 mm behind FrontShell (-6.34 mm), 1.16 mm beneath FrontGlass (-6.80 mm)

DPAD_CX, DPAD_CZ = 0.0 * MM, 36.95 * MM
DPAD_WELL_D_W = 16.06 * MM
DPAD_WELL_D_B = 16.90 * MM
DPAD_RING_OD = 15.76 * MM
DPAD_RING_ID = 7.86 * MM
DPAD_OK_D = 7.50 * MM

SOFT_X = 14.55 * MM
SOFT_CZ = 36.95 * MM
SOFT_WELL_W, SOFT_WELL_H = 6.74 * MM, 13.29 * MM
SOFT_KEY_W, SOFT_KEY_H = 6.50 * MM, 13.05 * MM

KP_CX, KP_CZ = 0.0 * MM, 15.65 * MM
KP_W, KP_H = 37.20 * MM, 21.90 * MM
KP_WELL_W, KP_WELL_H = 37.44 * MM, 22.14 * MM
KP_R = 2.05 * MM
KP_BAR_W = 25.20 * MM
KP_BAR_ZS = [21.13 * MM, 15.65 * MM, 10.15 * MM]
# 键帽之间的切缝占用实际宽度，贴图若按等分矩形定位会偏离外侧两列。
KEY_COLUMNS = ((-18.60 * MM, -6.27 * MM), (-6.13 * MM, 6.13 * MM), (6.27 * MM, 18.60 * MM))
KEY_ROWS = (
    (21.20 * MM, 26.60 * MM),
    (15.72 * MM, 21.06 * MM),
    (10.22 * MM, 15.58 * MM),
    (4.70 * MM, 10.08 * MM),
)

# 由细节图 2、3 的轮廓估算，独立于中框在正视图中的圆角半径。
SIDE_ROLL = 7.65 * MM
END_ROLL = 7.15 * MM
BACK_CROWN = 0.29 * MM

# 从背面观察时，照片右侧对应负 X，参见细节图 2、9。
CAM_CX, CAM_CZ = +1.25 * MM, 87.95 * MM
CAM_CRING_OD = 18.65 * MM
CAM_CRING_ID = 17.55 * MM
CAM_BEZEL_OD = 11.40 * MM
CAM_BEZEL_ID = 10.56 * MM
CAM_BEZEL_TOP_Y = 7.20 * MM  # 一体成型机身凸起顶峰（相对局部背盖曲面 ~6.70 mm 凸起约 0.50 mm）
CAM_COVER_GLASS_Y = 7.11 * MM  # 外层保护玻璃顶面（略低于一体凸起顶唇 0.09 mm 防刮保护）

PIN_CX, PIN_CZ = -7.50 * MM, 84.75 * MM
PIN_D = 2.45 * MM

SPK_CX, SPK_CZ = -13.40 * MM, 82.55 * MM
SPK_L, SPK_W = 7.90 * MM, 2.45 * MM
SPK_TILT_RAD = math.radians(+21.0)  # Downward-right slope in rear view collinear with pinhole & cam

GRIP_CX, GRIP_CZ = 0.0 * MM, 10.65 * MM
GRIP_W, GRIP_H = 10.20 * MM, 1.15 * MM

# 底部接口的位置以白色 8、黑色 6 为基准，开孔和导出锚点共用坐标。
Z_SHELL_BOT = 0.25 * MM  # Outer shell/midframe/plate floor flush at Z=0.25 mm; 3.5mm boss arches to Z=0.00
UBAY_HW_OUTER = 17.05 * MM
UBAY_Y_BACK_OUTER = 5.28 * MM
UBAY_R_OUTER = 1.85 * MM
UBAY_SEAM = 0.12 * MM
UBAY_HW_INNER = UBAY_HW_OUTER - UBAY_SEAM
UBAY_Y_BACK_INNER = UBAY_Y_BACK_OUTER - UBAY_SEAM
UBAY_R_INNER = UBAY_R_OUTER - UBAY_SEAM

MIC_X, MIC_Y, MIC_D = -13.12 * MM, 2.87 * MM, 1.45 * MM
USB_X, USB_Y, USB_W, USB_H = -5.10 * MM, 0.60 * MM, 8.12 * MM, 3.12 * MM
JACK_X, JACK_Y, JACK_OD, JACK_ID = 6.92 * MM, 1.29 * MM, 5.04 * MM, 3.55 * MM
LAN_X, LAN_Y, LAN_W, LAN_H = 13.10 * MM, 2.66 * MM, 2.78 * MM, 1.47 * MM
