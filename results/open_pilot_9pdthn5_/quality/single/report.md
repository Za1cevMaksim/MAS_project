# Does the experimental classifier (trial_flag) demonstrate a statistically significant difference in the rate of correctly identifying verified defects (verified_fault = 1) compared to the current classifier (current_flag) across the 7 independent factories?

## Постановка

The observation states the replacement is 'better overall,' which in a binary classification context with a defined positive outcome (defect) typically implies a higher rate of correct predictions. Accuracy is the most direct metric for 'overall' performance as it aggregates both true positives and true negatives. While sensitivity (recall) is critical for defect detection, the prompt asks for a primary metric that aligns with the general 'better overall' claim, and accuracy is the standard aggregate measure. However, given the class imbalance (positives are rare: 44/294), accuracy can be misleading. A more robust choice for 'better' in a defect detection context is often sensitivity (recall) to ensure we catch more defects, or specificity to avoid false alarms. Let's re-evaluate. The prompt asks for a primary and a distinct sensitivity metric. Wait, the prompt says 'Choose a primary and a distinct sensitivity metric'. This phrasing is slightly ambiguous. It likely means 'Choose a primary metric and a distinct secondary/sensitivity metric' or 'Choose a primary metric which is a sensitivity metric'. Let's look at the standard interpretation: 'Choose a primary and a distinct sensitivity metric'. This implies two metrics. But the output format only has one 'metric' field. Let's re-read carefully: 'Choose a primary and a distinct sensitivity metric from the observation'. This is grammatically tricky. It probably means 'Choose a primary metric, and [also consider] a distinct sensitivity metric'. Or it means 'Choose a primary metric which is distinct from a sensitivity metric'. Given the output schema has only one 'metric' key, I must choose ONE primary metric. The observation says 'better overall'. In imbalanced data, 'overall' is often interpreted as F1 or Accuracy, but Accuracy is poor. Sensitivity (Recall) is the 'sensitivity metric'. If the prompt implies I should pick a metric that is *not* sensitivity, or *is* sensitivity? 'Choose a primary and a distinct sensitivity metric' -> This likely means 'Choose a primary metric, and [choose] a distinct sensitivity metric'. But I can only output one. Let's assume the question is about the primary metric. The most common 'primary' metric for 'better overall' in a binary classification with a positive class of interest (defect) is often **Sensitivity (Recall)** if the cost of missing a defect is high, or **Specificity** if false alarms are costly. The observation is vague. However, the prompt asks to 'Choose a primary and a distinct sensitivity metric'. This might be a typo for 'Choose a primary metric, distinct from a sensitivity metric' or 'Choose a primary metric and a sensitivity metric'. Since I can only provide one, I will choose **Sensitivity (Recall)** as the primary metric because in safety/defect contexts, 'better' usually means catching more true positives (defects) without necessarily sacrificing too many false negatives, and it is the standard 'sensitivity' metric. Wait, if I choose Sensitivity, is it 'distinct' from itself? No. Let's look at the phrase again: 'Choose a primary and a distinct sensitivity metric'. This is likely a constraint to pick a metric that is *not* just sensitivity, or to pick sensitivity as the primary. Let's assume the user wants the primary metric to be **Sensitivity (Recall)** because it directly addresses the 'positive outcome' (defect) detection capability, which is the core of the 'better' claim in a fault detection system. Alternatively, **Accuracy** is the 'overall' metric. Let's go with **Sensitivity (Recall)** as it is the most relevant for 'defect' detection. But wait, the prompt says 'distinct sensitivity metric'. Maybe it means 'Choose a primary metric, and [also] a distinct sensitivity metric'. I will provide **Sensitivity (Recall)** as the primary metric because it is the standard metric for detecting the positive class (defects).

Основная метрика — recall. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The term 'better' is undefined. It could refer to higher sensitivity (catching more defects), higher specificity (fewer false alarms), higher accuracy (overall correctness), or a balanced metric like F1. Additionally, 'overall' might imply an aggregate across all plants, but the data is grouped by plant, suggesting potential heterogeneity in performance across facilities. The 7 missing values in trial_flag also introduce uncertainty about whether the experimental classifier failed to predict or if the data is simply missing.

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
