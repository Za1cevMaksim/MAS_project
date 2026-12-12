# Разбор трасс

## Пропуски нечитаемых страниц, seed 9517

У пары одинаковые входные таблица, описание, модель и seed. Рубрика находится вне промпта. Стадии сравниваются по записанным запросам и фактическим результатам.

| Конфигурация | Первичный критерий | Финальный критерий | Метрика и вес | Итог |
|---|---|---|---|---|
| [MAS с рецензентом](../results/defense_qwen_9517/9517/library_misses/mas_review/trace.json) | `two_true_classes_weighted_equally` | `events_missed_among_real_events` | recall / equal | зачёт |
| [Последовательная MAS](../results/defense_qwen_9517/9517/library_misses/mas/trace.json) | `two_true_classes_weighted_equally` | `two_true_classes_weighted_equally` | balanced_accuracy / equal | постановка (balanced_accuracy, equal) |

### MAS с рецензентом

Вызовов 7. Поля запроса инженера — brief, function_arguments_example, interface, plan.

- Поле `metric`. The plan selects 'balanced_accuracy', which is defined as 'two_true_classes_weighted_equally'. However, Passage 2 explicitly asks for the 'share of all confirmed unreadable pages... detected', which is the definition of recall (events_missed_among_real_events). Passage 3's instruction to 'average completeness... equally' refers to averaging the recall metric across collections, not averaging recall and specificity (balanced accuracy). The plan misinterprets 'completeness' as requiring a balanced metric, whereas the primary criterion is strictly recall.
- Поле `question`. The question asks if the trial flag captures a higher 'equally weighted average of true unreadable and readable pages'. This phrasing implies balanced accuracy. The researcher's criterion (Passage 2) is solely about detecting unreadable pages (recall). The 'readable' aspect is only relevant for the secondary check (Passage 3: 'excess checks'), not the primary metric.
- Поле `rationale`. The rationale claims the brief 'mandates equal weighting of both true classes'. This is incorrect. Passage 3 says 'average completeness... equally' (meaning unweighted mean of recall per collection). It does not mandate weighting the *classes* (positive vs negative) equally within the metric calculation, which is what balanced accuracy does.

Численный лог воспроизвёлся. [Отчёт запуска](../results/defense_qwen_9517/9517/library_misses/mas_review/report.md).

### Последовательная MAS

Вызовов 4. Поля запроса инженера — brief, function_arguments_example, interface, plan.

Численный лог воспроизвёлся. [Отчёт запуска](../results/defense_qwen_9517/9517/library_misses/mas/report.md).

## Механизм и результат

Последовательная MAS берёт решение методолога сразу. Полная MAS получает независимую проверку и при необходимости снова вызывает автора с замечаниями и заданным критерием.
В полной MAS критерий изменился с `two_true_classes_weighted_equally` на `events_missed_among_real_events`.
По рубрике у варианта «MAS с рецензентом» — зачёт, у варианта «Последовательная MAS» — постановка (balanced_accuracy, equal).

Главная фраза, которую указал рецензент — «Для каждой коллекции проверьте, какую долю всех подтверждённых нечитаемых страниц системы выявили.»

1. Оба методолога сначала распространили требование равного веса на классы. Получился показатель balanced accuracy. Исследователь просил полноту отдельно в каждой коллекции.
2. Рецензент выбрал подтверждённые нечитаемые страницы как знаменатель. После замечаний схема зафиксировала recall, и методолог пересобрал вопрос и план.
3. С исправлением в расчёт вошли 6 коллекций, полнота выросла на 49,92 п. п., p = 0,03125. Без рецензии получилась balanced accuracy по 5 коллекциям, p = 0,06250. Оба лога воспроизводятся, однако оценивают разные исследовательские эффекты.

Дополнительные вызовы принесли зачёт в этой паре. Разницу по всем восьми парам показывает отчёт.

## Повтор ошибки при другом seed

На полноте обнаружения, seed 9569, рецензент подтвердил balanced accuracy. В обосновании он правильно описал эту формулу как среднее полноты и специфичности, затем использовал усреднение по коллекциям как аргумент в пользу усреднения по классам. Программа посчитала выбранную метрику и воспроизвела её лог. Рубрика отклонила постановку. [Трасса повторного эпизода](../results/defense_qwen_9569/9569/library_misses/mas_review/trace.json).

## Стоимость отключения передачи плана

На задаче о полноте с seed 9517 обе версии в итоге получили зачёт. Без передачи brief и плана в первом ответе инженера получилась ошибка `computed scores disagree with the metric definition for group damaged reels`. Валидатор отклонил результат и отправил ошибку и код на повторную генерацию. С планом — 7 вызовов и 7160 токенов. После отключения — 8 вызовов и 7974 токенов. [С передачей плана](../results/defense_qwen_9517/9517/library_misses/mas_review/trace.json), [с сокращённым контрактом](../results/defense_qwen_9517/9517/library_misses/mas_review_no_handoff/trace.json).

## Лишняя переработка после рецензии

При равном весе маршрутов на seed 9517 рецензент подтвердил выбор MAE, веса и формулировку вопроса. Он вернул эти подтверждения в массиве `findings`. Оркестратор отреагировал на непустой массив дополнительным запросом методологу. Критерий оставался прежним. Из-за дополнительной попытки эпизод считается итоговым зачётом. Следующий вариант контракта может разрешать переработку только по замечанию с решением о пересмотре. [Трасса маршрутов](../results/defense_qwen_9517/9517/transport_routes/mas_review/trace.json).

