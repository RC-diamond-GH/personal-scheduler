# Personal Scheduler

> 本 README.md 由 AI 生成
> 其实所有代码也是

使用自然语言约束与（可选）大语言模型，生成带 **Mermaid Gantt** 的每日日程规划。命令行入口为 `psched`。

## 功能概览

- **今日规划**（`psched` / `psched plan`）：结合全局约束、今日临时说明与近期历史，输出 Markdown 规划并写入历史文件。
- **配置与约束**（`psched config`）：通过系统编辑器（优先 `$EDITOR`，否则 `vim`）编辑 LLM 配置与条件约束。
- **历史**（`psched history`）：浏览、查看或再次编辑已保存的某日规划。
- **首次运行**：若尚未初始化，会自动创建用户数据目录并进入初始化向导。

若 `~/psched/config.yaml` 中的 LLM 配置不可用，程序会**自动回退到本地启发式规划**，并提示原因。

> 编者注: 你也可以通过 ~/psched 来手动管理工具的各项配置
> 每次生成今日规划的时候, 用到的提示词有一次 LLM API 调用从 constraints.md 分析出的今日约束, 以及前三天的日程规划。所以你也可以在日程规划里写一写反馈
> 很简陋对吧, 只能说对我来说够用😋

## 环境要求

- **Python 3.13+**

## 安装

### 使用 pipx（推荐，安装全局命令 `psched`）

需已安装 [pipx](https://pipx.pypa.io/)（例如 macOS：`brew install pipx && pipx ensurepath`）。

```bash
cd /path/to/personal-scheduler
pipx install .
```

或使用本仓库 Makefile：

```bash
make deploy
```

### 从源码运行（不安装）

```bash
make run
# 等价于：PYTHONPATH=src python3 -m personal_scheduler.cli
```

### 构建发布包

```bash
make build
```

## 快速开始

1. 安装后执行：

   ```bash
   psched
   ```

2. 按向导在 `~/psched/` 下完成 **LLM 配置**（`config.yaml`）与 **条件约束**（`constraints.md`）。约束文件通常分为：习惯区、强制区、客观区（见设计文档说明）。

3. 日常使用：

   ```bash
   psched plan    # 生成今日规划（也可直接 psched，默认即 plan）
   psched config  # 编辑配置或约束
   psched history # 查看历史规划
   ```

数据目录默认为 **`~/psched/`**（含 `config.yaml`、`constraints.md` 与 `history/` 等）。

## 常用 Make 目标

| 目标       | 说明                         |
|------------|------------------------------|
| `make run` | 以 `PYTHONPATH=src` 运行 CLI |
| `make test`| 运行单元测试                 |
| `make deploy` | 通过 pipx 安装/刷新 `psched` |
| `make build`  | 构建 wheel/sdist             |
| `make clean`  | 清理构建产物与缓存           |

## 项目结构（简要）

- `src/personal_scheduler/`：CLI、领域服务、LLM 客户端与本地存储实现。
- `design/`：产品与 CLI 交互设计文档。
- `tests/`：单元测试。

## 更多说明

交互流程与编辑器行为详见 `design/cooked/cli_design.md`；整体产品思路见 `design/raw/design.md`。
