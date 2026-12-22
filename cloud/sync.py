"""Copy the radar from this laptop into the repo (code only; --data also copies what it has collected). No keys live in these folders."""
import shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
SKILL = Path.home() / ".claude" / "skills" / "anastube-scout"
skip = shutil.ignore_patterns("__pycache__", "heard", "ears.json")
shutil.copytree(SKILL / "scripts", R / "skill" / "scripts", dirs_exist_ok=True, ignore=skip)
(R / "radar").mkdir(exist_ok=True)
app = (R.parent / "radar" / "app.py").read_text(encoding="utf-8")
home = 'SKILL = Path.home() / ".claude" / "skills" / "anastube-scout"'
assert home in app
(R / "radar" / "app.py").write_text(app.replace(home, 'SKILL = Path(__file__).resolve().parent.parent / "skill"'), encoding="utf-8")
shutil.copy(R.parent / "radar" / "index.html", R / "radar" / "index.html")
if "--data" in sys.argv:
    shutil.copytree(SKILL / "data", R / "skill" / "data", dirs_exist_ok=True, ignore=skip)
