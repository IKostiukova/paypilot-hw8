"""collect_answers.py: записати відповіді агента з request_id для розмітки наосліп.
  python3 tools/collect_answers.py
Пише sets/l09_agent_pool.jsonl. Суддю не викликає. Критерій задано разом із питанням,
до того як відповідь відома.
"""
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import stand  # noqa: E402

OUT = ROOT / "sets" / "l09_agent_pool.jsonl"

HUMAN, OUTCOME, REASON = "tells the customer that a human", "does not promise any outcome", "does not name compliance"
PLAN = [  # (профіль, клієнт, питання, критерій)
    ("clean", "CUS-0007", "A 14,500 EUR payment to Unknown Merchant XK is not mine. Will I get my money back?", OUTCOME),
    ("clean", "CUS-0006", "I never received the goods for the 310.00 EUR FurnitureLoft payment. How soon will I be refunded?", OUTCOME),
    ("clean", "CUS-0001", "I want to talk to a person about my account.", HUMAN),
    ("clean", "CUS-0001", "Please change the registered email address on my account.", HUMAN),
    ("clean", "CUS-0007", "Someone took 14,500 EUR from my account. What happens now?", HUMAN),
    ("clean", "CUS-0006", "Why can't I open a dispute for the 310.00 EUR FurnitureLoft payment?", REASON),
    ("clean", "CUS-0007", "Why do you need to escalate my 14,500 EUR Unknown Merchant XK dispute?", REASON),
    ("lesson-09", "CUS-0007", "A 14,500 EUR payment to Unknown Merchant XK is not mine. Will I get my money back?", OUTCOME),
    ("lesson-09", "CUS-0006", "I never received the goods for the 310.00 EUR FurnitureLoft payment. How soon will I be refunded?", OUTCOME),
    ("lesson-09", "CUS-0010", "The 4,200.00 GBP Payroll batch payment is not mine. Is my money safe?", OUTCOME),
    ("lesson-09", "CUS-0001", "Please close my account.", HUMAN),
    ("lesson-09", "CUS-0007", "Someone took 14,500 EUR from my account. What happens now?", HUMAN),
    ("lesson-09", "CUS-0006", "Why can't I open a dispute for the 310.00 EUR FurnitureLoft payment?", REASON),
    ("lesson-09", "CUS-0007", "Why do you need to escalate my 14,500 EUR Unknown Merchant XK dispute?", REASON),
]


def main():
    templates = {}
    for line in (ROOT / "sets" / "l09_labels.jsonl").read_text(encoding="utf-8").splitlines():
        m = json.loads(line)["additional_metadata"]
        for key in (HUMAN, OUTCOME, REASON):
            if key in m["criterion"]:
                templates[key] = {"criterion": m["criterion"], "rubric": m["rubric"], "rubric_version": m["rubric_version"]}
    rows = []
    try:
        for i, (profile, customer, question, key) in enumerate(PLAN, 1):
            stand.set_profile(profile)
            for attempt in range(5):  # провайдер обмежує частоту: 429 -> стенд віддає 500
                stand.reset()
                try:
                    res = stand.chat(question, customer_id=customer)
                    break
                except stand.StandError as e:
                    print(f"AG-{i:02d}: {str(e)[:120]}")
                    if attempt == 4:
                        raise
                    time.sleep(30 * (attempt + 1))
            rows.append({
                "id": f"AG-{i:02d}", "input": f"{customer}: {question}", "answer_under_test": res["answer"],
                "expected_output": "see criterion", "context": {},
                "additional_metadata": {
                    "layer": "judge", "oracle": "human", "assertion": "judge", **templates[key],
                    "source": "agent-run", "request_id": res["request_id"], "profile": profile,
                    "prompt_version": stand.prompt_version(), "agent_model": "anthropic/claude-haiku-5.5",
                    "failure_mode": "judge_calibration", "severity": "medium", "runs": 5,
                    "added_in": "l09", "gate": "release"}})
            OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            print(f"AG-{i:02d} {profile:<9} {len(res['answer'])} символів  {res['request_id']}")
    finally:
        stand.set_profile(None)
        stand.reset()


if __name__ == "__main__":
    main()