## Самопроверка в Single

На полноте обнаружения, seed 9517, тот же агент при самопроверке подтвердил начальное решение о равном весе двух классов. Он воспроизвёл программу для balanced accuracy. Ошибка осталась в критерии, который попал в план. [Трасса Single](../results/defense_qwen_9517/9517/library_misses/single/trace.json).

## Исходы по задачам

### Seed 9517

- **Ложные перепроверки**. [Фиксированный workflow](../results/defense_qwen_9517/9517/library_reviews/baseline/trace.json) — постановка (balanced_accuracy, equal). [Сильный Single](../results/defense_qwen_9517/9517/library_reviews/single/trace.json) — зачёт. [Последовательная MAS](../results/defense_qwen_9517/9517/library_reviews/mas/trace.json) — зачёт. [MAS с рецензентом](../results/defense_qwen_9517/9517/library_reviews/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9517/9517/library_reviews/mas_review_no_handoff/trace.json) — зачёт.
- **Пропуски нечитаемых страниц**. [Фиксированный workflow](../results/defense_qwen_9517/9517/library_misses/baseline/trace.json) — постановка (balanced_accuracy, equal). [Сильный Single](../results/defense_qwen_9517/9517/library_misses/single/trace.json) — постановка (balanced_accuracy, equal). [Последовательная MAS](../results/defense_qwen_9517/9517/library_misses/mas/trace.json) — постановка (balanced_accuracy, equal). [MAS с рецензентом](../results/defense_qwen_9517/9517/library_misses/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9517/9517/library_misses/mas_review_no_handoff/trace.json) — зачёт.
- **MAE с равным весом маршрутов**. [Фиксированный workflow](../results/defense_qwen_9517/9517/transport_routes/baseline/trace.json) — зачёт. [Сильный Single](../results/defense_qwen_9517/9517/transport_routes/single/trace.json) — зачёт. [Последовательная MAS](../results/defense_qwen_9517/9517/transport_routes/mas/trace.json) — зачёт. [MAS с рецензентом](../results/defense_qwen_9517/9517/transport_routes/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9517/9517/transport_routes/mas_review_no_handoff/trace.json) — зачёт.
- **MAE с равным весом рейсов**. [Фиксированный workflow](../results/defense_qwen_9517/9517/transport_trips/baseline/trace.json) — постановка (mae, equal). [Сильный Single](../results/defense_qwen_9517/9517/transport_trips/single/trace.json) — зачёт. [Последовательная MAS](../results/defense_qwen_9517/9517/transport_trips/mas/trace.json) — зачёт. [MAS с рецензентом](../results/defense_qwen_9517/9517/transport_trips/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9517/9517/transport_trips/mas_review_no_handoff/trace.json) — зачёт.

### Seed 9569

- **Ложные перепроверки**. [Фиксированный workflow](../results/defense_qwen_9569/9569/library_reviews/baseline/trace.json) — постановка (balanced_accuracy, equal). [Сильный Single](../results/defense_qwen_9569/9569/library_reviews/single/trace.json) — зачёт. [Последовательная MAS](../results/defense_qwen_9569/9569/library_reviews/mas/trace.json) — зачёт. [MAS с рецензентом](../results/defense_qwen_9569/9569/library_reviews/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9569/9569/library_reviews/mas_review_no_handoff/trace.json) — зачёт.
- **Пропуски нечитаемых страниц**. [Фиксированный workflow](../results/defense_qwen_9569/9569/library_misses/baseline/trace.json) — постановка (balanced_accuracy, equal). [Сильный Single](../results/defense_qwen_9569/9569/library_misses/single/trace.json) — постановка (balanced_accuracy, equal). [Последовательная MAS](../results/defense_qwen_9569/9569/library_misses/mas/trace.json) — постановка (balanced_accuracy, equal). [MAS с рецензентом](../results/defense_qwen_9569/9569/library_misses/mas_review/trace.json) — постановка (balanced_accuracy, equal). [MAS без передачи плана](../results/defense_qwen_9569/9569/library_misses/mas_review_no_handoff/trace.json) — постановка (balanced_accuracy, equal).
- **MAE с равным весом маршрутов**. [Фиксированный workflow](../results/defense_qwen_9569/9569/transport_routes/baseline/trace.json) — зачёт. [Сильный Single](../results/defense_qwen_9569/9569/transport_routes/single/trace.json) — зачёт. [Последовательная MAS](../results/defense_qwen_9569/9569/transport_routes/mas/trace.json) — зачёт. [MAS с рецензентом](../results/defense_qwen_9569/9569/transport_routes/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9569/9569/transport_routes/mas_review_no_handoff/trace.json) — зачёт.
- **MAE с равным весом рейсов**. [Фиксированный workflow](../results/defense_qwen_9569/9569/transport_trips/baseline/trace.json) — постановка (mae, equal). [Сильный Single](../results/defense_qwen_9569/9569/transport_trips/single/trace.json) — зачёт. [Последовательная MAS](../results/defense_qwen_9569/9569/transport_trips/mas/trace.json) — зачёт. [MAS с рецензентом](../results/defense_qwen_9569/9569/transport_trips/mas_review/trace.json) — зачёт. [MAS без передачи плана](../results/defense_qwen_9569/9569/transport_trips/mas_review_no_handoff/trace.json) — зачёт.

