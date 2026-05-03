#  AIOps-Agent-System: 云原生智能运维与故障自愈系统

基于大语言模型（LLM）与 Prometheus 监控栈构建的 **L3 级自动驾驶运维系统**。该系统实现了从“指标采集 -> 异常告警 -> AI 根因诊断 -> 安全自愈 -> 可视化大盘”的完整无人值守闭环，深度践行 SRE（站点可靠性工程）降低 Toil 的核心理念。

##  核心特性 (Core Features)

*    **AI 智能诊断中枢**: 摒弃传统的静态规则排障，引入大模型 Agent（基于 LangChain）。Agent 接收 Alertmanager Webhook 后，自动调用服务器 Shell 命令与 PromQL 进行多维交叉验证，秒级输出根因报告。
*    **爆炸半径控制 (Blast Radius Control)**: 创新的安全自愈机制。内置严格的“自愈白名单护城河”，Agent 具备终止异常进程（如内存泄漏、恶意压测）的权限，但所有动作必须经过安全策略校验，兼顾止损效率与生产安全。
*    **全透明可观测大屏**: 独立开发 Web UI 实时诊断大盘。告警源、AI 推理过程、处置动作及业务恢复状态流实时渲染，让“黑盒”的 AI 决策过程完全透明。
*    **云原生架构**: 监控底座（Prometheus, Grafana, Alertmanager, Node Exporter）全部容器化，支持 Docker Compose 一键拉起，具备极强的环境一致性与可移植性。

##  系统架构 (Architecture)

1. **感知层 (Sense)**: `Node Exporter` 及自定义 Exporter 采集宿主机全量黄金指标。
2. **规则层 (Alert)**: `Prometheus` 结合动态阈值触发告警，`Alertmanager` 负责去重、分组并路由发送 Webhook。
3. **思考层 (Think)**: `FastAPI` 网关接收告警，唤醒 LLM Agent 执行 SOP 级智能排查。
4. **行动层 (Act)**: `my_tools.py` 执行本地观测命令（`top`, `free`, `df`）或执行受限的自愈动作（`kill`）。

##  目录结构 (Directory Structure)
```text
AIOps-Agent-System/
├── agent-core/                 # AI Agent 核心逻辑
│   ├── final_agent.py          # 系统主入口 (FastAPI + LangChain 引擎)
│   ├── my_tools.py             # Agent 武器库 (系统探测与自愈执行器)
│   └── agent_server.py         # 基础网关代码 (用于连通性测试)
├── modern-monitoring/          # 云原生监控底座
│   ├── docker-compose.yml      # 监控组件一键编排
│   ├── prometheus/             # Prometheus 主配置与报警规则
│   └── alertmanager/           # Alertmanager 路由配置
└── README.md
