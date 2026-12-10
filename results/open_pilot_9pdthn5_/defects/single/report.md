# Does the candidate classifier (trial_flag) detect more true defects than the baseline classifier (current_flag) across the 7 facilities, and does this improvement come at the cost of increased false alarms?

## Постановка

The brief explicitly asks about detecting more true defects (sensitivity/recall) and whether there are more false alarms (specificity). The data is highly imbalanced (57 positives vs. 230 negatives overall, and even more imbalanced within small facilities like Plant-1 with 2 positives). Accuracy would be misleading. Balanced Accuracy (the average of sensitivity and specificity) is a distinct, single metric that fairly evaluates performance on both the positive (defect) and negative (no defect) classes, directly addressing the trade-off between missed defects and false alarms in an imbalanced setting.

Основная метрика — balanced_accuracy. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The brief asks 'Are there more false alarms?', which could be interpreted as an absolute count of false positives or a rate (false positive rate). Using balanced accuracy assumes that the relative importance of a missed defect (false negative) and a false alarm (false positive) is equal. If the cost of a false alarm is significantly higher or lower than a missed defect, a different metric (like F1-score or a cost-sensitive metric) would be more appropriate. Additionally, 'small facilities' is not quantitatively defined; the analysis treats all 7 facilities equally, but a stratified analysis by facility size might reveal different patterns.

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

- recall: средняя разность +0.32585; групп с определённой метрикой 7.
- false_positive_rate: средняя разность +0.05920; групп с определённой метрикой 7.

## Интерпретация

The measured effect is 0.13332344478667416 fraction. The exact paired sign flip test did not reject the null hypothesis (p=0.09375 > alpha=0.05), so the evidence is insufficient to claim a statistically significant difference, despite the 95% CI excluding zero. The positive point estimate suggests the trial flag may improve balanced accuracy, but the result is not statistically robust at the 0.05 level. Sensitivity improved by 0.3258503401360544 fraction while the false positive rate increased by 0.05920345056270613 fraction, indicating a trade-off favoring recall. Missingness in trial_flag (7 rows) and highly imbalanced group sizes (Plant-1 n=12 vs Plant-7 n=95) limit generalizability and statistical power, particularly for smaller plants.

The study suffers from low statistical power due to small sample sizes in several groups (e.g., Plant-1 with only 12 samples) and missing data in the trial_flag column (7 incomplete pairs excluded). The high imbalance in group sizes (ranging from 12 to 95) and the non-rejection of the null hypothesis despite a positive effect size suggest that the current sample is insufficient to detect a true effect with high confidence. Additionally, the increase in false positive rate alongside improved sensitivity indicates a potential trade-off that may not be desirable in all operational contexts.

Следующий эксперимент. Increase the sample size for smaller groups (e.g., Plant-1, Plant-2) to improve statistical power and reduce the impact of missing data. Specifically, collect at least 50 additional samples for Plant-1 and Plant-2 to ensure adequate representation and reduce variance in the balanced accuracy estimates. This will help determine whether the observed improvement in sensitivity is consistent across all plants or driven by larger groups.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
