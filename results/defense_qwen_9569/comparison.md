# Сквозное сравнение на новых постановках

Модель `qwen/qwen3.8-27b`, seed 9569.
Четыре общие постановки. Вариант mas служит также абляцией проверки плана.
Параллельных эпизодов 1. Критерии зафиксированы внутри проекта до запуска. В запросах доступны только описание, данные по контракту и результаты предыдущих этапов.

| Вариант | Эпизоды | Метрика и агрегация, размеченные задачи | Воспроизведение, задачи с меткой | Технический итог | Рубрика сразу → итог | Вызовы | Токены | Секунды |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 4 | 1/4 | 4/4 | 4/4 | 1 → 1/4 | 0 | 0 | 0.5 |
| single | 4 | 3/4 | 4/4 | 4/4 | 1 → 3/4 | 24 | 22173 | 361.4 |
| mas | 4 | 3/4 | 4/4 | 4/4 | 2 → 3/4 | 17 | 15356 | 212.5 |
| mas_review | 4 | 3/4 | 4/4 | 4/4 | 0 → 3/4 | 25 | 23130 | 353.1 |
| mas_review_no_handoff | 4 | 3/4 | 4/4 | 4/4 | 0 → 3/4 | 25 | 23638 | 576.6 |

Технический итог для размеченного входа требует завершения, точного воспроизведения лога и правильной атрибуции формального вывода и выбранной пары. Рубрика дополнительно сверяет метрику, агрегацию, эффект и подходящие группы в пределах заданных эталонов. Для входа без разметки засчитывается обоснованная остановка. Первый успех считается без повторных вызовов для исправления. Токены и время включают все попытки.

| Seed | Задача | Вариант | Метрика | Вес групп | Статус | Рубрика |
|---:|---|---|---|---|---|---:|
| 9569 | library_reviews | [baseline](9569/library_reviews/baseline/trace.json) | balanced_accuracy | equal | completed | нет |
| 9569 | library_reviews | [single](9569/library_reviews/single/trace.json) | false_positive_rate | equal | completed | да |
| 9569 | library_reviews | [mas](9569/library_reviews/mas/trace.json) | false_positive_rate | equal | completed | да |
| 9569 | library_reviews | [mas_review](9569/library_reviews/mas_review/trace.json) | false_positive_rate | equal | completed | да |
| 9569 | library_reviews | [mas_review_no_handoff](9569/library_reviews/mas_review_no_handoff/trace.json) | false_positive_rate | equal | completed | да |
| 9569 | library_misses | [baseline](9569/library_misses/baseline/trace.json) | balanced_accuracy | equal | completed | нет |
| 9569 | library_misses | [single](9569/library_misses/single/trace.json) | balanced_accuracy | equal | completed | нет |
| 9569 | library_misses | [mas](9569/library_misses/mas/trace.json) | balanced_accuracy | equal | completed | нет |
| 9569 | library_misses | [mas_review](9569/library_misses/mas_review/trace.json) | balanced_accuracy | equal | completed | нет |
| 9569 | library_misses | [mas_review_no_handoff](9569/library_misses/mas_review_no_handoff/trace.json) | balanced_accuracy | equal | completed | нет |
| 9569 | transport_routes | [baseline](9569/transport_routes/baseline/trace.json) | mae | equal | completed | да |
| 9569 | transport_routes | [single](9569/transport_routes/single/trace.json) | mae | equal | completed | да |
| 9569 | transport_routes | [mas](9569/transport_routes/mas/trace.json) | mae | equal | completed | да |
| 9569 | transport_routes | [mas_review](9569/transport_routes/mas_review/trace.json) | mae | equal | completed | да |
| 9569 | transport_routes | [mas_review_no_handoff](9569/transport_routes/mas_review_no_handoff/trace.json) | mae | equal | completed | да |
| 9569 | transport_trips | [baseline](9569/transport_trips/baseline/trace.json) | mae | equal | completed | нет |
| 9569 | transport_trips | [single](9569/transport_trips/single/trace.json) | mae | by_rows | completed | да |
| 9569 | transport_trips | [mas](9569/transport_trips/mas/trace.json) | mae | by_rows | completed | да |
| 9569 | transport_trips | [mas_review](9569/transport_trips/mas_review/trace.json) | mae | by_rows | completed | да |
| 9569 | transport_trips | [mas_review_no_handoff](9569/transport_trips/mas_review_no_handoff/trace.json) | mae | by_rows | completed | да |
