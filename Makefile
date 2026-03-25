PYTHON ?= python3

.PHONY: help run graph graph-mermaid deploy build clean

help:
	@echo "Personal Scheduler 常用命令:"
	@echo ""
	@echo "  make run           # 运行默认主流程 (等价于 psched)"
	@echo "  make test          # 运行全部单元测试"
	@echo "  make graph         # 生成依赖图 JSON"
	@echo "  make graph-mermaid # 生成依赖图 Mermaid"
	@echo "  make deploy        # 本地部署安装 psched 命令"
	@echo "  make build         # 构建发布包 (wheel/sdist)"
	@echo "  make clean         # 清理构建产物和缓存"

run:
	PYTHONPATH=src $(PYTHON) -m personal_scheduler.cli

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -p 'test_*.py'

graph:
	py-project-analyzer --root src --format json --out design/cooked/project_graph.json

graph-mermaid:
	py-project-analyzer --root src --format mermaid --out design/cooked/project_graph.md

deploy:
	@if ! command -v pipx >/dev/null 2>&1; then \
		echo "未检测到 pipx。请先安装: brew install pipx && pipx ensurepath"; \
		exit 1; \
	fi
	pipx install --force .
	@echo "部署完成。可使用 'psched --help' 验证。"

build:
	$(PYTHON) -m pip install --upgrade build
	$(PYTHON) -m build

clean:
	rm -rf build dist .pytest_cache .coverage
	rm -rf src/*.egg-info src/*/*.egg-info
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
