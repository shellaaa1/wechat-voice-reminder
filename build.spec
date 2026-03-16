# -*- coding: utf-8 -*-
"""
PyInstaller打包配置
使用方法: pyinstaller build.spec
"""

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# 项目根目录
project_root = os.path.dirname(os.path.abspath(SPEC))

# 分析配置
a = Analysis(
    ['main.py'],
    pathex=[project_root],
    binaries=[],
    datas=[
        # 包含资源文件
        ('assets', 'assets'),
    ],
    hiddenimports=[
        # 显式包含的隐藏导入
        'pyttsx3',
        'pyttsx3.drivers',
        'pyttsx3.drivers.sapi5',
        'pywinauto',
        'pywinauto.controls',
        'pywinauto.backend',
        'pywinauto.backend.uia_element',
        'pywinauto.backend.win32_element',
        'pystray',
        'pystray._win32',
        'PIL',
        'PIL.Image',
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtWidgets',
        'PyQt5.QtGui',
        'sqlite3',
        'json',
        'threading',
        'queue',
        'urllib.request',
        'urllib.parse',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 排除不需要的模块
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'IPython',
        'jupyter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# PYZ压缩包
pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# EXE配置
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='WeChatVoiceReminder',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加图标: icon='assets/icon.ico'
    version='version_info.txt',  # 版本信息
    uac_admin=False,  # 不需要管理员权限
    onefile=True,  # 打包成单个exe
)

# 如果需要打包成目录而非单文件，使用以下配置:
# exe = EXE(
#     pyz,
#     a.scripts,
#     [],  # 清空binaries等
#     exclude_binaries=True,  # 排除二进制
#     name='WeChatVoiceReminder',
#     debug=False,
#     bootloader_ignore_signals=False,
#     strip=False,
#     upx=True,
#     console=False,
#     icon=None,
# )
#
# coll = COLLECT(
#     exe,
#     a.binaries,
#     a.zipfiles,
#     a.datas,
#     strip=False,
#     upx=True,
#     upx_exclude=[],
#     name='WeChatVoiceReminder',
# )
