# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 构建规格 —— 单文件可执行 asshcli（onefile）。

构建（在仓库根目录执行，三平台通用，无平台分支）:

    pyinstaller packaging/asshcli.spec --noconfirm --distpath dist --workpath build/pyi

产物: dist/asshcli(.exe)。发布时由 CI 重命名加平台后缀
（asshcli-<platform>-<arch>），见 .github/workflows/release.yml。

设计依据: docs/specs/2026-12-29-standalone-cli-packaging-design.md §6。
"""

import sys
from pathlib import Path

# spec 文件由 PyInstaller 执行，SPECPATH 是它注入的 globals（spec 所在目录）
ROOT = Path(SPECPATH).resolve().parent  # packaging/ 的上一级 = 仓库根
ENTRY = str(ROOT / "scripts" / "asshcli.py")

if not Path(ENTRY).exists():
    sys.exit(f"入口不存在：{ENTRY}")

a = Analysis(
    [ENTRY],
    pathex=[str(ROOT / "scripts")],
    binaries=[],
    datas=[],
    # console_setup 由 asshcli 在函数内 import，防分析漏采，显式声明
    hiddenimports=["console_setup"],
    # 纯控制台程序，tkinter 未用（配置向导是独立控制台进程，见 lib/console.py）
    excludes=["tkinter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

# 所有段（scripts/binaries/datas）收进单个 EXE = onefile。
# console=True 是硬要求：run 的 stdout/stderr 透传语义、状态码协议
# 都建立在它是控制台程序之上（不能改 windowed）。
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="asshcli",
    console=True,
    upx=False,  # cryptography DLL 与 UPX 有兼容前科，且杀软误报率更高
    disable_windowed_traceback=False,
)
