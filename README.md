# 🏥 协和医院自动抢票工具

一个基于 **Playwright + FastAPI + React** 的智能抢票系统，支持多账号管理、定时自动抢号、验证码回调、实时通知。

> ⚠️ **免责声明**：本工具仅供学习和技术研究使用。请遵守相关法律法规及平台服务条款，不得用于商业倒号等违法活动。使用者需自行承担所有责任。

## ✨ 功能特性

- 🔐 **多账号管理**：支持多个协和医院账号，独立浏览器上下文（Cookie/Storage隔离）
- ⏰ **定时调度**：基于 Cron 表达式的灵活调度，支持工作日/特定时间执行
- 🤖 **智能抢号**：Playwright 浏览器自动化 + API 加速的混合模式
- 📱 **验证码回调**：短信/图形验证码实时推送到 Web 前端，用户手动输入
- 📡 **实时通知**：WebSocket 实时推送 + 企业微信 + Server酱通知
- 🛡️ **反检测**：模拟人类操作（随机延迟、鼠标轨迹）、隐藏自动化特征
- 📊 **Web 管理界面**：React + Ant Design 仪表盘，可视化管理任务和日志
- 🐳 **Docker 部署**：一键部署，开箱即用

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────┐
│                    Web 管理界面                       │
│              React + Ant Design + TS                 │
└─────────────────────┬───────────────────────────────┘
                      │ HTTP / WebSocket
┌─────────────────────▼───────────────────────────────┐
│                 FastAPI 后端                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────────┐ │
│  │ 账号管理  │ │ 任务管理  │ │ 调度器 (APScheduler) │ │
│  └──────────┘ └──────────┘ └──────────────────────┘ │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────────┐ │
│  │ 抢号服务  │ │ 验证码服务│ │ 通知服务              │ │
│  └──────────┘ └──────────┘ └──────────────────────┘ │
│  ┌──────────────────────────────────────────────────┐│
│  │     Playwright 浏览器池 (独立上下文/反检测)        ││
│  └──────────────────────────────────────────────────┘│
└─────────────────────┬───────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────┐
│              协和医院 APP / 小程序                     │
└─────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 环境要求

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose（可选）
- Playwright 依赖的浏览器

### 方式一：Docker 一键部署（推荐）

```bash
# 1. 克隆项目
cd xiehe-ticket

# 2. 配置
cp config.example.yaml config.yaml
# 编辑 config.yaml 填入必要配置

# 3. 启动
docker-compose up -d

# 4. 访问
# 前端页面: http://localhost
# API文档:  http://localhost:8000/docs
```

### 方式二：本地开发部署

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium

# 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install --legacy-peer-deps

# 启动开发服务器
npm run dev
```

访问 `http://localhost:5173` 查看管理界面。

## 📖 使用指南

### 1. 添加账号

1. 进入「账号管理」页面
2. 点击「添加账号」，填入协和 APP 手机号和密码
3. 点击「登录验证」触发登录
4. 收到短信验证码后，在弹出窗口中输入
5. 登录成功后，账号状态变为「已登录」

### 2. 创建抢号任务

1. 进入「任务管理」页面
2. 点击「创建任务」
3. 配置以下内容：
   - **任务名称**：便于识别的名称
   - **关联账号**：选择已登录的账号
   - **目标科室/医生**：（可选）指定目标
   - **Cron 表达式**：定时规则
     - `0 7 * * 1-5` — 工作日早上7点
     - `0 15 * * *` — 每天下午3点
     - `*/5 7-8 * * *` — 早上7-8点每5分钟一次
   - **重试策略**：最大重试次数和间隔

### 3. 监控运行

- **仪表盘**：查看全局状态、活跃任务
- **日志查看**：实时查看抢号执行日志
- **通知**：抢号成功/失败会通过 WebSocket 和企业微信推送

## ⚙️ 配置说明

编辑 `config.yaml` 配置文件：

