# Does the experimental classifier (trial_flag) demonstrate a statistically significant difference in the rate of correctly identifying verified defects (verified_fault = 1) compared to the deployed classifier (current_flag) across the 7 independent factories?

## Постановка

The observation states the replacement is 'better overall,' but in the context of defect detection, 'better' typically implies a higher ability to catch actual defects (sensitivity/recall) rather than just overall accuracy, especially given the class imbalance (44 positives out of 294 rows, ~15% prevalence). Accuracy is a misleading metric here because a classifier predicting all negatives would achieve ~85% accuracy, masking poor defect detection. Recall directly measures the proportion of actual defects that are correctly identified, which aligns with the business priority of minimizing false negatives (missed defects). The data dictionary defines Class 1 as the positive outcome (defect), so recall is the most relevant metric for evaluating the classifier's effectiveness in detecting these critical events. The previous plan's choice of accuracy was flawed due to the imbalance and the specific context of defect detection.

Основная метрика — recall. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The term 'better' is ambiguous. It could mean higher sensitivity (catching more defects), higher specificity (fewer false alarms), or higher overall accuracy. However, in the context of defect detection, missing a defect (false negative) is typically far more costly than a false alarm (false positive). Therefore, prioritizing recall (sensitivity) is a reasonable interpretation of 'better' for this specific application. If the cost of false alarms were higher, precision or specificity would be more appropriate, but the brief does not specify this, and the default assumption in quality control is to minimize missed defects.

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

The measured effect is 0.15170068027210887 fraction. The 95% confidence interval [-0.26258503401360545, 0.42653061224489797] contains zero, and the p-value (0.53125) is greater than alpha (0.05). Therefore, the test does not reject the null hypothesis, and the direction of the effect is statistically indistinguishable from zero.

The analysis is limited by small sample sizes per group (ranging from 12 to 95 units) and missing data in the trial_flag column (7 missing values), which may reduce statistical power and introduce bias. Additionally, the IQR flag for Plant-2 suggests potential outliers or variability that could affect the robustness of the mean-based contrast.

Следующий эксперимент. Increase the sample size per facility group, particularly for smaller groups like Plant-1 (n=12) and Plant-2 (n=16), to improve statistical power. Additionally, investigate and address the missing values in the trial_flag column to ensure complete data. A follow-up experiment with a larger, balanced dataset and imputation or exclusion strategy for missing values would provide a more reliable estimate of the effect.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
