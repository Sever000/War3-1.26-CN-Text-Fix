from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import shutil
import tempfile

EXPECTED_SIZE = 12_042_240
SOURCE_SHA256 = "6D21BD9A0F9FBC8446F455C9E89AC994FED68174426FE608FCB9BAEFD4DEC53C"
PATCHED_SHA256 = "510CE98D62E7CD1BF28B98E539CA5ADD8D6AC54B2C52D6038FA02AAA40AC4951"


class FixError(RuntimeError):
    """Base error for a rejected or failed operation."""


class UnsupportedBuildError(FixError):
    """The input is not the byte-exact supported Game.dll build."""


class PatchConflictError(FixError):
    """Expected bytes at a patch site do not match."""


@dataclass(frozen=True)
class Patch:
    offset: int
    old: bytes
    new: bytes
    purpose: str


PATCHES = (
    Patch(0x7BB959, bytes.fromhex("DD053019946F"), bytes.fromhex("DD05C05B986F"), "glyph UV scale 1/256 -> 1/1024"),
    Patch(0x7C1CE2, bytes.fromhex("C70000040000"), bytes.fromhex("C70000100000"), "texture pitch 0x400 -> 0x1000"),
    Patch(0x7C1D28, bytes.fromhex("C1E608"), bytes.fromhex("C1E60A"), "row offset shift 8 -> 10"),
    Patch(0x7C1DC7, bytes.fromhex("81C600040000"), bytes.fromhex("81C600100000"), "destination stride A"),
    Patch(0x7C1DED, bytes.fromhex("740F"), bytes.fromhex("9090"), "clear reused glyph region"),
    Patch(0x7C1E0A, bytes.fromhex("81C600040000"), bytes.fromhex("81C600100000"), "destination stride B"),
    Patch(0x7C34C0, bytes.fromhex("BA00010000"), bytes.fromhex("BA00040000"), "atlas edge 256 -> 1024"),
    Patch(0x7C4C3C, bytes.fromhex("B800010000"), bytes.fromhex("B800040000"), "allocator height 256 -> 1024"),
    Patch(0x7C4C63, bytes.fromhex("C7041000010000"), bytes.fromhex("C7041000040000"), "allocator width 256 -> 1024"),
    Patch(0x7C5C79, bytes.fromhex("0F84ED000000"), bytes.fromhex("0F849DFFFFFF"), "repeat eviction until allocation succeeds"),
    Patch(0xAACFB4, bytes.fromhex("0000003B"), bytes.fromhex("0000003A"), "half texel 1/512 -> 1/2048"),
)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest().upper()


def file_digest(path: Path) -> str:
    with path.open("rb") as stream:
        h = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest().upper()


def classify_dll(path: Path) -> str:
    data = path.read_bytes()
    actual = digest(data)
    if len(data) != EXPECTED_SIZE:
        return f"unsupported-size:{len(data)}"
    if actual == SOURCE_SHA256:
        return "supported-original"
    if actual == PATCHED_SHA256:
        return "already-patched"
    return f"unsupported-hash:{actual}"


def patched_bytes(source: bytes) -> bytes:
    if len(source) != EXPECTED_SIZE:
        raise UnsupportedBuildError(
            f"文件大小不匹配：得到 {len(source)}，预期 {EXPECTED_SIZE} 字节"
        )
    actual = digest(source)
    if actual == PATCHED_SHA256:
        return source
    if actual != SOURCE_SHA256:
        raise UnsupportedBuildError(
            f"Game.dll SHA-256 不受支持：{actual}；预期原版 {SOURCE_SHA256}"
        )

    result = bytearray(source)
    for patch in PATCHES:
        found = bytes(result[patch.offset : patch.offset + len(patch.old)])
        if found != patch.old:
            raise PatchConflictError(
                f"偏移 0x{patch.offset:X} 字节冲突：得到 {found.hex().upper()}，"
                f"预期 {patch.old.hex().upper()}"
            )
        result[patch.offset : patch.offset + len(patch.new)] = patch.new

    output = bytes(result)
    actual_output = digest(output)
    if actual_output != PATCHED_SHA256:
        raise PatchConflictError(
            f"补丁输出校验失败：得到 {actual_output}，预期 {PATCHED_SHA256}"
        )
    return output


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def apply_dll_patch(input_path: Path, output_path: Path | None = None, backup: bool = True) -> dict[str, str]:
    input_path = input_path.resolve()
    output_path = (output_path or input_path).resolve()
    source = input_path.read_bytes()
    source_hash = digest(source)
    output = patched_bytes(source)

    if output_path == input_path and source_hash == PATCHED_SHA256:
        return {"status": "already-patched", "path": str(input_path), "sha256": source_hash}

    backup_path = input_path.with_name(input_path.name + ".war3-cn-text-fix.bak")
    if output_path == input_path and backup:
        if backup_path.exists():
            backup_hash = file_digest(backup_path)
            if backup_hash != SOURCE_SHA256:
                raise FixError(f"现有备份不是受支持的原版 DLL：{backup_path} ({backup_hash})")
        else:
            shutil.copy2(input_path, backup_path)

    _atomic_write(output_path, output)
    return {
        "status": "patched",
        "input": str(input_path),
        "output": str(output_path),
        "source_sha256": source_hash,
        "sha256": digest(output),
        "backup": str(backup_path) if output_path == input_path and backup else "",
    }


def restore_dll(target_path: Path, backup_path: Path | None = None) -> dict[str, str]:
    target_path = target_path.resolve()
    backup_path = (backup_path or target_path.with_name(target_path.name + ".war3-cn-text-fix.bak")).resolve()
    data = backup_path.read_bytes()
    actual = digest(data)
    if actual != SOURCE_SHA256:
        raise UnsupportedBuildError(f"备份 SHA-256 不匹配：{actual}")
    _atomic_write(target_path, data)
    return {"status": "restored", "path": str(target_path), "sha256": actual}


def normalize_wts_bytes(data: bytes) -> bytes:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise FixError("WTS 不是有效的 UTF-8 文本，请先确认地图文本编码") from exc
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")
    return b"\xEF\xBB\xBF" + normalized.encode("utf-8")


def fix_wts(input_path: Path, output_path: Path | None = None, backup: bool = True) -> dict[str, str | int]:
    input_path = input_path.resolve()
    output_path = (output_path or input_path).resolve()
    source = input_path.read_bytes()
    output = normalize_wts_bytes(source)
    backup_path = input_path.with_name(input_path.name + ".war3-cn-text-fix.bak")

    if output_path == input_path and backup and output != source:
        if not backup_path.exists():
            shutil.copy2(input_path, backup_path)
    if output != source or output_path != input_path:
        _atomic_write(output_path, output)

    return {
        "status": "unchanged" if output == source and output_path == input_path else "normalized",
        "input": str(input_path),
        "output": str(output_path),
        "bytes_before": len(source),
        "bytes_after": len(output),
        "sha256": digest(output),
        "backup": str(backup_path) if output_path == input_path and backup and output != source else "",
    }
