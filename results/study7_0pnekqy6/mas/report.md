# Does the experimental classifier (trial_flag) result in a lower proportion of incorrect decisions compared to the deployed classifier (current_flag) across all complete observations?

## Постановка

Слова исследователя: «Выбери метод с меньшей долей ошибочных решений среди всех изделий.».
Ошибка: any_wrong_decision. Знаменатель: all_observations.
Приоритет ошибок: unspecified

The research objective explicitly prioritizes reducing 'any_wrong_decision' with 'unspecified' error costs. Accuracy is the direct metric for the proportion of correct decisions (1 - error rate) and is the standard choice when false positive and false negative costs are not differentiated. It directly addresses the goal of minimizing total errors across all items.

Основная метрика — accuracy. Единица сравнения — facility_id. Исходная модель — current_flag, кандидат — trial_flag.

The term 'incorrect decisions' could theoretically be interpreted as focusing on specific error types (e.g., missing defects vs. false alarms), but the explicit 'unspecified' cost priority and 'any_wrong_decision' denominator confirm that total error rate (and thus accuracy) is the intended target. The 7 missing values in trial_flag are handled by restricting analysis to complete pairs, which is a standard assumption for paired comparisons but slightly reduces the effective sample size from the total 294 rows.

- H0: mean across eligible facility_id groups of accuracy(trial_flag) minus accuracy(current_flag) = 0
- H1: mean across eligible facility_id groups of accuracy(trial_flag) minus accuracy(current_flag) != 0

## Данные и результат

Полных пар 287 из 294. Пропущено строк 7. Групп с определённой основной метрикой 7 из 7.

Средняя парная разность +0.00272 доли, 95% bootstrap-интервал [-0.06635, 0.06439]. exact paired sign flip, p = 0.92188, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| Plant-1 | 12 | 2 | 0.9167 | 0.7500 | -0.1667 |
| Plant-2 | 16 | 3 | 0.8125 | 0.9375 | +0.1250 |
| Plant-3 | 20 | 3 | 1.0000 | 0.9500 | -0.0500 |
| Plant-4 | 31 | 5 | 0.9355 | 0.9032 | -0.0323 |
| Plant-5 | 44 | 7 | 0.8636 | 0.9091 | +0.0455 |
| Plant-6 | 69 | 10 | 0.8696 | 0.9565 | +0.0870 |
| Plant-7 | 95 | 14 | 0.8947 | 0.9053 | +0.0105 |

## Проверка устойчивости

- balanced_accuracy: средняя разность +0.13332; групп с определённой метрикой 7.
- false_positive_rate: средняя разность +0.05920; групп с определённой метрикой 7.

## Интерпретация

The candidate model shows an effect of 0.002716093114336277 fraction relative to the baseline. Since the p-value (0.921875) is greater than the alpha threshold (0.05), the result is not statistically significant, and the direction is unclear. The 95% confidence interval [-0.06635338345864661, 0.0643930126859927] contains zero, further supporting the lack of a detectable difference. The exact paired sign flip test did not reject the null hypothesis.

The analysis is limited by small group sizes in some plants (e.g., Plant-1 with n=12) and missing data in the trial_flag column (7 missing values), which may reduce statistical power and introduce bias. The high p-value suggests that any observed effect could be due to random variation rather than a true difference between the candidate and baseline models.

Следующий эксперимент. To improve the reliability of the results, the next experiment should focus on increasing the sample size for smaller groups, particularly Plant-1 (n=12), where the baseline accuracy is 0.9166666666666666 and the candidate accuracy is 0.75. This group shows a notable negative difference (-0.16666666666666663 fraction), which could be a source of variability. By collecting more data for Plant-1, we can better assess whether this difference is consistent or an outlier, thereby improving the overall statistical power and reducing the impact of small sample sizes on the results.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
