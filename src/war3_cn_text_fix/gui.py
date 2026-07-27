from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import (
    PATCHED_SHA256,
    SOURCE_SHA256,
    FixError,
    apply_dll_patch,
    classify_dll,
    file_digest,
    fix_wts,
    restore_dll,
)

APP_NAME = "Warcraft III 1.26 中文文字修复工具"
VERSION = "1.0.0"


STATE_LABELS = {
    "supported-original": "检测到受支持的原始 Game.dll，可以修复。",
    "already-patched": "当前 Game.dll 已经完成中文文字修复。",
}


def state_to_text(state: str) -> str:
    if state in STATE_LABELS:
        return STATE_LABELS[state]
    if state.startswith("unsupported-size:"):
        return f"文件大小不匹配（{state.partition(':')[2]} 字节），没有写入文件。"
    if state.startswith("unsupported-hash:"):
        return f"此 Game.dll 版本不在支持列表中，SHA-256：{state.partition(':')[2]}"
    return state


def application_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def detect_game_dll(candidates: list[Path] | None = None) -> Path | None:
    search = candidates or [application_dir(), Path.cwd()]
    seen: set[Path] = set()
    for base in search:
        base = base.resolve()
        if base in seen:
            continue
        seen.add(base)
        candidate = base / "Game.dll"
        if candidate.is_file():
            return candidate
    return None


def backup_path_for(dll_path: Path) -> Path:
    return dll_path.with_name(dll_path.name + ".war3-cn-text-fix.bak")


def run_self_test(source: Path, expected: Path, output: Path, report: Path) -> int:
    result: dict[str, object]
    try:
        apply_result = apply_dll_patch(source, output, backup=False)
        actual_hash = file_digest(output)
        expected_hash = file_digest(expected)
        ok = actual_hash == expected_hash == PATCHED_SHA256
        result = {
            "ok": ok,
            "source": str(source.resolve()),
            "output": str(output.resolve()),
            "expected": str(expected.resolve()),
            "actual_sha256": actual_hash,
            "expected_file_sha256": expected_hash,
            "known_patched_sha256": PATCHED_SHA256,
            "patch_result": apply_result,
        }
        code = 0 if ok else 3
    except Exception as exc:  # report failures from a windowed executable
        result = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        code = 2
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return code


