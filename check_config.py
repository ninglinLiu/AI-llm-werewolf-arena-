#!/usr/bin/env python
"""检查 DeepSeek API Key 配置"""
import os
from pathlib import Path
from dotenv import load_dotenv

print("=" * 50)
print("DeepSeek API Key 配置检查")
print("=" * 50)

# 检查 .env 文件
env_path = Path(".env")
print(f"\n1. .env 文件位置: {env_path.absolute()}")
print(f"   文件存在: {env_path.exists()}")

if env_path.exists():
    # 先读取文件内容看看
    with open(env_path, 'r', encoding='utf-8') as f:
        content = f.read()
        print(f"   文件内容预览: {repr(content[:100])}")
    
    # 加载 .env 文件
    result = load_dotenv(dotenv_path=env_path)
    print(f"   [OK] .env 文件已加载 (返回值: {result})")
    
    # 检查所有环境变量
    print(f"   所有环境变量键: {[k for k in os.environ.keys() if 'DEEPSEEK' in k]}")
    
    # 检查 API Key
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if api_key:
        print(f"\n2. DEEPSEEK_API_KEY:")
        print(f"   [OK] 已加载")
        print(f"   长度: {len(api_key)}")
        print(f"   前20个字符: {api_key[:20]}...")
        print(f"   格式正确: {'sk-' in api_key}")
    else:
        print(f"\n2. DEEPSEEK_API_KEY:")
        print(f"   [ERROR] 未找到")
    
    # 检查其他配置
    print(f"\n3. 其他配置:")
    print(f"   DEEPSEEK_MODEL: {os.getenv('DEEPSEEK_MODEL', '未设置')}")
    print(f"   DEEPSEEK_BASE_URL: {os.getenv('DEEPSEEK_BASE_URL', '未设置')}")
    print(f"   DATABASE_URL: {os.getenv('DATABASE_URL', '未设置')}")
else:
    print(f"   [ERROR] .env 文件不存在！")
    print(f"\n请创建 backend/.env 文件，内容如下：")
    print("DEEPSEEK_API_KEY=sk-404688d83c3e492ca3f68fb7bce66e00")
    print("DEEPSEEK_MODEL=deepseek-chat")
    print("DEEPSEEK_BASE_URL=https://api.deepseek.com")
    print("DATABASE_URL=sqlite:///./werewolf_arena.db")
    print("LOG_LEVEL=INFO")

print("\n" + "=" * 50)
