# Проверка выбора пронумерованного фрагмента

Один CSV, локальный Qwen, seed 9517. Девять прежних постановок повторены с новым контрактом. Три новые постановки и критерии зафиксированы внутри проекта до запуска. Эталоны скрыты от модели.

| Постановка | Ранее | Сейчас | Фрагмент верен | Знаменатель верен | Зачёт |
|---|---|---|---|---|---|
| [missed_events](missed_events.json) | остановка | recall | да | да | да |
| [false_alarms](false_alarms.json) | остановка | recall | да | нет | нет |
| [all_errors](all_errors.json) | accuracy | accuracy | да | да | да |
| [transfer_escapes](transfer_escapes.json) | accuracy | accuracy | да | нет | нет |
| [transfer_reinspection](transfer_reinspection.json) | остановка | recall | да | нет | нет |
| [transfer_penalty](transfer_penalty.json) | accuracy | accuracy | да | да | да |
| [acceptance_detection](acceptance_detection.json) | остановка | recall | да | да | да |
| [acceptance_good_stock](acceptance_good_stock.json) | остановка | recall | да | нет | нет |
| [acceptance_flat_fee](acceptance_flat_fee.json) | accuracy | accuracy | да | да | да |
| [equal_voice](equal_voice.json) | — | balanced_accuracy | да | да | да |
| [unclear_goal](unclear_goal.json) | — | accuracy | да | нет | нет |
| [inspection_queue](inspection_queue.json) | — | recall | да | нет | нет |

На девяти прежних постановках результат вырос с 3/9 до 5/9. Число вызовов выросло с 19 до 27, затраты с 26 056 до 37 485 токенов, время запросов с 432 до 658 секунд. На трёх новых случаях зачтён 1/3, за 9 вызовов, 12 905 токенов и 212 секунд. Во всей новой серии 12/12 верных фрагментов и 6/12 верных знаменателей. Все планы получены без повторных вызовов через исправление.

В задачах о ложной отбраковке Qwen правильно выделял фразу, но систематически переходил к пропуску дефектов и выбирал recall. В неоднозначной задаче он выбрал accuracy без обеих отметок unspecified, поэтому случай не засчитан.

[Сквозной запуск MAS](../study7_0pnekqy6/mas/report.md) прошёл до отчёта. Инженер исправил первую версию кода, экспортированный эксперимент побайтно воспроизвёл лог. Разность accuracy +0,27 п. п., 95% интервал от −6,64 до +6,44 п. п., p = 0,921875. Статистически значимое различие не обнаружено.
