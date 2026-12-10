# Does the candidate classifier (trial_flag) detect more true defects than the baseline classifier (current_flag) across the 7 facilities, and does this improvement come at the cost of increased false alarms?

## Постановка

The brief explicitly asks about detecting more true defects (sensitivity/recall) and whether there are more false alarms (specificity). The data is heavily imbalanced (57 positives vs. 230 negatives overall, and even more imbalanced within smaller plants like Plant-1 with 2 positives vs 10 negatives). Accuracy would be misleadingly high for both models due to the majority of negatives. Balanced Accuracy, which is the average of sensitivity (TPR) and specificity (TNR), directly addresses both parts of the question: it rewards higher true positive rates (detecting more defects) and penalizes higher false positive rates (more false alarms). It is a standard metric for comparing classifiers on imbalanced binary data where both error types are of interest.

Основная метрика — balanced_accuracy. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The brief asks 'Are there more false alarms?', which could be interpreted as an absolute count of false positives or a rate (false positive rate). Balanced Accuracy uses the rate (specificity), which is appropriate for comparison across groups of different sizes. However, if the primary concern is the absolute burden of false alarms on operations, the absolute count of false positives might be more relevant. The chosen metric prioritizes the rate-based comparison, which is standard for model performance evaluation, but acknowledges that absolute counts could be a secondary concern.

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

The measured effect is 0.13332344478667416 fraction. The 95% confidence interval [0.02131371066945296, 0.2505598308665299] does not contain zero, but the p-value of 0.09375 is greater than the alpha level of 0.05, and the test did not reject the null hypothesis. Therefore, the evidence is insufficient to conclude a statistically significant difference, and the direction of the effect is considered unclear in the context of the decision rule provided.

The analysis is limited by the non-rejection of the null hypothesis despite a confidence interval excluding zero, which may indicate low statistical power or high variability. Additionally, 7 rows were excluded due to missing trial_flag values, which could introduce bias if the missingness is not random. The group sizes are highly imbalanced, ranging from 12 to 95 samples, which may affect the robustness of the paired sign flip test.

Следующий эксперимент. Increase the sample size for Plant-1, which has the smallest group size (n=12) and the lowest balanced_accuracy score (0.75 for trial_flag vs 0.65 for current_flag), to improve statistical power and reduce the impact of small sample variability. This will help clarify whether the observed effect is consistent across all groups or driven by smaller, more variable samples.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
