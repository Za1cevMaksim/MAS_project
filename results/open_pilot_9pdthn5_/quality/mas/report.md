# Does the experimental classifier (trial_flag) demonstrate a statistically significant difference in the rate of correctly identifying verified defects (verified_fault = 1) compared to the deployed classifier (current_flag) across the 7 independent factories?

## Постановка

The observation states the replacement is 'better overall,' which implies a holistic performance measure rather than a specific error type. Accuracy is the most direct interpretation of 'overall' performance for a binary classification task where both false positives and false negatives are relevant to the definition of a 'defect.' It captures the proportion of all predictions (both positive and negative) that match the audited truth. While precision or recall might be more specific to the cost of missing a defect vs. flagging a good one, 'overall' suggests a balanced view, making accuracy the primary candidate. The data dictionary defines Class 1 as the positive outcome (defect), so accuracy measures how well the model aligns with this ground truth across all instances.

Основная метрика — accuracy. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The term 'better' is ambiguous. It could mean higher sensitivity (catching more defects), higher specificity (fewer false alarms), or higher overall accuracy. The choice of accuracy assumes that both types of errors (missing a defect and falsely flagging a good item) are equally undesirable or that the user wants a single summary statistic. If the cost of missing a defect is much higher, sensitivity would be the appropriate metric. If the cost of false alarms is higher, specificity or precision would be better. The brief does not specify the relative costs, so accuracy is a reasonable default for 'overall' but may not reflect the true business priority.

- H0: mean across eligible facility_id groups of accuracy(trial_flag) minus accuracy(current_flag) = 0
- H1: mean across eligible facility_id groups of accuracy(trial_flag) minus accuracy(current_flag) != 0

## Данные и результат

Полных пар 287 из 294. Пропущено строк 7. Групп с определённой основной метрикой 7 из 7.

Средняя парная разность -0.04089 доли, 95% bootstrap-интервал [-0.10414, 0.01877]. exact paired sign flip, p = 0.28125, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| Plant-1 | 12 | 2 | 0.9167 | 1.0000 | +0.0833 |
| Plant-2 | 16 | 3 | 1.0000 | 0.8125 | -0.1875 |
| Plant-3 | 20 | 3 | 0.9500 | 1.0000 | +0.0500 |
| Plant-4 | 31 | 5 | 0.8710 | 0.7742 | -0.0968 |
| Plant-5 | 44 | 7 | 0.9318 | 0.8636 | -0.0682 |
| Plant-6 | 69 | 10 | 0.9130 | 0.8986 | -0.0145 |
| Plant-7 | 95 | 14 | 0.8947 | 0.8421 | -0.0526 |

## Проверка устойчивости

- recall: средняя разность +0.15170; групп с определённой метрикой 7.
- false_positive_rate: средняя разность +0.06962; групп с определённой метрикой 7.

## Интерпретация

The exact paired sign flip test did not reject the null hypothesis (p=0.28125 > alpha=0.05), and the 95% confidence interval [-0.1041, 0.0188] contains zero. The point estimate of -0.0409 fraction indicates a slight decrease in accuracy for the trial flag compared to the current flag, but this effect is not statistically significant. The sensitivity analysis shows a positive effect on recall (+0.1517 fraction) and a positive effect on false positive rate (+0.0696 fraction), suggesting the trial flag may be more sensitive but also more prone to false alarms. However, the overall accuracy metric does not show a significant improvement. The missingness in trial_flag (7 rows) and the varying group sizes (12 to 95) introduce potential biases, but the complete pairs (287) are sufficient for the test. The lack of significant effect in accuracy, combined with the increased false positive rate, suggests that the trial flag may not be a clear improvement over the current flag.

The test did not reject the null hypothesis, and the confidence interval includes zero, indicating insufficient evidence to conclude a difference in accuracy. The positive effect on false positive rate suggests potential trade-offs in sensitivity and specificity that are not captured by the overall accuracy metric. The missing data in trial_flag (7 rows) and the unequal group sizes may affect the generalizability of the results.

Следующий эксперимент. Conduct a stratified analysis by facility_id to examine the effect of the trial flag on accuracy, recall, and false positive rate within each plant. This will help identify if certain plants benefit more from the trial flag and if the overall non-significant result is driven by heterogeneity across plants. Additionally, investigate the 7 missing trial_flag values to determine if they are missing at random or if there is a systematic pattern that could bias the results. A follow-up experiment with a larger sample size or a more powerful test (e.g., permutation test) could also be considered to increase the statistical power to detect smaller effects.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
