# Our candidate may detect more true defects, particularly at small facilities. Are there more false alarms?

## Постановка

Fixed equal-class reference workflow.

Основная метрика — balanced_accuracy. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

Equal weight for both classes assumed.

- H0: mean across eligible facility_id groups of balanced_accuracy(trial_flag) minus balanced_accuracy(current_flag) = 0
- H1: mean across eligible facility_id groups of balanced_accuracy(trial_flag) minus balanced_accuracy(current_flag) != 0

## Данные и результат

Полных пар 287 из 294. Пропущено строк 7. Групп с определённой основной метрикой 7 из 7.

Средняя парная разность +0.13332 доли, 95% bootstrap-интервал [0.02131, 0.25056]. exact paired sign flip, p = 0.09375, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| Plant-1 | 12 | 2 | 0.7500 | 0.6500 | -0.1000 |
| Plant-2 | 16 | 3 | 0.6282 | 0.9615 | +0.3333 |
| Plant-3 | 20 | 3 | 1.0000 | 0.9706 | -0.0294 |
| Plant-4 | 31 | 5 | 0.8000 | 0.8615 | +0.0615 |
| Plant-5 | 44 | 7 | 0.7452 | 0.8880 | +0.1429 |
| Plant-6 | 69 | 10 | 0.6331 | 0.9746 | +0.3415 |
| Plant-7 | 95 | 14 | 0.6724 | 0.8558 | +0.1834 |

## Проверка устойчивости

- accuracy: средняя разность +0.00272; групп с определённой метрикой 7.
- false_positive_rate: средняя разность +0.05920; групп с определённой метрикой 7.

## Интерпретация

Mean paired change 0.1333 fraction.

Eligible groups: 7.

Следующий эксперимент. Check additional observations in Plant-1.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
