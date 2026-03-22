# -*- mode: python ; coding: utf-8 -*-
# videoS 后端打包为 exe
# 构建: pyinstaller app.spec

import os
from PyInstaller.utils.hooks import collect_all

block_cipher = None

# 项目根目录（请在项目根目录执行 pyinstaller app.spec）
ROOT = os.getcwd()

# 前端构建产物（需先 npm run build）
frontend_dist = os.path.join(ROOT, 'frontend', 'dist')
datas = []
if os.path.exists(frontend_dist):
    datas.append((frontend_dist, 'frontend/dist'))

# imageio / imageio_ffmpeg 需完整收集（含 metadata，否则运行时 PackageNotFoundError）
binaries_extra = []
hiddenimports_extra = []
for pkg in ['imageio', 'imageio_ffmpeg']:
    tmp = collect_all(pkg)
    datas += tmp[0]
    binaries_extra += tmp[1]
    hiddenimports_extra += tmp[2]

a = Analysis(
    ['backend/main.py'],
    pathex=[ROOT],
    binaries=binaries_extra,
    datas=datas,
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'starlette',
        'jose',
        'bcrypt',
        'multipart',
        'cv2',
        'PIL',
        'PIL.Image',
        'numpy',
        'faiss',
        'dotenv',
    ] + hiddenimports_extra,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='videoS',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # 保留控制台显示日志
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
