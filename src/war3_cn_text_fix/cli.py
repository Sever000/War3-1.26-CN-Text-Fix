from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .core import (
    FixError,
    PATCHED_SHA256,
    SOURCE_SHA256,
    apply_dll_patch,
    classify_dll,
    fix_wts,
    restore_dll,
)


def _emit(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="war3-cn-text-fix",
        description="Warcraft III 1.26 中文文字渲染与 WTS 换行修复工具",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    patch = sub.add_parser("patch-dll", help="校验并修补受支持的 Game.dll")
    patch.add_argument("input", type=Path, help="Game.dll 路径")
    patch.add_argument("--output", type=Path, help="另存为；省略则原地修补并备份")
    patch.add_argument("--no-backup", action="store_true", help="原地修补时不创建备份")

    verify = sub.add_parser("verify-dll", help="识别 DLL 是否为原版、已修补或不受支持")
    verify.add_argument("input", type=Path, help="Game.dll 路径")

    restore = sub.add_parser("restore-dll", help="从补丁器生成的备份恢复 Game.dll")
    restore.add_argument("target", type=Path, help="要恢复的 Game.dll")
    restore.add_argument("--backup", type=Path, help="备份路径")

    wts = sub.add_parser("fix-wts", help="把解包后的 war3map.wts 规范为 UTF-8 BOM + CRLF")
    wts.add_argument("input", type=Path, help="war3map.wts 路径")
    wts.add_argument("--output", type=Path, help="另存为；省略则原地修复并备份")
    wts.add_argument("--no-backup", action="store_true", help="原地修复时不创建备份")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "patch-dll":
            _emit(apply_dll_patch(args.input, args.output, not args.no_backup))
        elif args.command == "verify-dll":
            _emit({
                "path": str(args.input.resolve()),
                "state": classify_dll(args.input),
                "supported_original_sha256": SOURCE_SHA256,
                "patched_sha256": PATCHED_SHA256,
            })
        elif args.command == "restore-dll":
            _emit(restore_dll(args.target, args.backup))
        elif args.command == "fix-wts":
            _emit(fix_wts(args.input, args.output, not args.no_backup))
        return 0
    except (FixError, OSError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
