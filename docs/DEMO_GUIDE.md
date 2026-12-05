# ClickSmith End-to-End Demo Guide

Follow this verified sequence to reproduce the complete ClickSmith pipeline locally:

```powershell
# 1. Inspect environment & dependencies (Python, Git, Harbor, Docker, Pytest, LLM mode)
.\.venv\Scripts\clicksmith.exe doctor

# 2. Clone/verify approved upstream repo (pallets/click), pin full 40-char SHA, run upstream baseline
.\.venv\Scripts\clicksmith.exe inspect

# 3. Run AST analysis, novelty/overlap gate, specs, patches, and feature/regression tests
.\.venv\Scripts\clicksmith.exe generate

# 4. Package accepted tasks into Harbor v0.25.0 layout and run harbor lint
.\.venv\Scripts\clicksmith.exe package

# 5. Run baseline fail-to-pass, oracle pass, regression, repeatability, mutation, and Harbor checks
.\.venv\Scripts\clicksmith.exe validate

# 6. Render JSON and Markdown evidence reports
.\.venv\Scripts\clicksmith.exe report
```

Or run the full orchestrated pipeline in one command:

```powershell
.\.venv\Scripts\clicksmith.exe run-all
```
