#!/usr/bin/env python3
"""
videoS - App API 自动化测试（TestClient，无需启动服务）
运行: python scripts/test/test_app.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)

# 使用 TestClient 前需确保 app 可导入
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)
token = None


def test(name, ok, msg=""):
    status = "通过" if ok else "失败"
    print(f"  [{status}] {name}" + (f": {msg}" if msg else ""))


def main():
    global token
    print("=" * 50)
    print("videoS - App API 测试（TestClient）")
    print("=" * 50)

    # 1. 注册
    print("\n【1. 认证 - 注册】")
    r = client.post("/api/auth/register", json={"username": "apitest", "password": "test123456"})
    if r.status_code == 200:
        token = r.json().get("access_token")
        test("注册成功并获取 token", True)
    else:
        r2 = client.post("/api/auth/login", json={"username": "apitest", "password": "test123456"})
        if r2.status_code == 200:
            token = r2.json().get("access_token")
            test("使用已有用户登录", True)
        else:
            test("获取 token", False, r2.text)
    if not token:
        print("  无法获取 token，终止测试")
        return 1

    headers = {"Authorization": f"Bearer {token}"}

    # 2. 登录
    print("\n【2. 认证 - 登录】")
    r = client.post("/api/auth/login", json={"username": "apitest", "password": "test123456"})
    test("登录成功", r.status_code == 200)
    if r.status_code == 200:
        token = r.json()["access_token"]
        headers["Authorization"] = f"Bearer {token}"

    # 3. 获取当前用户
    print("\n【3. /api/auth/me】")
    r = client.get("/api/auth/me", headers=headers)
    test("获取当前用户", r.status_code == 200 and "username" in r.json())

    # 4. 无 Token
    print("\n【4. 鉴权 - 无 Token】")
    r = client.get("/api/stats")
    test("未登录返回 401", r.status_code == 401)

    # 5. 索引统计
    print("\n【5. /api/stats】")
    r = client.get("/api/stats", headers=headers)
    test("获取统计", r.status_code == 200 and "total_vectors" in r.json())

    # 6. 视频列表
    print("\n【6. /api/videos】")
    r = client.get("/api/videos", headers=headers)
    test("获取视频列表", r.status_code == 200 and isinstance(r.json(), list))

    # 7. 搜索（空索引）
    print("\n【7. /api/search（空索引）】")
    r = client.post("/api/search", headers=headers, json={"query": "测试", "top_k": 5})
    j = r.json()
    ok = r.status_code == 200 and (j.get("success") is False or "索引为空" in j.get("message", ""))
    test("空索引搜索", ok)

    # 8. 清空索引
    print("\n【8. DELETE /api/index】")
    r = client.delete("/api/index", headers=headers)
    test("清空索引", r.status_code == 200)

    # 9. 注册校验
    print("\n【9. 注册 - 参数校验】")
    r = client.post("/api/auth/register", json={"username": "a", "password": "123456"})
    test("用户名过短 400", r.status_code == 400)
    r = client.post("/api/auth/register", json={"username": "ab", "password": "123"})
    test("密码过短 400", r.status_code == 400)

    # 10. 错误密码
    print("\n【10. 登录 - 错误密码】")
    r = client.post("/api/auth/login", json={"username": "apitest", "password": "wrong"})
    test("错误密码 401", r.status_code == 401)

    # 11. /api/video/{name} 无视频
    print("\n【11. /api/video/{name} 404】")
    r = client.get("/api/video/nonexistent.mp4", headers=headers)
    test("不存在的视频 404", r.status_code == 404)

    # 12. /api/task/{id} 无任务
    print("\n【12. /api/task/{id} 404】")
    r = client.get("/api/task/00000000-0000-0000-0000-000000000000", headers=headers)
    test("不存在的任务 404", r.status_code == 404)

    print("\n" + "=" * 50)
    print("App API 测试完成")
    print("=" * 50)
    return 0


if __name__ == "__main__":
    sys.exit(main())
