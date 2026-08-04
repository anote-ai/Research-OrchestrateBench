from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = "S1_OrchestrateBench_Code_and_Data/"


def test_build_dai_submission_zip_contains_expected_files(tmp_path: Path) -> None:
    output = tmp_path / "S1_OrchestrateBench_Code_and_Data.zip"
    result = subprocess.run(
        [sys.executable, "scripts/build_dai_submission_zip.py", "--output", str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert output.exists()
    assert output.with_suffix(".zip.sha256").exists()

    with ZipFile(output) as zf:
        names = set(zf.namelist())

    expected = {
        ARCHIVE_ROOT + "README.md",
        ARCHIVE_ROOT + "PROJECT_README.md",
        ARCHIVE_ROOT + "CODE_AVAILABILITY.md",
        ARCHIVE_ROOT + "SUPPORTING_INFO_CAPTION.md",
        ARCHIVE_ROOT + "REPRODUCIBILITY.md",
        ARCHIVE_ROOT + "pyproject.toml",
        ARCHIVE_ROOT + "requirements.txt",
        ARCHIVE_ROOT + "CITATION.cff",
        ARCHIVE_ROOT + "src/orchestratebench/__init__.py",
        ARCHIVE_ROOT + "scripts/build_dai_submission_zip.py",
        ARCHIVE_ROOT + "tests/test_script_wrappers.py",
        ARCHIVE_ROOT + "tests/test_dai_submission_zip.py",
        ARCHIVE_ROOT + "data/measured/README.md",
        ARCHIVE_ROOT + "figures/exp1_routing_ladder.png",
        ARCHIVE_ROOT + "examples/exp2_measured_template.csv",
        ARCHIVE_ROOT + "MANIFEST.txt",
    }
    assert expected <= names
    assert ARCHIVE_ROOT + "src/orchestratebench.egg-info/PKG-INFO" not in names
    assert ARCHIVE_ROOT + "paper/main.tex" not in names
    assert ARCHIVE_ROOT + "output/quicklook/orchestrabench-visual-study-guide.html.png" not in names
