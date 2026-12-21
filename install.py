"""Set up a project-local venv and check external dependencies. No global installs."""
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PY = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
CLI = ROOT / ".claude/skills/beat-story/engine/bs.py"


def main():
    if sys.version_info < (3, 10):
        sys.exit("Use Python 3.10+ / 请使用 Python 3.10 以上版本")
    if not PY.is_file():
        venv.create(ENV, with_pip=True)
    if not (ENV / "pyvenv.cfg").is_file():
        sys.exit("Not a virtual environment / 请检查项目 .venv")
    rc = subprocess.call([str(PY), "-m", "pip", "install", "-r", "requirements.txt"], cwd=ROOT)
    if rc:
        sys.exit("Dependency setup failed. Check pip and network access / 请检查 pip 与网络")
    return subprocess.call([str(PY), str(CLI), "doctor"], cwd=ROOT)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"Check Python, venv and write access / 请检查 Python、venv 及写权限。{e}")
