import json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    b = Path(td) / "base.txt"
    c = Path(td) / "cand.txt"
    b.write_text("You are a helpful assistant. Return valid JSON.", encoding="utf-8")
    c.write_text("You are a concise assistant. Return valid JSON only.", encoding="utf-8")
    r1 = subprocess.run([sys.executable, str(ROOT / "prompt_diff.py"), "compare", str(b), str(c), "--must-contain", "JSON", "--max-token-increase-pct", "50"], capture_output=True, text=True)
    assert r1.returncode == 0, r1.stdout + r1.stderr
    d1 = json.loads(r1.stdout)
    assert d1["pass"] and d1["candidate_tokens"] > 0
    s = Path(td) / "suite.json"
    s.write_text(json.dumps({"cases": [{"name": "ok", "baseline": "hi", "candidate": "hello JSON", "must_contain": ["JSON"]}]}), encoding="utf-8")
    r2 = subprocess.run([sys.executable, str(ROOT / "prompt_diff.py"), "suite", str(s)], capture_output=True, text=True)
    assert r2.returncode == 0, r2.stdout + r2.stderr
    assert json.loads(r2.stdout)["passed"] == 1
print("prompt-diff smoke ok (2 tests)")
