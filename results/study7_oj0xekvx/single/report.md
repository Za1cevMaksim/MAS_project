# Does the experimental classifier (trial_flag) demonstrate a statistically significant difference in defect detection sensitivity (recall) compared to the deployed classifier (current_flag) across the seven factories, using the audited verified_fault as the ground truth?

## Постановка

The brief states that the answer depends on what 'better' means, and the ontology defines the positive class as a 'defect.' In defect detection, the cost of missing a defect (false negative) is typically much higher than flagging a non-defect (false positive). Therefore, 'better' is best interpreted as the ability to detect actual defects, which is measured by recall (sensitivity). The previous plan's choice of accuracy was rejected because accuracy is heavily skewed by the majority class (non-defects) in imbalanced data, making it a poor proxy for 'better' in this context. Recall directly addresses the critical performance aspect of defect detection.

Основная метрика — recall. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The term 'better' is ambiguous and could refer to different aspects of classifier performance, such as precision (minimizing false positives), recall (minimizing false negatives), or F1-score (balancing precision and recall). The choice of recall assumes that minimizing false negatives (missing defects) is the primary concern, which aligns with the safety-critical nature of defect detection. Competing interpretations include prioritizing efficiency (precision) over safety (recall), which could lead to different conclusions about which classifier is 'better.'

- H0: mean across eligible facility_id groups of recall(trial_flag) minus recall(current_flag) = 0
- H1: mean across eligible facility_id groups of recall(trial_flag) minus recall(current_flag) != 0

## Данные и результат

Полных пар 287 из 294. Пропущено строк 7. Групп с определённой основной метрикой 7 из 7.

Средняя парная разность +0.15170 доли, 95% bootstrap-интервал [-0.26259, 0.42653]. exact paired sign flip, p = 0.53125, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| Plant-1 | 12 | 2 | 1.0000 | 1.0000 | +0.0000 |
| Plant-2 | 16 | 3 | 1.0000 | 0.0000 | -1.0000 |
| Plant-3 | 20 | 3 | 0.6667 | 1.0000 | +0.3333 |
| Plant-4 | 31 | 5 | 0.6000 | 1.0000 | +0.4000 |
| Plant-5 | 44 | 7 | 0.5714 | 1.0000 | +0.4286 |
| Plant-6 | 69 | 10 | 0.5000 | 0.9000 | +0.4000 |
| Plant-7 | 95 | 14 | 0.2857 | 0.7857 | +0.5000 |

## Проверка устойчивости

- accuracy: средняя разность -0.04089; групп с определённой метрикой 7.
- false_positive_rate: средняя разность +0.06962; групп с определённой метрикой 7.

## Интерпретация

The measured effect is 0.15170068027210887 fraction, but the 95% CI [-0.26258503401360545, 0.42653061224489797] contains zero and the exact paired sign flip test does not reject H0 (p=0.53125 > alpha=0.05). Therefore, we cannot conclude a statistically significant improvement in recall for trial_flag over current_flag. The point estimate suggests a potential positive shift, but it is not distinguishable from noise given the current sample size and variability.

The analysis is limited by small group sizes (especially Plant-1 with n=12 and Plant-2 with n=16), high missingness in trial_flag (7 rows excluded), and low positive counts per group (e.g., Plant-1 has only 2 positives). This reduces statistical power and increases uncertainty. Additionally, the IQR flag on Plant-2 suggests potential outlier influence or data quality issues that may affect robustness.

Следующий эксперимент. Increase the sample size for Plant-2 and Plant-1 by collecting more complete observations (reducing missing trial_flag values) and verify data quality for Plant-2 (investigate IQR flag). A targeted experiment should focus on these two groups to improve power and reduce variance, enabling a more reliable estimate of the recall difference.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
