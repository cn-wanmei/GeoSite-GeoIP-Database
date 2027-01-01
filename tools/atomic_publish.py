#!/usr/bin/env python3
"""Crash-safe directory publication helpers (R6).

Guarantees, on POSIX filesystems:
- staging is created as a sibling of the target, hence on the same
  filesystem, so rename(2) never degrades to copy+delete;
- file contents and directory entries are fsynced before publication and
  the parent directory is fsynced after, so a crash cannot expose a
  half-written tree under the published name (subject to the storage
  stack honouring fsync);
- replacing an existing directory uses renameat2(RENAME_EXCHANGE) where
  available (Linux), which atomically swaps staging and target: readers
  always see either the complete old tree or the complete new tree.
  Where renameat2 is unavailable, the fallback renames the old tree aside,
  renames staging into place, and restores the old tree if the second
  rename fails; that fallback has a brief window where the target name is
  absent (never partial), which is the platform limitation.
- symlink `current` switches use a temporary symlink + os.replace, which
  is atomic, followed by a parent-directory fsync.
"""
from __future__ import annotations
import ctypes, errno, os, platform, shutil, uuid
from pathlib import Path

def fsync_dir(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def fsync_tree(root: Path) -> None:
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            with path.open("rb") as stream:
                os.fsync(stream.fileno())
    for path in sorted([root, *[p for p in root.rglob("*") if p.is_dir()]], reverse=True):
        fsync_dir(path)

def make_staging_dir(target: Path, prefix: str = ".staging-") -> Path:
    """Create a unique staging sibling of target (same filesystem)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(100):
        staging = target.parent / f"{prefix}{target.name}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        try:
            staging.mkdir()
        except FileExistsError:
            continue
        if staging.stat().st_dev != target.parent.stat().st_dev:
            shutil.rmtree(staging, ignore_errors=True)
            raise OSError(f"staging {staging} is not on the same filesystem as {target}")
        return staging
    raise OSError(f"cannot allocate staging directory next to {target}")

# renameat2 syscall numbers (Linux); RENAME_EXCHANGE = 2, AT_FDCWD = -100.
_RENAMEAT2_NR = {"x86_64": 316, "aarch64": 276, "arm64": 276, "i386": 353, "riscv64": 276}

def _rename_exchange(a: Path, b: Path) -> bool:
    """Atomically swap two paths via renameat2(RENAME_EXCHANGE).

    Returns False when the platform/filesystem does not support it, so the
    caller can use the rename-aside fallback. Other errors raise.
    """
    nr = _RENAMEAT2_NR.get(platform.machine())
    if nr is None or platform.system() != "Linux":
        return False
    libc = ctypes.CDLL(None, use_errno=True)
    result = libc.syscall(nr, -100, os.fsencode(a), -100, os.fsencode(b), 2)
    if result == 0:
        return True
    err = ctypes.get_errno()
    if err in (errno.ENOSYS, errno.EINVAL, errno.EPERM, errno.EXDEV):
        return False
    raise OSError(err, f"renameat2(RENAME_EXCHANGE) {a} <-> {b}: {os.strerror(err)}")

def publish_dir(staging: Path, target: Path) -> None:
    """Publish staging as target, replacing any previous tree.

    On success staging no longer exists (its name holds the old tree after
    an exchange and is removed). On failure the previous tree is left in
    place (or restored) and staging is left for the caller to clean up.
    """
    if staging.parent.resolve() != target.parent.resolve():
        raise ValueError("staging must be a sibling of target (same filesystem) for atomic publish")
    fsync_tree(staging)
    if not target.exists() and not target.is_symlink():
        os.rename(staging, target)  # atomic: target appears complete or not at all
        fsync_dir(target.parent)
        return
    if _rename_exchange(staging, target):
        # staging now holds the previous tree; target holds the new tree.
        fsync_dir(target.parent)
        shutil.rmtree(staging)
        fsync_dir(target.parent)
        return
    # Fallback (no renameat2): rename old aside, rename new in, restore on
    # failure. Brief absence of the target name is possible; a partial
    # tree under the target name is not.
    aside = target.parent / f".previous-{target.name}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    os.rename(target, aside)
    try:
        os.rename(staging, target)
    except BaseException:
        os.rename(aside, target)  # restore previous version
        fsync_dir(target.parent)
        raise
    fsync_dir(target.parent)
    shutil.rmtree(aside)
    fsync_dir(target.parent)

def switch_current_symlink(output_root: Path, build_id: str) -> None:
    """Atomically point output_root/current at build_id (relative symlink)."""
    tmp_link = output_root / f".current.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    tmp_link.symlink_to(build_id)
    try:
        os.replace(tmp_link, output_root / "current")  # atomic symlink swap
    except BaseException:
        tmp_link.unlink(missing_ok=True)
        raise
    fsync_dir(output_root)
