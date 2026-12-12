# Does the trial ETA reduce the mean absolute error of arrival time predictions compared to the current ETA, weighting each complete trip equally across all routes?

## Постановка

Фрагмент постановки — «Каждый рейс с полной парой прогнозов получает одинаковый вес, даже если на разных маршрутах было разное число рейсов.»

The objective specifies that each complete row (trip) receives equal weight, regardless of the number of trips per route, to calculate the overall mean absolute error.

Агрегация — равный вес полных пар. Парная единица статистического вывода — группа.
Итоговые MAE baseline и кандидата — 6.9514 и 8.9114 minutes.

Основная метрика — mae. Единица сравнения — route. Исходная модель — current_eta, кандидат — trial_eta.

None

- H0: mean weighted by complete pair count across eligible route groups of mae(trial_eta) minus mae(current_eta) = 0
- H1: mean weighted by complete pair count across eligible route groups of mae(trial_eta) minus mae(current_eta) != 0

## Данные и результат

Полных пар 175 из 177. Пропущено строк 2. Групп с определённой основной метрикой 9 из 9.

Средняя парная разность +1.96000 minutes, 95% bootstrap-интервал [-4.31395, 2.94315]. exact paired sign flip, p = 0.5, α = 0.05.

| Группа | Полных пар | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|
| Central 1 | 64 | 6.9844 | 9.9844 | +3.0000 |
| Central 2 | 80 | 7.0000 | 10.5000 | +3.5000 |
| Night x | 7 | 6.7857 | 2.2857 | -4.5000 |
| R 19 | 4 | 6.7500 | 3.7500 | -3.0000 |
| R/11 | 3 | 6.5000 | 3.0000 | -3.5000 |
| R02 | 2 | 6.2500 | 2.2500 | -4.0000 |
| R23 | 5 | 7.0000 | 2.0000 | -5.0000 |
| Ring-E | 6 | 6.8333 | 2.8333 | -4.0000 |
| М12 | 4 | 6.7500 | 2.2500 | -4.5000 |

Группы с необычной парной разностью по правилу IQR: Central 1, Central 2. Это описательная диагностика.

## Проверка устойчивости

Значение p относится к основной метрике и выбранной агрегации.

- mae/equal: средняя разность -2.44444; групп с определённой метрикой 9.

## Интерпретация

Парный тест не выявил статистически значимого различия по основной метрике.

Число парных групп ограничивает точность и переносимость оценки.

R02, полных пар 2. Baseline 6.2500, кандидат 2.2500, разность -4.0000 minutes.

Следующий эксперимент. Набрать новые размеченные наблюдения на площадке R02 и повторить парное сравнение с тем же критерием.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
