# Агент-экспериментатор

Система помогает исследователю сравнить действующую модель и кандидата по парным прогнозам. Из описания задачи и CSV или JSON с исходами она формулирует гипотезы, выбирает метрику, генерирует проверяемый код и готовит отчёт с эффектом, доверительным интервалом и статистическим выводом.

## Запуск

Нужны Linux, Python 3.11 или новее, Bash и GNU `/usr/bin/time`. Для вычислений достаточно стандартной библиотеки Python.

```bash
./run.sh defense-demo
```

Команда показывает постановку задачи, зафиксированное решение методолога и побайтно воспроизводит численный лог. [Пример входного CSV](benchmark/cross_domain/transport.csv), [постановка задачи](benchmark/cross_domain/transport_trips.json), [сценарий показа](docs/DEFENSE_DEMO.md).

Для нового исследования запустите в LM Studio сервер с поддержкой JSON Schema. По умолчанию используется `http://127.0.0.1:1234/v1`. При необходимости задайте другой адрес через `AGENT_EXPERIMENTER_BASE_URL` или флаг `--base-url`.

```bash
./run.sh study --variant mas_review --model qwen/qwen3.8-27b \
  --data benchmark/cross_domain/transport.csv \
  --brief benchmark/cross_domain/transport_trips.json
```

## Итоговый эксперимент

Фиксированный workflow, Single, последовательная MAS и MAS с рецензентом решали одни и те же четыре задачи на двух seed. Абляции отдельно проверяют рецензирование плана и передачу плана инженеру. Время и токены учитывают все попытки.

- [Отчёт и общая таблица](docs/DEFENSE_REPORT.md)
- [Разбор трасс](docs/DEFENSE_TRACE.md)
- [Прогоны на seed 9517](results/defense_qwen_9517/comparison.md) и [9569](results/defense_qwen_9569/comparison.md)
- [Таблица эпизодов](results/defense_episodes.csv) и [проверки безопасности](results/defense_security/checks.json)
- [Презентация к защите](presentation/output/agent_experimenter_13_dec.pptx)

```bash
./run.sh study-final --seed 9517 --seed 9569 --model qwen/qwen3.8-27b
```

Матрица нового прогона и настройки сохраняются в новой папке под `results/`. Для проверки сохранённой матрицы и пересчёта отчёта запустите `python3 scripts/build_defense_report.py`. Команда `./run.sh offline` выполняет тесты и воспроизводит демонстрацию без сервера.

Промпты и схемы лежат в модулях [постановки](src/agent_experimenter/objective.py), [оркестрации](src/agent_experimenter/open_study.py) и [анализа](src/agent_experimenter/study_analysis.py).

## Прогноз по месячному ряду

`./run.sh forecast-study --model qwen/qwen3.8-27b` выполняет исследование на исходной таблице оборота. Методолог выбирает ряд, прогнозы и метрику. Инженер генерирует функции прогнозирования по доступной на тот момент истории. Исполнитель проверяет ошибки, а аналитик формулирует вывод по парным регионам.

Встроенный [CSV](benchmark/aus_retail.csv) содержит месячный розничный оборот в миллионах AUD. [Описание данных tsibbledata](https://tsibbledata.tidyverts.org/reference/aus_retail.html).
