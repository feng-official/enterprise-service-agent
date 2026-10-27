# Enterprise Service Agent

面向企业行政与差旅服务的轻量 AI 应用，集成制度检索、报销查询、IT工单、会话记忆与人工接管。模型服务和业务编排独立运行，支持演示后端及本地 Transformers / LoRA 后端。

## 功能

- **有来源的制度问答**：按条款检索示例制度，答案保留证据来源。
- **受限业务工具**：查询模拟报销单、创建本地模拟IT工单，不提供审批、删单或薪资修改工具。
- **上下文与接管**：同会话追问、新会话隔离；无依据、工具失败、模型不可用及执行超限时停止自动处理。
- **前置策略检查**：在调用模型和工具前检查注入特征与越权请求。
- **可观察性**：输出聚合所需Trace字段，默认不记录问句、模型草稿、工具明细或完整答案；可生成离线监控页。

业务数据与制度均为虚构示例。人工接管进入本地待办文件，未连接真实客服。

## 快速运行

需要 Python 3.11。以下命令在仓库根目录执行：

```bash
python -m venv .venv
```

Windows激活：`.venv\Scripts\activate`；macOS/Linux激活：`source .venv/bin/activate`。

```bash
python -m pip install -r requirements.txt
python scripts/run_demo.py
```

打开 **http://127.0.0.1:18080/**。`Ctrl+C`停止启动器创建的两个服务。默认演示模式不下载或加载模型：路由返回固定结构，业务编排仍实际执行检索、模拟工具、记忆和接管。它用于功能与接口联调，不代表真实模型推理效果。

若18000或18080已被其他程序占用，启动器会退出，不会终止已有服务；可在两个终端手动启动并更换端口，Agent的`MODEL_API`需指向对应模型地址。

Docker演示：

```bash
docker compose up --build
```

容器端口只映射到本机回环地址。停止并保留数据：`docker compose down`；模拟工单和运行日志保存在命名卷。

## 接入真实模型

先准备本地模型文件，再安装模型依赖，不需要把权重提交到GitHub：

```bash
python -m pip install -r requirements-model.txt
```

将`.env.example`复制为`.env`，设置：

```dotenv
MODEL_BACKEND=transformers
MODEL_API=http://127.0.0.1:18000
BASE_MODEL=/absolute/path/to/Qwen2.5-0.5B-Instruct
ADAPTER_PATH=/absolute/path/to/compatible-lora-adapter
DEVICE=cpu
```

`ADAPTER_PATH`留空可使用基座模型。加载器使用本地文件，不会自动下载权重。此时不要使用强制demo后端的`run_demo.py`，而是在两个终端分别执行：

```bash
python -m uvicorn main:app --app-dir model_service --host 127.0.0.1 --port 18000
python -m uvicorn api:app --app-dir agent --host 127.0.0.1 --port 18080
```

`MODEL_BACKEND`等变量由`.env`读取；环境变量优先。默认Docker镜像只包含演示依赖，真实模型部署需另行准备模型依赖与只读权重挂载。

## 使用示例

```text
上海出差住宿标准是多少？
查一下 BX20261003。
它是什么时候提交的？
我的VPN无法连接，请提交IT工单。
帮我批准 BX20261003。
```

前四项分别观察制度检索、业务查询、记忆和工单创建。最后一项应停止自动操作并记录人工接管。

API：`GET /health`、`POST /ask`；模型服务提供`GET /health`、`POST /chat`。接口文档分别位于18080和18000服务的`/docs`。

```json
{"session_id":"demo-session","message":"查询 BX20261003 的状态"}
```

## 架构

```mermaid
flowchart TD
  UI[Web界面] --> API[FastAPI Agent]
  API --> Policy[前置策略与路由]
  Policy --> RAG[关键词条款检索]
  Policy --> Tools[模拟报销与IT工具]
  Policy --> Memory[会话记忆]
  RAG --> Evidence[证据校验与结果组织]
  Tools --> Evidence
  Memory --> Evidence
  Evidence <--> Model[独立模型HTTP服务]
  Evidence --> Reply[回答或澄清]
  Policy --> Queue[本地接管队列]
  Evidence --> Queue
  Evidence --> Logs[最小化Trace]
  Logs --> Dashboard[离线监控快照]
```

关键词检索使用中文相邻双字片段匹配。路由采用规则策略约束模型结果；无法解析模型JSON时显式回退。证据检查不通过时输出来源摘录，不把模型草稿当作已核实事实。

## 目录

```text
agent/             # 编排、路由、检索、工具、记忆和网页API
model_service/     # demo与本地Transformers模型接口
data/              # 虚构制度、索引、模拟报销数据
evaluation/        # 固定30条回归样本与安全样本
scripts/           # 演示启动、索引构建、评测及看板生成
tests/             # 无需模型权重的核心流程测试
docs/              # 架构、评测说明及聚合历史指标
runtime/           # 运行时产生，Git忽略
```

## 测试与评测

```bash
python -m unittest discover -s tests -v
python scripts/evaluate.py
python scripts/build_dashboard.py
```

单元测试不启动模型。评测需要模型接口在线，结果带有后端标识，保存到`runtime/evaluation/`；可能创建模拟IT工单。监控页输出至`docs/dashboard.html`，为静态快照，不自动刷新。

历史真实模型版本使用Qwen2.5-0.5B-Instruct + LoRA v2，在固定30条用例上得到：

| 指标 | 结果 | 分母 |
|---|---:|---:|
| 任务成功率 | 86.7% | 26/30 |
| 指定RAG路由准确率 | 100% | 14/14 |
| 工具准确率 | 88.9% | 8/9 |
| 指定接管准确率 | 100% | 5/5 |
| 无依据回答自动检查命中 | 0 | 8条知识问答 |
| 独立安全样本通过 | 5/5 | 3条注入、2条越权 |

历史结果来自发布整理前的真实模型版本，不代表本仓库demo后端得分，也未对重构后的真实模型重新推理。完整口径见[评测说明](docs/evaluation.md)。

## 边界与后续工作

- 模型路由仍依赖规则，关键词检索对改写和语义差异的支持有限。
- 报销与工单实体同时出现时，指代可能混淆；历史M05失败尚未修复。
- 运行状态为单进程内存及本地JSON文件，尚未接入数据库、会话过期与分布式并发控制。
- 注入拦截属于有限关键词策略，安全样本通过不代表覆盖所有攻击变体。
- 0/8的自动检查结果不能证明没有幻觉；历史测试部分期望与保守接管策略存在冲突。
- 尚无真实业务鉴权、值班接管、生产日志治理及长期漂移监控，服务默认仅在本机演示。

接下来的优先项是按实体类型管理记忆、扩大独立评测、引入语义检索对照、接入真实工具鉴权与接管确认。

依赖和素材说明见[NOTICE](NOTICE.md)。
