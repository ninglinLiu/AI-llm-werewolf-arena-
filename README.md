# 🐺 LLM Werewolf Arena / AI 狼人杀竞技场

**DeepSeek Single API Multi-Role Werewolf Simulator**  
**DeepSeek 单 API 多角色狼人杀模拟器**

---<img width="2556" height="1150" alt="759a94e87eb400384c80756db34c5d94" src="https://github.com/user-attachments/assets/94e4255e-db4c-480a-9b8d-7b71a9e2e9ba" /><img width="2550" height="1153" alt="2421f032d1154afa181cfa86fc1ca899" src="https://github.com/user-attachments/assets/92732605-ff78-4b8d-9216-013a771a5d5e" /><img width="1563" height="1067" alt="5dfa6376ef30ae92c77a3b16145bf2d4" src="https://github.com/user-attachments/assets/51dbd1e4-1f41-43aa-b05e-187654049501" />




## 📖 About / 关于

**English:**  
A pure entertainment project where multiple AI players engage in a werewolf game, making speeches, voting, and taking night actions. All players use the DeepSeek API, but through different System Prompts, Personas, and private memories, they manifest as independent agents with distinct "roles and personalities."

**中文：**  
一个纯娱乐项目：多个 AI 玩家在同一局狼人杀里对话、投票、夜晚行动。所有玩家都调用 DeepSeek API，但通过不同的 System Prompt / Persona / 私密记忆隔离，表现为不同"角色与性格"的独立智能体。

---

## ✨ Features / 特性

- 🎮 **7-Player Classic Game / 7人经典局**：2 Werewolves + 1 Seer + 1 Witch + 3 Villagers / 2狼人 + 1预言家 + 1女巫 + 3村民
- 🤖 **Multi-AI Players / 多 AI 玩家**：All players powered by DeepSeek AI with different personality settings / 所有玩家由 DeepSeek AI 驱动，不同性格设定
- 🎭 **Role Isolation / 角色隔离**：Each player has independent role card, private memory, and persona / 每个玩家有独立的身份牌、私密记忆、性格设定
- 📡 **Real-time Spectating / 实时观战**：WebSocket real-time event streaming / WebSocket 实时推送对局事件
- 🎨 **Beautiful UI / 精美 UI**：Classic werewolf spectator style with voting animations and phase highlights / 经典狼人杀观战风格，支持投票动画、阶段高亮
- 💾 **Replay Function / 回放功能**：All events saved to database for replay / 所有事件写入数据库，支持回放

---

## 🚀 Quick Start / 快速开始

### Requirements / 环境要求

- Python 3.9+
- Node.js 18+
- DeepSeek API Key

### 1. Clone Repository / 克隆仓库

```bash
git clone https://github.com/ninglinLiu/AI-llm-werewolf-arena-.git
cd AI-llm-werewolf-arena-
```

### 2. Backend Setup / 后端设置

```bash
cd backend
pip install -r requirements.txt
```

Create `.env` file (copy from `.env.example` and fill in your API Key) / 创建 `.env` 文件（复制 `.env.example` 并填入你的 API Key）：

```bash
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
DATABASE_URL=sqlite:///./werewolf_arena.db
LOG_LEVEL=INFO
```

Start backend / 启动后端：

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup / 前端设置

```bash
cd frontend
npm install
```

Start frontend / 启动前端：

```bash
npm run dev
```

Frontend will be available at `http://localhost:3000` / 前端将在 `http://localhost:3000` 启动。

### 4. Start Playing / 开始游戏

1. Open browser and visit `http://localhost:3000` / 打开浏览器访问 `http://localhost:3000`
2. Click "Create New Game" / 点击"创建新对局"
3. Click "Start Game" / 点击"开始游戏"
4. Watch AI players battle! / 观看 AI 玩家对战！

---

## 📁 Project Structure / 项目结构

