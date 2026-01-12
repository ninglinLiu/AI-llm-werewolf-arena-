import httpx
import os
import json
import re
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from ..schemas.player import LLMResponse, ActionType, PlayerAction

logger = logging.getLogger(__name__)

# 确保从 backend 目录加载 .env 文件
# __file__ = backend/app/llm/client.py
# parent = backend/app/llm
# parent.parent = backend/app
# parent.parent.parent = backend
env_path = Path(__file__).parent.parent.parent / ".env"
if not env_path.exists():
    # 如果找不到，尝试从当前工作目录
    env_path = Path(".env")
logger.info(f"Loading .env from: {env_path.absolute()}, exists: {env_path.exists()}")
load_dotenv(dotenv_path=env_path)
# 验证加载结果
api_key_check = os.getenv("DEEPSEEK_API_KEY")
if api_key_check:
    logger.info(f"DEEPSEEK_API_KEY loaded successfully (length: {len(api_key_check)})")
else:
    logger.error(f"DEEPSEEK_API_KEY not found after load_dotenv! Current dir: {os.getcwd()}")


class DeepSeekClient:
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY environment variable is required")
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.7,
    ) -> str:
        """调用 DeepSeek API，返回响应文本"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                    },
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
            except Exception as e:
                logger.error(f"DeepSeek API error: {e}")
                raise
    
    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """从文本中提取第一个 JSON 对象"""
        # 尝试直接解析
        try:
            return json.loads(text.strip())
        except:
            pass
        
        # 尝试提取 JSON 块
        json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
        matches = re.findall(json_pattern, text, re.DOTALL)
        for match in matches:
            try:
                return json.loads(match)
            except:
                continue
        
        return None
    
    async def get_player_action(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 500,
    ) -> LLMResponse:
        """获取玩家行动，强制 JSON 输出"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        
        # 强制 JSON 格式的 system prompt
        json_system_prompt = system_prompt + "\n\n重要：你必须只输出一个有效的 JSON 对象，格式如下：\n{\n  \"public_message\": \"你的公开发言（可为空字符串）\",\n  \"action\": {\n    \"type\": \"speak\" | \"vote\" | \"kill\" | \"check\" | \"witch_save\" | \"witch_poison\" | \"abstain\",\n    \"target\": 玩家编号(1-7) 或 null,\n    \"meta\": {}\n  }\n}\n不要添加任何其他文字说明，只输出 JSON。"
        
        messages[0]["content"] = json_system_prompt
        
        try:
            response_text = await self.chat_completion(messages, max_tokens=max_tokens)
            json_data = self.extract_json(response_text)
            
            if not json_data:
                logger.warning(f"Failed to extract JSON from response: {response_text[:200]}")
                return LLMResponse(
                    public_message=response_text[:200] if response_text else "",
                    action=PlayerAction(type=ActionType.ABSTAIN)
                )
            
            # 验证和转换
            public_message = json_data.get("public_message", "")[:200]  # 限制长度
            
            action_data = json_data.get("action", {})
            action_type_str = action_data.get("type", "abstain")
            try:
                action_type = ActionType(action_type_str)
            except ValueError:
                action_type = ActionType.ABSTAIN
            
            action = PlayerAction(
                type=action_type,
                target=action_data.get("target"),
                meta=action_data.get("meta", {})
            )
            
            return LLMResponse(
                public_message=public_message,
                action=action
            )
        except Exception as e:
            logger.error(f"Error getting player action: {e}")
            return LLMResponse(
                public_message="",
                action=PlayerAction(type=ActionType.ABSTAIN)
            )


# 全局客户端实例
_client: Optional[DeepSeekClient] = None


def get_llm_client() -> DeepSeekClient:
    global _client
    if _client is None:
        _client = DeepSeekClient()
    return _client
