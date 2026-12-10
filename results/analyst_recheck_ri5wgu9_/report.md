# Does the seasonal warning rule detect a greater fraction of actual month-on-month downturns than the recent-movement rule, and how does this change in detection compare with the change in false alarms?

## Постановка

The brief explicitly asks to compare the fraction of actual downturns caught (true positive rate) against the change in false alarms (false positive rate). Accuracy is the standard metric that balances both correct detections (TP+TN) and incorrect predictions (FP+FN), providing a single summary measure of overall predictive performance that reflects the trade-off between sensitivity and specificity requested in the observation.

Основная метрика — balanced_accuracy. Единица сравнения — region. Исходная модель — recent_signal, кандидат — seasonal_signal.

The brief asks for a comparison of detection (sensitivity) and false alarms (specificity/PPV), but accuracy conflates these two distinct aspects. A rule could have high accuracy by correctly predicting the majority class (no decline) while having poor sensitivity for the minority class (decline). The brief specifically highlights 'catching a greater fraction of actual downturns' (sensitivity) and 'false alarms' (false positive rate), which are not directly captured by accuracy alone. Additionally, the data is clustered by region and time, violating the independence assumption required for standard accuracy calculations without adjustment.

- H0: mean across eligible region groups of balanced_accuracy(seasonal_signal) minus balanced_accuracy(recent_signal) = 0
- H1: mean across eligible region groups of balanced_accuracy(seasonal_signal) minus balanced_accuracy(recent_signal) != 0

## Данные и результат

Полных пар 288 из 288. Пропущено строк 0. Групп с определённой основной метрикой 8 из 8.

Средняя парная разность +0.36824 доли, 95% bootstrap-интервал [0.28932, 0.45861]. exact paired sign flip, p = 0.0078125, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| Australian Capital Territory | 36 | 16 | 0.4375 | 0.6375 | +0.2000 |
| New South Wales | 36 | 16 | 0.3812 | 0.7188 | +0.3375 |
| Northern Territory | 36 | 17 | 0.3313 | 0.6362 | +0.3050 |
| Queensland | 36 | 16 | 0.3250 | 0.7500 | +0.4250 |
| South Australia | 36 | 18 | 0.2222 | 0.8611 | +0.6389 |
| Tasmania | 36 | 22 | 0.3571 | 0.7890 | +0.4318 |
| Victoria | 36 | 15 | 0.5429 | 0.8381 | +0.2952 |
| Western Australia | 36 | 16 | 0.3812 | 0.6937 | +0.3125 |

## Проверка устойчивости

- recall: средняя разность +0.40305; групп с определённой метрикой 8.
- false_positive_rate: средняя разность -0.33342; групп с определённой метрикой 8.

## Интерпретация

The candidate signal (seasonal_signal) yields a higher balanced_accuracy than the baseline (recent_signal) by 0.36823734078958537 fraction. This difference is statistically significant (p = 0.0078125 < alpha = 0.05), with a 95% confidence interval of [0.28931953463203464, 0.4586143249165695] that does not contain zero. The effect is positive across all eight Australian region groups, with the largest improvement observed in South Australia (0.638888888888889 fraction) and the smallest in the Australian Capital Territory (0.19999999999999996 fraction).

The analysis relies on a small number of paired observations per group (n=36 per region), which may limit the generalizability of the results. Additionally, the exact paired sign flip test assumes that the pairs are independent and identically distributed, which may not hold if there are temporal dependencies or other confounding factors. The sensitivity analysis shows a positive effect on recall (0.40305258467023175 fraction) and a negative effect on false positive rate (-0.33342209690893904 fraction), suggesting that the candidate signal improves true positive detection while reducing false alarms. However, the small sample size and potential for false alarms due to multiple comparisons across regions should be considered. No missingness was reported, and all groups were included in the analysis.

Следующий эксперимент. To further validate the findings, a follow-up experiment should be conducted with a larger sample size and additional regions to assess the robustness of the seasonal_signal's performance. Specifically, the next experiment should focus on the South Australia group, where the candidate signal showed the largest improvement (0.638888888888889 fraction) over the baseline (0.2222222222222222 fraction). This will help determine whether the observed effect is consistent across different contexts and time periods.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
