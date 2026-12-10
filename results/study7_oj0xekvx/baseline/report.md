# Our replacement seems better overall but the answer might depend on what we mean by better.

## Постановка

Fixed equal-class reference workflow.

Основная метрика — balanced_accuracy. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

Equal weight for both classes assumed.

- H0: mean across eligible facility_id groups of balanced_accuracy(trial_flag) minus balanced_accuracy(current_flag) = 0
- H1: mean across eligible facility_id groups of balanced_accuracy(trial_flag) minus balanced_accuracy(current_flag) != 0

## Данные и результат

Полных пар 287 из 294. Пропущено строк 7. Групп с определённой основной метрикой 7 из 7.

Средняя парная разность +0.04104 доли, 95% bootstrap-интервал [-0.15234, 0.15455]. exact paired sign flip, p = 0.75, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| Plant-1 | 12 | 2 | 0.9500 | 1.0000 | +0.0500 |
| Plant-2 | 16 | 3 | 1.0000 | 0.5000 | -0.5000 |
| Plant-3 | 20 | 3 | 0.8333 | 1.0000 | +0.1667 |
| Plant-4 | 31 | 5 | 0.7615 | 0.8654 | +0.1038 |
| Plant-5 | 44 | 7 | 0.7857 | 0.9189 | +0.1332 |
| Plant-6 | 69 | 10 | 0.7415 | 0.8992 | +0.1576 |
| Plant-7 | 95 | 14 | 0.6429 | 0.8188 | +0.1759 |

## Проверка устойчивости

- accuracy: средняя разность -0.04089; групп с определённой метрикой 7.
- false_positive_rate: средняя разность +0.06962; групп с определённой метрикой 7.

## Интерпретация

Mean paired change 0.0410 fraction.

Eligible groups: 7.

Следующий эксперимент. Check additional observations in Plant-2.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
