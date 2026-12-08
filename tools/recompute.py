"""recompute.py: порахувати метрики записаного звіту калібрування лише по кейсах набору.
  python3 tools/recompute.py reports/calibration-....json l09_labels
Моделі не викликає: бере вердикти зі звіту.
"""
import json, sys
from math import sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{k} з {n} = {p:.2f}, 95 % інтервал {c - h:.2f}–{c + h:.2f}, ±{h:.2f}"


report, name = sys.argv[1:3]
text = (ROOT / "sets" / f"{name}.jsonl").read_text(encoding="utf-8")
ids = {json.loads(l)["id"] for l in text.splitlines() if l.strip()}
data = json.loads(Path(report).read_text(encoding="utf-8"))
rows = [c for c in data["cases"] if c["id"] in ids]
missing = ids - {c["id"] for c in rows}
if not rows:
    sys.exit("у звіті немає жодного кейса з набору")
if missing:
    print(f"увага: у звіті немає {len(missing)} кейсів набору, рахую по {len(rows)}")

print(f'{data["judge_model"]}, {data["rubric_version"]}, набір {name}')
print("узгодженість:    ", wilson(sum(c["agree"] for c in rows), len(rows)))
for title, flag in (("очевидні", False), ("спірні", True)):
    group = [c for c in rows if c["disputed"] == flag]
    print(f"  {title:<15}", wilson(sum(c["agree"] for c in group), len(group)))
strict = sum(("FAIL" if "FAIL" in c["verdicts"] else "PASS") == c["label"] for c in rows)
print(f"суворе правило:   {strict} з {len(rows)}")
print(f'самоузгодженість: {sum(c["stable"] for c in rows)} з {len(rows)}')
print("розбіжні:        ", [c["id"] for c in rows if not c["agree"]])
print("нестабільні:     ", [c["id"] for c in rows if not c["stable"]])
