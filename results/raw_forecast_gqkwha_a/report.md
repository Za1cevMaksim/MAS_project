# Does seasonality improve the one-month-ahead forecast of monthly turnover for Cafes, restaurants and catering services compared to a naive seasonal baseline?

Кажется, сезонность помогает прогнозировать месячный оборот кафе и ресторанов. Проверь это на прошлых данных.

MAE is selected because it is robust to the occasional large outliers common in retail turnover data and directly interpretable in the original units (million AUD), making it suitable for comparing forecast accuracy across states. The naive method (last month's value) serves as a simple, strong benchmark for monthly data with high persistence, while the seasonal candidate (value from 12 months ago) explicitly tests whether annual seasonality provides additional predictive power beyond immediate persistence. This paired comparison isolates the marginal contribution of seasonality.

Cafes, restaurants and catering services, 2017 Jan — 2018 Dec. 192 пар прогнозов. Единица парного теста — регион (n=8); ошибки сначала агрегированы по месяцам внутри региона.

H0: mean regional MAE(seasonal_lag12) minus MAE(last_month) = 0

H1: mean regional MAE(seasonal_lag12) minus MAE(last_month) != 0

MAE, кандидат минус baseline: 2.316 млн AUD; 95% CI [-1.576, 6.430], p = 0.35156.

The candidate rule (seasonal_lag12) shows a mean increase in MAE of 2.32 million AUD compared to the baseline (last_month), indicating worse performance on average. However, the 95% confidence interval [-1.58, 6.43] includes zero, and the p-value (0.35) is greater than the alpha level (0.05). This means the observed difference is not statistically significant; we cannot reject the null hypothesis that there is no difference in error between the two rules. The uncertainty is high relative to the effect size, suggesting the data does not provide sufficient evidence to conclude that one rule is superior to the other for this industry and period.

The analysis aggregates results across all regions, masking significant regional heterogeneity. For instance, while the overall effect is non-significant, New South Wales shows a large degradation (+12.83 million AUD), whereas Queensland shows a large improvement (-6.55 million AUD). A single global decision ignores these opposing trends, which may be driven by different underlying demand patterns or data quality issues in specific regions.

New South Wales: baseline 33.675, кандидат 46.508 млн AUD.

Conduct a region-specific analysis or a stratified test to determine if the candidate rule's performance is consistently worse in high-volume regions like NSW and SA, or if the improvements in QLD and WA are robust. This would help identify if the rule is suitable for specific sub-markets rather than a blanket application.
