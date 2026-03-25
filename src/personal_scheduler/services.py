from __future__ import annotations

from personal_scheduler.agents import ConstraintRefiner, SchedulePlanner
from personal_scheduler.models import AppPaths
from personal_scheduler.ports import Clock, Editor, FileStore, HistoryStore, IO, LongTextInput
from personal_scheduler.templates import CONFIG_TEMPLATE, CONSTRAINTS_TEMPLATE


class InitializationWizard:
    def __init__(self, paths: AppPaths, io: IO, files: FileStore, editor: Editor) -> None:
        self.paths = paths
        self.io = io
        self.files = files
        self.editor = editor

    def run(self) -> None:
        self.io.print("欢迎使用 Personal Scheduler! 检测到您是首次运行，即将进行初始化...")
        self.files.mkdir(self.paths.root)
        self.files.mkdir(self.paths.history_dir)
        self.files.write_if_missing(self.paths.config_file, CONFIG_TEMPLATE)
        self.files.write_if_missing(self.paths.constraints_file, CONSTRAINTS_TEMPLATE)
        self.io.print("正在创建工作目录 ~/psched/... 完成。")

        self.io.print("\n[1/2] 配置 LLM API")
        self.io.input("按回车进入编辑器...")
        self.editor.open(self.paths.config_file)

        self.io.print("\n[2/2] 设置全局条件约束")
        self.io.input("按回车进入编辑器...")
        self.editor.open(self.paths.constraints_file)

        self.io.print("\n初始化完成！您现在可以运行 `psched plan` 来生成日程规划。")


class BootstrapService:
    def __init__(self, paths: AppPaths, files: FileStore, wizard: InitializationWizard) -> None:
        self.paths = paths
        self.files = files
        self.wizard = wizard

    def ensure_initialized(self) -> None:
        required_paths = [
            self.paths.root,
            self.paths.history_dir,
            self.paths.config_file,
            self.paths.constraints_file,
        ]
        if not all(self.files.exists(path) for path in required_paths):
            self.wizard.run()


class ConfigService:
    def __init__(self, paths: AppPaths, io: IO, editor: Editor) -> None:
        self.paths = paths
        self.io = io
        self.editor = editor

    def run(self) -> None:
        self.io.print("请选择要编辑的配置文件：")
        self.io.print("1. LLM API 配置 (~/psched/config.yaml)")
        self.io.print("2. 全局条件约束 (~/psched/constraints.md)")
        choice = self.io.input("[1/2] (默认: 2): ").strip() or "2"
        if choice == "1":
            self.editor.open(self.paths.config_file)
            self.io.print("LLM 配置已更新。")
            return
        self.editor.open(self.paths.constraints_file)
        self.io.print("条件约束已更新。")


class PlanService:
    def __init__(
        self,
        paths: AppPaths,
        io: IO,
        files: FileStore,
        history: HistoryStore,
        long_text_input: LongTextInput,
        clock: Clock,
        editor: Editor,
        constraint_refiner: ConstraintRefiner,
        schedule_planner: SchedulePlanner,
    ) -> None:
        self.paths = paths
        self.io = io
        self.files = files
        self.history = history
        self.long_text_input = long_text_input
        self.clock = clock
        self.editor = editor
        self.constraint_refiner = constraint_refiner
        self.schedule_planner = schedule_planner

    def run(self) -> None:
        target_day = self.clock.today()
        note = self._collect_today_note()
        constraints = self.files.read_text(self.paths.constraints_file)
        recent_plans = self.history.recent_plans(limit=3)

        self.io.print("[系统提示] 正在整理今日约束 (约束条件整理 Agent)...")
        refined_constraints = self.constraint_refiner.refine(constraints, note, target_day)
        self.io.print("[系统提示] 正在生成今日规划 (日程规划 Agent)...")
        plan = self.schedule_planner.plan(refined_constraints, recent_plans, target_day)
        output_file = self.history.save_plan(target_day, plan)

        self.io.print(f"[系统提示] 今日规划已生成并保存至 {output_file}")
        adjust = self.io.input("是否需要手动微调生成的规划？[y/N]: ").strip().lower()
        if adjust == "y":
            self.editor.open(output_file)
            self.io.print("已完成手动调整。")

    def _collect_today_note(self) -> str:
        answer = self.io.input(
            "> 请输入今天的特殊要求或心情（单行输入；输入 'v' 使用 vim 多行编辑；回车跳过）：\n"
        ).strip()
        if answer != "v":
            return answer
        return self.long_text_input.collect("# 输入今天的特殊要求或心情\n")


class HistoryService:
    def __init__(self, io: IO, history: HistoryStore, editor: Editor) -> None:
        self.io = io
        self.history = history
        self.editor = editor

    def run(self) -> None:
        entries = self.history.list_plan_paths()
        if not entries:
            self.io.print("暂无历史规划。")
            return

        self.io.print("历史规划列表：")
        for index, item in enumerate(entries, start=1):
            self.io.print(f"{index}. {item.stem}")

        answer = self.io.input("请选择要查看/编辑的序号（q 退出）：").strip().lower()
        if answer == "q":
            return
        if not answer.isdigit():
            self.io.print("输入无效。")
            return
        idx = int(answer) - 1
        if idx < 0 or idx >= len(entries):
            self.io.print("序号超出范围。")
            return

        selected = entries[idx]
        mode = self.io.input("输入 v 查看文本，输入 e 进入编辑器（默认 v）：").strip().lower() or "v"
        if mode == "e":
            self.editor.open(selected)
            return
        self.io.print(self.history.read_plan(selected))

