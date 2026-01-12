#!/usr/bin/env python
"""测试 .env 文件加载"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 测试路径计算
file_path = Path(__file__)
print(f"test_env.py location: {file_path.absolute()}")

# 计算 .env 路径（和 client.py 中一样）
env_path = file_path.parent / ".env"
print(f"Calculated .env path: {env_path.absolute()}")
print(f".env exists: {env_path.exists()}")

if env_path.exists():
    print(f"\n.env file exists, testing load...")
    
    # 测试加载
    load_dotenv(dotenv_path=env_path)
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if api_key:
        print(f"\n✓ SUCCESS: DEEPSEEK_API_KEY loaded: {api_key[:20]}...")
        print(f"   Full key length: {len(api_key)}")
    else:
        print(f"\n✗ FAILED: DEEPSEEK_API_KEY not found after load_dotenv")
        print(f"   All env vars: {list(os.environ.keys())}")
else:
    print(f"\n✗ ERROR: .env file does not exist at {env_path.absolute()}")
