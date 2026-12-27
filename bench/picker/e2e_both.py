"""bench/e2e.py with "MLP best pick" on or off, in a folder of its own: python bench/picker/e2e_both.py on|off FOLDERS"""
import sys
from pathlib import Path

if __name__ == "__main__":  # the helper processes import this file too, and must do nothing
    D = Path(__file__).resolve().parents[1]; how, n = sys.argv[1], sys.argv[2]; s = (D / "e2e.py").read_text(encoding="utf-8"); a, b = 'W = D / "data" / "e2e"', "app.make_db(); con = app.db(); why = []"; assert s.count(a) == s.count(b) == 1
    s = s.replace(a, f'W = D / "data" / "e2e-{how}"').replace(b, f'app.make_db(); app.save_settings({{**app.DEFAULTS, "mlp": {how == "on"}}}); con = app.db(); why = []'); sys.argv = ["e2e.py", n]
    exec(compile(s, str(D / "e2e.py"), "exec"), {"__name__": "__main__", "__file__": str(D / "e2e.py")})
