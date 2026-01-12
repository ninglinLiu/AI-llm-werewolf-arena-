#!/usr/bin/env python
"""修复 .env 文件，移除 BOM"""
import os
from pathlib import Path

env_path = Path(".env")
api_key = "sk-404688d83c3e492ca3f68fb7bce66e00"

content = f"""DEEPSEEK_API_KEY={api_key}
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
DATABASE_URL=sqlite:///./werewolf_arena.db
LOG_LEVEL=INFO
"""

# 使用 UTF-8 无 BOM 编码写入
with open(env_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)

print(f"[OK] 已创建 .env 文件（无BOM）: {env_path.absolute()}")

# 验证
with open(env_path, 'rb') as f:
    first_bytes = f.read(3)
    if first_bytes == b'\xef\xbb\xbf':
        print("[ERROR] 文件仍有 BOM!")
    else:
        print("[OK] 文件无 BOM")