class FixApp(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=18)
        self.master = master
        self.dll_path = tk.StringVar()
        self.status = tk.StringVar(value="请选择 Warcraft III 1.26 游戏目录中的 Game.dll。")
        self._build()
        detected = detect_game_dll()
        if detected:
            self.dll_path.set(str(detected))
            self.refresh_status()

    def _build(self) -> None:
        self.master.title(f"{APP_NAME} v{VERSION}")
        self.master.minsize(690, 430)
        self.master.geometry("760x470")
        self.master.option_add("*Font", ("Microsoft YaHei UI", 10))
        self.grid(sticky="nsew")
        self.master.columnconfigure(0, weight=1)
        self.master.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        ttk.Label(self, text=APP_NAME, font=("Microsoft YaHei UI", 17, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 5)
        )
        ttk.Label(
            self,
            text="修复中文叠字、错字、旧字残留，以及解包后 war3map.wts 的帮助页乱码。",
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 18))

        ttk.Label(self, text="Game.dll：").grid(row=2, column=0, sticky="w")
        entry = ttk.Entry(self, textvariable=self.dll_path)
        entry.grid(row=3, column=0, sticky="ew", padx=(0, 8), pady=(5, 10))
        ttk.Button(self, text="选择文件…", command=self.choose_dll).grid(row=3, column=1, pady=(5, 10))
        ttk.Button(self, text="检查", command=self.refresh_status).grid(row=3, column=2, padx=(8, 0), pady=(5, 10))

        status_box = ttk.LabelFrame(self, text="当前状态", padding=12)
        status_box.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(0, 15))
        status_box.columnconfigure(0, weight=1)
        ttk.Label(status_box, textvariable=self.status, wraplength=680).grid(row=0, column=0, sticky="w")

        actions = ttk.Frame(self)
        actions.grid(row=5, column=0, columnspan=3, sticky="ew")
        actions.columnconfigure((0, 1, 2), weight=1)
        ttk.Button(actions, text="一键修复 Game.dll", command=self.patch_dll).grid(
            row=0, column=0, sticky="ew", padx=(0, 5), ipady=7
        )
        ttk.Button(actions, text="恢复原始 DLL", command=self.restore).grid(
            row=0, column=1, sticky="ew", padx=5, ipady=7
        )
        ttk.Button(actions, text="修复 war3map.wts", command=self.repair_wts).grid(
            row=0, column=2, sticky="ew", padx=(5, 0), ipady=7
        )

        info = ttk.LabelFrame(self, text="说明", padding=12)
        info.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(18, 0))
        self.rowconfigure(6, weight=1)
        ttk.Label(
            info,
            justify="left",
            wraplength=680,
            text=(
                "• 修补前请退出 Warcraft III。程序只接受经过严格 SHA-256 校验的特定 1.26 Game.dll。\n"
                "• 原地修补会自动生成 Game.dll.war3-cn-text-fix.bak；可以随时点击“恢复原始 DLL”。\n"
                "• WTS 功能用于地图中解包出来的 war3map.wts，处理后需自行导回地图。\n"
                "• 程序不会下载、启动或修改其他游戏文件。"
            ),
        ).grid(row=0, column=0, sticky="nw")

    def selected_dll(self) -> Path:
        raw = self.dll_path.get().strip().strip('"')
        if not raw:
            raise FixError("请先选择 Game.dll")
        path = Path(raw)
        if not path.is_file():
            raise FixError(f"文件不存在：{path}")
        return path

    def choose_dll(self) -> None:
        initial = Path(self.dll_path.get()).parent if self.dll_path.get() else application_dir()
        selected = filedialog.askopenfilename(
            title="选择 Warcraft III 1.26 Game.dll",
            initialdir=str(initial),
            filetypes=[("Game.dll", "Game.dll"), ("DLL 文件", "*.dll"), ("所有文件", "*.*")],
        )
        if selected:
            self.dll_path.set(selected)
            self.refresh_status()

    def refresh_status(self) -> None:
        try:
            path = self.selected_dll()
            state = classify_dll(path)
            backup = backup_path_for(path)
            suffix = f"\n已找到恢复备份：{backup.name}" if backup.is_file() else ""
            self.status.set(state_to_text(state) + suffix)
        except (FixError, OSError) as exc:
            self.status.set(f"检查失败：{exc}")

    def patch_dll(self) -> None:
        try:
            path = self.selected_dll()
            state = classify_dll(path)
            if state == "already-patched":
                messagebox.showinfo(APP_NAME, "当前 DLL 已经修复，无需重复操作。")
                return
            if state != "supported-original":
                raise FixError(state_to_text(state))
            if not messagebox.askyesno(
                APP_NAME,
                f"即将修补：\n{path}\n\n程序会先创建原始 DLL 备份。确认继续吗？",
            ):
                return
            result = apply_dll_patch(path)
            self.refresh_status()
            messagebox.showinfo(
                APP_NAME,
                "修复完成。\n\n"
                f"输出 SHA-256：{result['sha256']}\n"
                f"备份：{result['backup']}",
            )
        except (FixError, OSError) as exc:
            messagebox.showerror(APP_NAME, f"修复失败：\n{exc}")
            self.refresh_status()

    def restore(self) -> None:
        try:
            path = self.selected_dll()
            backup = backup_path_for(path)
            if not backup.is_file():
                raise FixError(f"没有找到补丁器生成的备份：\n{backup}")
            if not messagebox.askyesno(APP_NAME, f"将用以下备份恢复 Game.dll：\n{backup}\n\n确认继续吗？"):
                return
            result = restore_dll(path, backup)
            self.refresh_status()
            messagebox.showinfo(APP_NAME, f"恢复完成。\nSHA-256：{result['sha256']}")
        except (FixError, OSError) as exc:
            messagebox.showerror(APP_NAME, f"恢复失败：\n{exc}")
            self.refresh_status()

    def repair_wts(self) -> None:
        selected = filedialog.askopenfilename(
            title="选择解包后的 war3map.wts",
            filetypes=[("Warcraft 字符串表", "*.wts"), ("所有文件", "*.*")],
        )
        if not selected:
            return
        path = Path(selected)
        try:
            result = fix_wts(path)
            messagebox.showinfo(
                APP_NAME,
                f"WTS 处理完成：{result['status']}\n"
                f"SHA-256：{result['sha256']}\n"
                f"备份：{result['backup'] or '文件内容原本已经符合要求'}",
            )
        except (FixError, OSError) as exc:
            messagebox.showerror(APP_NAME, f"WTS 处理失败：\n{exc}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--self-test-source", type=Path)
    parser.add_argument("--self-test-expected", type=Path)
    parser.add_argument("--self-test-output", type=Path)
    parser.add_argument("--self-test-report", type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(list(sys.argv[1:] if argv is None else argv))
    self_test_values = (
        args.self_test_source,
        args.self_test_expected,
        args.self_test_output,
        args.self_test_report,
    )
    if any(self_test_values):
        if not all(self_test_values):
            return 4
        return run_self_test(*self_test_values)

    root = tk.Tk()
    try:
        if os.name == "nt":
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    FixApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
