#!/usr/bin/env python3
"""Build the DAI supplementary code-and-data archive."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = "S1_OrchestrateBench_Code_and_Data"
DEFAULT_OUTPUT = ROOT / "dist" / f"{ARCHIVE_ROOT}.zip"
PACKAGE_DOCS = {
    "README.md": ROOT / "submission" / "dai" / "README.md",
    "CODE_AVAILABILITY.md": ROOT / "submission" / "dai" / "CODE_AVAILABILITY.md",
    "SUPPORTING_INFO_CAPTION.md": (
        ROOT / "submission" / "dai" / "SUPPORTING_INFO_CAPTION.md"
    ),
    "PROJECT_README.md": ROOT / "README.md",
}
INCLUDE_PATHS = [
    ROOT / "src",
    ROOT / "scripts",
    ROOT / "tests",
    ROOT / "examples",
    ROOT / "figures",
    ROOT / "data" / "measured",
    ROOT / "REPRODUCIBILITY.md",
    ROOT / "pyproject.toml",
    ROOT / "requirements.txt",
    ROOT / "CITATION.cff",
]
IGNORE_PATTERNS = shutil.ignore_patterns(
    "__pycache__",
    ".DS_Store",
    ".pytest_cache",
    "*.egg-info",
    "*.pyc",
    "*.pyo",
)
IGNORE_GLOBS = (
    "__pycache__",
    ".DS_Store",
    ".pytest_cache",
    "*.egg-info",
    "*.pyc",
    "*.pyo",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the DAI supplementary code-and-data zip archive."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output zip path (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def git_output(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def stage_path(src: Path, dst_root: Path) -> None:
    dst = dst_root / src.relative_to(ROOT)
    if src.is_dir():
        shutil.copytree(src, dst, ignore=IGNORE_PATTERNS)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def write_manifest(dst_root: Path) -> None:
    manifest_path = dst_root / "MANIFEST.txt"
    status = git_output("status", "--short")
    lines = [
        f"archive_root: {ARCHIVE_ROOT}",
        f"built_at: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"git_branch: {git_output('rev-parse', '--abbrev-ref', 'HEAD')}",
        f"git_commit: {git_output('rev-parse', 'HEAD')}",
        f"git_dirty: {'yes' if status else 'no'}",
        "included_paths:",
    ]
    lines.extend(f"  - {path.relative_to(ROOT)}" for path in INCLUDE_PATHS)
    lines.append("top_level_docs:")
    lines.extend(f"  - {name}" for name in PACKAGE_DOCS)
    if status:
        lines.append("git_status:")
        lines.extend(f"  {line}" for line in status.splitlines())
    lines.append("files:")
    for path in sorted(dst_root.rglob("*")):
        if path.is_file():
            lines.append(f"  {path.relative_to(dst_root).as_posix()}")
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def should_prune(path: Path) -> bool:
    return any(fnmatch(part, pattern) for part in path.parts for pattern in IGNORE_GLOBS)


def prune_staging_root(dst_root: Path) -> None:
    for path in sorted(dst_root.rglob("*"), reverse=True):
        if not should_prune(path.relative_to(dst_root)):
            continue
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
            continue
        path.unlink(missing_ok=True)


def build_archive(staging_root: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output_path, "w", compression=ZIP_DEFLATED) as zf:
        for path in sorted(staging_root.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(staging_root.parent))


def write_sha256(output_path: Path) -> None:
    digest = hashlib.sha256(output_path.read_bytes()).hexdigest()
    sha_path = output_path.with_suffix(output_path.suffix + ".sha256")
    sha_path.write_text(f"{digest}  {output_path.name}\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    output_path = args.output.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="dai_submission_", dir=output_path.parent) as tmpdir:
        staging_root = Path(tmpdir) / ARCHIVE_ROOT
        staging_root.mkdir(parents=True, exist_ok=True)

        for archive_name, src in PACKAGE_DOCS.items():
            shutil.copy2(src, staging_root / archive_name)

        for src in INCLUDE_PATHS:
            stage_path(src, staging_root)

        prune_staging_root(staging_root)
        write_manifest(staging_root)
        build_archive(staging_root, output_path)

    write_sha256(output_path)
    print(f"Wrote {output_path}")
    print(f"Wrote {output_path.with_suffix(output_path.suffix + '.sha256')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
