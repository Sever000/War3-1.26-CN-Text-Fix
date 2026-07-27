# Windows EXE Release Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为现有 Warcraft III 1.26 中文文字修复核心提供单文件 Windows 图形化修补工具，并作为 GitHub Release 附件发布。

**Architecture:** 保持 `core.py` 中已经验证的字节修补与 WTS 规范化逻辑不变；新增仅负责文件选择、状态展示和调用核心函数的 Tkinter GUI。使用 PyInstaller 生成无控制台的单文件 EXE，并通过 tag 驱动的 GitHub Actions 工作流保证后续版本可复现构建。

**Tech Stack:** Python 3.11、标准库 Tkinter、PyInstaller、unittest、GitHub Actions。

---

### Task 1: GUI 应用入口

**Files:**
- Create: `src/war3_cn_text_fix/gui.py`
- Test: `tests/test_gui_helpers.py`

- [ ] 增加默认路径探测、状态中文化和异常消息格式化测试。
- [ ] 实现 GUI 辅助函数并运行测试。
- [ ] 实现选择 DLL、检查状态、一键修补、恢复备份、选择并修复 WTS 的窗口。
- [ ] 确认 GUI 只调用 `core.py` 的公开接口，不复制补丁数据。

### Task 2: Windows 构建配置

**Files:**
- Create: `War3CNTextFix.spec`
- Create: `build.ps1`
- Create: `version_info.txt`
- Create: `.github/workflows/release.yml`

- [ ] 固定 EXE 名称和 Windows 文件版本 `1.0.0.0`。
- [ ] 用 Python 3.11 和 PyInstaller 构建单文件无控制台程序。
- [ ] 在 tag `v*` 推送时自动构建并把 EXE 附加到 GitHub Release。

### Task 3: 使用说明

**Files:**
- Modify: `README.md`
- Create: `docs/GUI.md`

- [ ] 在 README 顶部增加 Releases 下载和一键修复流程。
- [ ] 记录原版哈希限制、自动备份路径、恢复方法和 WTS 操作边界。

### Task 4: 验证与发布

**Files:**
- Verify: `dist/War3-1.26-CN-Text-Fix-v1.0.0.exe`

- [ ] 运行全部单元测试。
- [ ] 构建 EXE 并确认 PE 文件、版本信息和 SHA-256。
- [ ] 用 EXE 的命令行自检入口，从原始 DLL 生成临时结果并与实测 DLL 哈希比较。
- [ ] 扫描 Git 跟踪文件，确认没有游戏二进制、地图、备份或凭据。
- [ ] 提交、推送、创建 `v1.0.0` Release 并上传 EXE 与 SHA-256 校验文件。