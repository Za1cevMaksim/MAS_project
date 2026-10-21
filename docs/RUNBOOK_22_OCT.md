# Runbook перед показом 22 октября

Все команды выполняются из `/home/maksim/Документы/lab2/agent_experimenter`. Запросы к LM Studio идут последовательно.

## 1. Самый короткий путь

```bash
./run.sh offline
./run.sh smoke
./run.sh pilot
```

Или одной командой после освобождения LM Studio:

```bash
./run.sh all
```

Без аргумента `./run.sh` выполняет только безопасную offline-проверку.

## 2. Offline-проверка

```bash
./run.sh offline
```

Ожидается:

- 13 unit-тестов со статусом `OK`;
- 27 строк `DONE`: 9 задач × 3 варианта;
- `results/demo_v3/runs.jsonl`, `summary.csv`, `REPORT.md`;
- `protocol_version = 3.0`;
- ненулевые `runner_runtime_s` и `runner_peak_memory_bytes`.

Demo проверяет инфраструктуру. Его 100% результат не измеряет качество LLM.

## 3. Smoke test LM Studio

Загрузите модель в LM Studio и включите OpenAI-compatible server, затем:

```bash
./run.sh smoke
```

Smoke запускает `independent_positive` для baseline, single и MAS. Проверьте новую папку `results/lmstudio_smoke_v3_<timestamp>`:

- ровно 3 записи в `runs.jsonl`;
- `runner_error` отсутствует;
- у single и MAS `total_tokens > 0`;
- `methodology_quality_score` больше нуля;
- `experiment_log` содержит bootstrap CI, sensitivity result и внешние runner-метрики.

Если smoke не прошёл, полный pilot не запускайте.

## 4. Полный pilot

```bash
./run.sh pilot
```

По умолчанию выполняется:

- 9 задач;
- 5 повторов с seed `20261022`–`20261026`;
- 3 варианта;
- всего 135 записей в JSONL.

Без ремонтов это 225 LLM-вызовов: 90 для single и 135 для MAS. Baseline модель не вызывает. Продолжительность зависит от локальной модели, поэтому для пробного сокращённого запуска можно использовать:

```bash
REPEATS=2 ./run.sh pilot
```

Результаты сохраняются в новой папке `results/lmstudio_pilot_v3_<timestamp>` и не перезаписывают предыдущие серии.

## 5. Настройки

```bash
REPEATS=5 \
SEED_BASE=20261022 \
MAX_TOKENS=3000 \
AGENT_EXPERIMENTER_MODEL=google/gemma-4-12b-qat \
AGENT_EXPERIMENTER_BASE_URL=http://127.0.0.1:1234/v1 \
./run.sh pilot
```

Проверить настройки без вызова модели:

```bash
DRY_RUN=1 ./run.sh pilot
```

Задать конкретную папку:

```bash
AGENT_EXPERIMENTER_OUTPUT=results/my_pilot ./run.sh pilot
```

## 6. Что показывать

- `summary.csv`: success rate, 95% CI, methodology quality, время, память и токены;
- `REPORT.md`: сравнение, устойчивость по задачам и конкретные провалы;
- `runs.jsonl`: доказательство сохранения всех попыток и seed;
- baseline называть детерминированным референсом;
- архитектурный вывод делать по `single` против `mas`, а не по baseline против агентов.

Для презентации сначала завершите реальный v3 pilot. Затем используйте его timestamp-папку как источник фактических чисел; старую v1-презентацию не выдавайте за результат v3.