```
repo/
├── backend/                          # Backend (Python FastAPI)
│   └── app/
│       ├── main.py                   # FastAPI entry point
│       ├── api/
│       │   └── routes.py            # REST API and WebSocket
│       ├── engine/
│       │   └── game_engine.py       # Game engine (rule validation)
│       ├── orchestrator/
│       │   └── orchestrator.py      # Game orchestrator (flow control)
│       ├── llm/
│       │   └── client.py            # DeepSeek API client
│       ├── db/
│       │   ├── models.py            # Database models
│       │   └── database.py          # Database connection
│       └── schemas/
│           ├── game.py              # Game schemas
│           └── player.py            # Player schemas
├── frontend/                         # Frontend (Next.js 14)
│   ├── app/
│   │   ├── page.tsx                 # Lobby page
│   │   ├── game/[id]/page.tsx       # Game page
│   │   └── globals.css              # Global styles
│   ├── components/
│   │   ├── GameBoard.tsx            # Game board
│   │   ├── PlayerCard.tsx           # Player card
│   │   ├── ChatPanel.tsx            # Chat panel
│   │   ├── EventPanel.tsx           # Event panel
│   │   └── ControlPanel.tsx         # Control panel
│   └── lib/
│       └── types.ts                 # TypeScript types
├── requirements.txt                 # Python dependencies
├── package.json                     # Node.js dependencies
└── README.md                        # This file
```

---

## 🎯 API Documentation / API 文档

### REST API

- `POST /api/games` - Create new game / 创建新游戏
- `GET /api/games/{id}` - Get game information / 获取游戏信息
- `GET /api/games/{id}/players` - Get player list / 获取玩家列表
- `POST /api/games/{id}/start` - Start game / 开始游戏
- `POST /api/games/{id}/pause` - Pause game / 暂停游戏
- `POST /api/games/{id}/resume` - Resume game / 继续游戏
- `GET /api/games/{id}/replay` - Get replay data / 获取回放数据

### WebSocket

- `WS /api/ws/games/{id}` - Real-time game events / 实时接收游戏事件

**Event Types / 事件类型：**
- `phase_change` - Phase transition / 阶段切换
- `public_message` - Public speech / 公开发言
- `vote_cast` - Vote cast / 投票
- `vote_result` - Vote result / 投票结果
- `death` - Player death / 玩家死亡
- `reveal` - Identity reveal / 身份揭示
- `game_end` - Game end / 游戏结束
- `error` - Error / 错误

---

## 🎮 Game Rules / 游戏规则

### Basic 7-Player Game / 基础 7 人局

- **Roles / 角色**：2 Werewolves, 1 Seer, 1 Witch, 3 Villagers / 2 狼人、1 预言家、1 女巫、3 村民
- **Factions / 阵营**：Werewolves vs Good Guys / 狼人 vs 好人

### Game Flow / 流程

#### Night Phase / 夜晚阶段

1. **Werewolf Consensus / 狼人共识**：Choose kill target / 选择击杀目标
2. **Seer Check / 预言家查验**：Check one player's identity (only visible to Seer) / 查验一名玩家身份（仅预言家可见）
3. **Witch Action / 女巫行动**：After seeing the night kill target, choose to use antidote or poison / 看到夜晚被杀目标后，选择是否用解药或毒药

#### Day Phase / 白天阶段

1. **Announce Night Results / 公告夜晚结果**：Who died / was saved / 谁死了/是否被救
2. **Sequential Speeches / 依次发言**：Each player speaks once, length limited / 每人一次，限制长度
3. **Voting Execution / 投票处决**：Tie vote = no one out / 平票则无人出局
4. **Win Condition Check / 胜负判定**：
   - All werewolves eliminated = Good Guys win / 狼人全灭 = 好人胜
   - Werewolves >= Good Guys = Werewolves win / 狼人数量 >= 好人 = 狼人胜

---

## 🔧 Configuration / 配置说明

### Environment Variables / 环境变量

