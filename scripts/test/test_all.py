#!/usr/bin/env python3
"""
videoS - 全功能 API 自动化测试
运行: python scripts/test/test_all.py
"""
import os
import sys
import json
import urllib.request
import urllib.error

BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")
token = None


def request(method, path, data=None, use_token=True):
    url = f"{BASE}{path}"
    headers = {"Content-Type": "application/json"}
    if use_token and token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, method=method, headers=headers)
    if data is not None:
        req.data = json.dumps(data).encode("utf-8")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode()), r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return json.loads(body), e.code
        except json.JSONDecodeError:
            return {"detail": body}, e.code


def test(name, ok, msg=""):
    status = "✅" if ok else "❌"
    print(f"  {status} {name}" + (f": {msg}" if msg else ""))


def main():
    global token
    print("=" * 50)
    print("videoS - 功能测试")
    print("=" * 50)

    # 1. 注册
    print("\n【1. 认证 - 注册】")
    r, code = request("POST", "/api/auth/register", {"username": "apitest", "password": "test123456"})
    ok = code in (200, 400)  # 400 = 用户名已存在
    if code == 200:
        token = r.get("access_token")
        test("注册成功并获取 token", True)
    else:
        # 尝试登录获取 token
        r, code = request("POST", "/api/auth/login", {"username": "apitest", "password": "test123456"})
        ok = code == 200
        token = r.get("access_token") if ok else None
        test("使用已有用户登录", ok)
    if not token:
        print("  ❌ 无法获取 token，终止测试")
        return 1

    # 2. 登录
    print("\n【2. 认证 - 登录】")
    r, code = request("POST", "/api/auth/login", {"username": "apitest", "password": "test123456"})
    test("登录成功", code == 200)
    if code == 200:
        token = r["access_token"]

    # 3. 获取当前用户
    print("\n【3. 认证 - /api/auth/me】")
    r, code = request("GET", "/api/auth/me")
    test("获取当前用户信息", code == 200 and "username" in r)

    # 4. 无 Token 访问
    print("\n【4. 鉴权 - 无 Token 访问受保护接口】")
    r, code = request("GET", "/api/stats", use_token=False)
    test("未登录返回 401", code == 401)

    # 5. 索引统计
    print("\n【5. 索引统计 - /api/stats】")
    r, code = request("GET", "/api/stats")
    test("获取统计信息", code == 200 and "total_vectors" in r)

    # 6. 视频列表
    print("\n【6. 视频列表 - /api/videos】")
    r, code = request("GET", "/api/videos")
    test("获取视频列表", code == 200 and isinstance(r, list))

    # 7. 搜索（无索引时）
    print("\n【7. 搜索 - /api/search（无索引）】")
    r, code = request("POST", "/api/search", {"query": "测试关键词", "top_k": 5})
    test("空索引时返回提示", code == 200 and r.get("success") == False and "索引为空" in r.get("message", ""))

    # 8. 清空索引
    print("\n【8. 清空索引 - DELETE /api/index】")
    r, code = request("DELETE", "/api/index")
    test("清空索引", code == 200)

    # 9. 注册校验
    print("\n【9. 注册 - 参数校验】")
    r, code = request("POST", "/api/auth/register", {"username": "a", "password": "123456"})
    test("用户名过短返回 400", code == 400)
    r, code = request("POST", "/api/auth/register", {"username": "ab", "password": "123"})
    test("密码过短返回 400", code == 400)

    # 10. 登录错误
    print("\n【10. 登录 - 错误密码】")
    r, code = request("POST", "/api/auth/login", {"username": "apitest", "password": "wrong"})
    test("错误密码返回 401", code == 401)

    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)
    return 0


if __name__ == "__main__":
    sys.exit(main())
