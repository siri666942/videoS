#!/usr/bin/env python3
"""
videoS - Live 服务测试（启动服务器 + HTTP 测试）
运行: python scripts/test/test_live_server.py
"""
import os
import sys
import subprocess
import time
import urllib.request
import urllib.error
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ROOT)
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, SCRIPTS)

BASE = "http://127.0.0.1:8000"
proc = None


def request(method, path, data=None, use_token=False, token=None):
    url = f"{BASE}{path}"
    headers = {"Content-Type": "application/json"}
    if use_token and token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, method=method, headers=headers)
    if data is not None:
        req.data = json.dumps(data).encode("utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode()), r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return json.loads(body), e.code
        except json.JSONDecodeError:
            return {"detail": body}, e.code


def wait_ready(max_wait=60):
    for i in range(max_wait):
        try:
            r, code = request("POST", "/api/auth/login", {"username": "x", "password": "x"}, use_token=False)
            return True
        except Exception:
            time.sleep(1)
    return False


def main():
    global proc
    print("=" * 50)
    print("videoS - Live 服务测试")
    print("=" * 50)

    if sys.platform == "win32":
        py = os.path.join(ROOT, "venv", "Scripts", "python.exe")
    else:
        py = os.path.join(ROOT, "venv", "bin", "python")
    if not os.path.exists(py):
        py = "python3" if sys.platform != "win32" else "python"
    print("\n[1/3] 启动服务...")
    proc = subprocess.Popen(
        [py, "-m", "backend.main"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not wait_ready():
        print("  服务未就绪")
        return 1
    print("  服务已启动")

    print("\n[2/3] test_all.py 完整用例...")
    # 导入并运行 test_all.main()，其会请求当前 BASE
    import test_all
    orig = getattr(test_all, "BASE", None)
    test_all.BASE = BASE
    try:
        rc = test_all.main()
        if rc != 0:
            print("  test_all 返回失败")
            return 1
    finally:
        if orig is not None:
            test_all.BASE = orig

    print("\n[3/3] 停止服务...")
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    print("  服务已停止")

    print("\n" + "=" * 50)
    print("Live 测试完成")
    print("=" * 50)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    finally:
        if proc and proc.poll() is None:
            proc.kill()