- `DEEPSEEK_API_KEY` - DeepSeek API Key (Required) / DeepSeek API Key（必需）
- `DEEPSEEK_MODEL` - Model name (Default: deepseek-chat) / 模型名称（默认：deepseek-chat）
- `DEEPSEEK_BASE_URL` - API URL (Default: https://api.deepseek.com) / API 地址（默认：https://api.deepseek.com）
- `DATABASE_URL` - Database connection (Default: SQLite) / 数据库连接（默认：SQLite）
- `LOG_LEVEL` - Log level (Default: INFO) / 日志级别（默认：INFO）

### Cost Optimization / 成本优化

- Limit `max_tokens=500` per request / 限制每次 `max_tokens=500`
- Limit `public_message` to 200 characters / 限制 `public_message` 字数上限 200 字
- Support game summary compression (future version) / 支持对局摘要压缩（未来版本）

---

## 🐛 Troubleshooting / 常见问题

### JSON Parsing Failure / JSON 解析失败

**English:**  
If LLM output doesn't match JSON format:
1. System will try to extract the first JSON object from text
2. If still fails, `action=abstain`, `public_message` truncated to first 200 characters

**中文：**  
如果 LLM 输出不符合 JSON 格式：
1. 系统会尝试从文本中提取第一个 JSON 对象
2. 如果仍失败，则 `action=abstain`，`public_message` 截取前 200 字

### How to Adjust Game Speed / 如何调整游戏速度

**English:**  
Set `config.speed` parameter when creating game (default 1.0):
- `speed > 1.0`: Faster
- `speed < 1.0`: Slower

**中文：**  
在创建游戏时设置 `config.speed` 参数（默认 1.0）：
- `speed > 1.0`：更快
- `speed < 1.0`：更慢

### How to Extend Character Pack / 如何扩展角色包

**English:**  
Modify the `PERSONAS` list in `backend/app/orchestrator/orchestrator.py` to add new personality settings.

**中文：**  
修改 `backend/app/orchestrator/orchestrator.py` 中的 `PERSONAS` 列表，添加新的性格设定。

### Backend Startup Failed / 后端启动失败

**English:**
1. Check Python version (requires 3.9+)
2. Check if dependencies are installed: `pip install -r requirements.txt`
3. Check if `DEEPSEEK_API_KEY` in `.env` file is correct

**中文：**
1. 检查 Python 版本（需要 3.9+）
2. 检查依赖是否安装完整：`pip install -r requirements.txt`
3. 检查 `.env` 文件中的 `DEEPSEEK_API_KEY` 是否正确

### Frontend Cannot Connect to Backend / 前端无法连接后端

**English:**
1. Confirm backend is running on `http://localhost:8000`
2. Check browser console for CORS errors
3. Confirm `API_BASE` and `WS_BASE` in `frontend/app/game/[id]/page.tsx` are correct

**中文：**
1. 确认后端已启动在 `http://localhost:8000`
2. 检查浏览器控制台是否有 CORS 错误
3. 确认 `frontend/app/game/[id]/page.tsx` 中的 `API_BASE` 和 `WS_BASE` 配置正确

---

## 📝 Development Notes / 开发说明

### Rule Enforcement / 规则强制执行

**English:**  
- LLM only handles [public speech] + [action selection]
- Any illegal action is rejected by the engine, requiring LLM to re-output or change to abstain
- Rules are implemented in `backend/app/engine/game_engine.py`

**中文：**  
- LLM 只负责【public 发言】+【action 选择】
- 任何非法 action 由引擎拒绝并要求 LLM 重新输出或改为 abstain
- 规则在 `backend/app/engine/game_engine.py` 中实现

### Multi-AI Player Isolation / 多 AI 玩家隔离

**English:**  
Each player has independent:
- `role_card` (identity card)
- `private_memory` (only visible to self: check results, potion status, reasoning notes)
- `persona` (personality setting)

Public channel: All players can see, but only "summary + recent N messages" are included in prompt to avoid token explosion.

**中文：**  
每个玩家有独立的：
- `role_card`（身份牌）
- `private_memory`（仅自己可见：查验结果、药水状态、推理笔记）
- `persona`（性格设定）

公共频道：所有玩家都能看到，但只拿"摘要 + 最近 N 条消息"进 prompt，避免 token 爆炸。

### LLM Output Protocol / LLM 输出协议

**English:**  
When it's a player's turn, LLM must output JSON:

```json
{
  "public_message": "Speech visible to all (can be empty)",
  "action": {
    "type": "speak" | "vote" | "kill" | "check" | "witch_save" | "witch_poison" | "abstain",
    "target": 1-7 or null,
    "meta": {}
  }
}
```

**中文：**  
每次轮到玩家行动时，LLM 必须输出 JSON：

```json
{
  "public_message": "对所有人可见的发言（可为空）",
  "action": {
    "type": "speak" | "vote" | "kill" | "check" | "witch_save" | "witch_poison" | "abstain",
    "target": 1-7 或 null,
    "meta": {}
  }
}
```

---

## 📄 License / 许可证

MIT License

---

## 🙏 Acknowledgments / 致谢

- DeepSeek for providing powerful LLM API / DeepSeek 提供强大的 LLM API
- FastAPI, Next.js, Tailwind CSS and other excellent frameworks / FastAPI、Next.js、Tailwind CSS 等优秀框架

---

## 🔗 Links / 链接

- **Repository / 仓库**: https://github.com/ninglinLiu/AI-llm-werewolf-arena-
- **DeepSeek API**: https://www.deepseek.com/

---

**Enjoy the fun of AI Werewolf! / 享受 AI 狼人杀的乐趣！** 🎉