```yaml
# 浏览器设置
BROWSER_HEADLESS: true       # 生产环境设为 true，调试时设为 false
BROWSER_SLOW_MO: 200         # 操作延迟(ms)，越大越像人类

# 验证码
CAPTCHA_TIMEOUT: 120         # 验证码输入等待超时(秒)

# 通知（可选）
WECOM_WEBHOOK_URL: ""        # 企业微信机器人 Webhook
SERVER_CHAN_KEY: ""          # Server酱 Key (推送到微信)

# 协和医院相关
XIEHE_LOGIN_URL: ""          # 登录页URL（需根据实际接入点填写）
XIEHE_APPOINTMENT_URL: ""    # 挂号页URL（需根据实际接入点填写）
```

## 🛠️ 接入协和医院

本项目提供了完整的抢号框架，但需要根据协和医院实际的 APP/小程序接口进行适配：

### 需要调整的内容

1. **登录流程** (`backend/app/services/auth_service.py`)：
   - 登录页面 URL
   - 手机号/密码/验证码输入框选择器
   - 登录成功后 Token 提取方式

2. **挂号流程** (`backend/app/services/grab_service.py`)：
   - 挂号页面 URL
   - 科室列表/医生列表选择器
   - 日期/时段选择器
   - 号源状态检测逻辑
   - 预约提交按钮和确认逻辑

3. **验证码处理** (`backend/app/services/captcha_service.py`)：
   - 图形验证码选择器
   - 是否需要滑块验证

### 适配步骤

1. 启动调试模式（`BROWSER_HEADLESS: false`）
2. 手动操作一次完整的挂号流程
3. 使用 Playwright Inspector 分析页面结构
4. 替换代码中 `TODO` 标记的选择器和 URL
5. 测试自动化流程

## 📁 项目结构

```
xiehe-ticket/
├── backend/                    # 后端 Python 项目
│   ├── app/
│   │   ├── api/               # REST API 路由
│   │   │   ├── accounts.py    # 账号管理 API
│   │   │   ├── tasks.py       # 任务管理 API
│   │   │   ├── logs.py        # 日志 API
│   │   │   └── ws.py          # WebSocket 通信
│   │   ├── models/            # 数据库模型
│   │   │   ├── account.py
│   │   │   ├── task.py
│   │   │   └── log.py
│   │   ├── scheduler/         # 任务调度
│   │   │   └── engine.py      # APScheduler 封装
│   │   ├── services/          # 核心服务
│   │   │   ├── auth_service.py    # 登录认证
│   │   │   ├── grab_service.py    # 抢号核心逻辑
│   │   │   ├── captcha_service.py # 验证码处理
│   │   │   └── notify_service.py  # 消息推送
│   │   ├── browser/           # Playwright 浏览器管理
│   │   │   ├── manager.py     # 浏览器池管理
│   │   │   └── page_actions.py # 页面操作封装
│   │   ├── config.py          # 配置管理
│   │   ├── database.py        # 数据库 ORM
│   │   └── main.py            # FastAPI 入口
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # 前端 React 项目
│   ├── src/
│   │   ├── pages/             # 页面组件
│   │   │   ├── Dashboard.tsx      # 仪表盘
│   │   │   ├── AccountManager.tsx # 账号管理
│   │   │   ├── TaskManager.tsx    # 任务管理
│   │   │   └── LogViewer.tsx      # 日志查看
│   │   ├── components/        # 通用组件
│   │   ├── services/          # API 调用
│   │   └── types/             # TypeScript 类型
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml         # 容器编排
├── config.example.yaml        # 配置模板
└── README.md
```

## 🔒 安全说明

- 密码使用 Fernet 对称加密存储
- 浏览器会话 Cookie 与账号绑定，独立隔离
- 建议使用 HTTPS 部署
- 修改默认的 `SECRET_KEY` 和 `ENCRYPTION_KEY`

## 📝 License

MIT License

---

**⚠️ 重要提示**：本工具仅供学习研究。医院挂号资源是公共医疗资源，请合理使用，不要用于商业倒号牟利。违规使用造成的法律后果由使用者自行承担。
