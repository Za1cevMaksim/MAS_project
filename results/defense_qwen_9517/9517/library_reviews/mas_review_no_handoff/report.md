# Does the trial review algorithm reduce the equally weighted collection-level false alert rate among audited readable pages compared to the current review baseline?

## Постановка

Фрагмент постановки — «Для решения о внедрении посчитайте, какую часть проверенных вручную читаемых страниц каждый алгоритм зря отправляет на проверку.»
Ошибка — false_alarm. Знаменатель — actual_negatives.
Приоритет ошибок — The primary criterion concerns false alerts among confirmed event-free items.

The brief explicitly prioritizes minimizing unnecessary manual reviews of readable pages, making the false positive rate the direct measure of this operational cost.

Основная метрика — false_positive_rate. Единица сравнения — collection. Исходная модель — current_review, кандидат — trial_review.

The observation requests a simple proportion for reference, but the decision criterion specifically targets the error rate among confirmed negatives, distinguishing it from overall accuracy or recall.

- H0: mean with equal group weights across eligible collection groups of false_positive_rate(trial_review) minus false_positive_rate(current_review) = 0
- H1: mean with equal group weights across eligible collection groups of false_positive_rate(trial_review) minus false_positive_rate(current_review) != 0

## Данные и результат

Полных пар 112 из 114. Пропущено строк 2. Групп с определённой основной метрикой 6 из 7.

Средняя парная разность +0.19079 доли, 95% bootstrap-интервал [0.15282, 0.21989]. exact paired sign flip, p = 0.03125, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| clean pamphlets | 11 | 0 | 0.0000 | 0.1818 | +0.1818 |
| local papers | 21 | 7 | 0.0714 | 0.2857 | +0.2143 |
| photo archive | 20 | 4 | 0.0000 | 0.1875 | +0.1875 |
| posters | 15 | 6 | 0.1111 | 0.2222 | +0.1111 |
| rare books | 18 | 10 | 0.2500 | 0.5000 | +0.2500 |
| Периодика | 22 | 2 | 0.0500 | 0.2500 | +0.2000 |

Группы с необычной парной разностью по правилу IQR: posters. Это описательная диагностика.

## Проверка устойчивости

Значение p относится к основной метрике и выбранной агрегации.

- recall: средняя разность +0.49921; групп с определённой метрикой 6.
- false_positive_rate: средняя разность +0.19079; групп с определённой метрикой 6.

## Интерпретация

По парному тесту обнаружено ухудшение основной метрики.

Общие для площадок условия могут нарушать допущение о независимости парных групп.

rare books, полных пар 18. Baseline 0.2500, кандидат 0.5000, разность +0.2500 доли.

Следующий эксперимент. На площадке rare books провести слепую перепроверку разметки и сравнить ошибки по условиям работы. Затем повторить расчёт на новых наблюдениях.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
