r"""Run every tests/test_*.py with the project venv; exit non-zero if any fails.
    .venv\Scripts\python.exe tests\run_all.py
"""
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
failed = []
for t in sorted(here.glob("test_*.py")):
    r = subprocess.run([sys.executable, str(t)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {t.name}: {last}")
    if r.returncode:
        failed.append(t.name)
        print(r.stdout[-1500:], r.stderr[-1500:])
print(f"{len(failed)} failed" if failed else "all tests passed")
sys.exit(1 if failed else 0)
