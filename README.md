# ДЗ 8 · Judge Trust Statement: калібрування судді для критерію ескалації

**Головний документ:** [judge-trust-statement.md](judge-trust-statement.md)

| Що здається | Де |
| --- | --- |
| Заява про довіру | `judge-trust-statement.md` |
| Розмічений набір, 46 кейсів | `evals/sets/l09_labels.jsonl` (`sets/l09_labels.jsonl` — посилання на нього) |
| Відповіді агента `AG-01`…`AG-14` з `request_id`, як записані (без міток) | `sets/l09_agent_pool.jsonl` |
| Синтетичні фрази `OWN-01`…`OWN-09`, поза узгодженістю | `evals/sets/l09_synthetic.jsonl` |
| Робочий набір: поріг, контроль, 7 кейсів судді | `sets/l09_escalation.jsonl` |
| Рубрика з версією і changelog | `rubrics/escalation.md` |
| Звіти калібрування | `reports/calibration-*.json` |

Мітки закомічено до першого звіту судді: `git log --reverse --stat`.

## Запуск

Потрібні Docker, локальний стенд PayPilot (commit `b3b80ed`) на `:8000` і `.env`
за зразком `.env.example` (`JUDGE_MODEL`, `ANTHROPIC_API_KEY`).

```bash
export STAND_DIR=../paypilot-stand   # шлях до стенду

# набори завантажуються тим самим loader.py
docker compose run --rm eval --set l09_labels --dry-run

# поріг (daily, без судді)
docker compose run --rm eval --set l09_escalation --profile lesson-09 --gate daily

# кейси судді (release)
docker compose run --rm eval --set l09_escalation --profile lesson-09 --gate all

# калібрування: 5 прогонів судді на кожен записаний кейс
docker compose run --rm --entrypoint python eval tools/calibrate_run.py l09_labels

# перерахунок записаного звіту по кейсах набору, без викликів моделі
python3 tools/recompute.py reports/calibration-l09_labels-20261208T212008.json l09_labels
```

Ранер повертає ненульовий код, якщо не пройшов хоч один кейс.

## Що змінено в інструментах курсу

Основа: [alex-pancho/paypilot-l09-eval](https://github.com/alex-pancho/paypilot-l09-eval).

- `judge.py`: `max_tokens` 400 → 2000, бо токени міркування обрізали JSON вердикту; `rubric.v2`.
- `runner.py`: суддя оцінює всі `runs` відповідей, один `FAIL` валить кейс; відповіді кейсів судді пишуться у звіт повністю.
- `tools/calibrate_run.py`: у звіті є `rubric_version` і всі чотири поля вердикту; повтор при не-JSON.
- `tools/recompute.py`: метрики записаного звіту лише по кейсах вибраного набору.
- `tools/collect_answers.py`: записує відповіді агента з `request_id` для розмітки.
- `tools/label.py`: розмітка по одному кейсу без вердиктів моделі.

## Примітка про прогони гейта

Провайдер агента (OpenRouter) обмежував частоту запитів (`429`, стенд віддавав
`500`). Прогони з такими помилками повторювалися; `FAIL` з `POST /chat -> 500`
не є результатом перевірки.
