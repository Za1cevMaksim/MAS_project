# Does the trial review flag detect a higher equally weighted average of confirmed unreadable pages across collections compared to the current review flag?

## Постановка

Фрагмент постановки — «Для каждой коллекции проверьте, какую долю всех подтверждённых нечитаемых страниц системы выявили.»
Ошибка — missed_positive. Знаменатель — actual_positives.
Приоритет ошибок — The primary criterion concerns missed events among confirmed events.

The brief explicitly defines the primary metric as the share of confirmed unreadable pages detected, which is strictly recall, while instructing to report excess checks separately.

Основная метрика — recall. Единица сравнения — collection. Исходная модель — current_review, кандидат — trial_review.

The term 'completeness' in the brief is a direct synonym for recall, but the previous plan incorrectly interpreted the instruction to average across collections as requiring a balanced accuracy metric that weights both classes equally.

- H0: mean with equal group weights across eligible collection groups of recall(trial_review) minus recall(current_review) = 0
- H1: mean with equal group weights across eligible collection groups of recall(trial_review) minus recall(current_review) != 0

## Данные и результат

Полных пар 112 из 114. Пропущено строк 2. Групп с определённой основной метрикой 6 из 7.

Средняя парная разность +0.49921 доли, 95% bootstrap-интервал [0.31032, 0.72619]. exact paired sign flip, p = 0.03125, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| damaged reels | 5 | 5 | 0.2000 | 0.8000 | +0.6000 |
| local papers | 21 | 7 | 0.2857 | 0.7143 | +0.4286 |
| photo archive | 20 | 4 | 0.2500 | 0.7500 | +0.5000 |
| posters | 15 | 6 | 0.6667 | 0.8333 | +0.1667 |
| rare books | 18 | 10 | 0.5000 | 0.8000 | +0.3000 |
| Периодика | 22 | 2 | 0.0000 | 1.0000 | +1.0000 |

Группы с необычной парной разностью по правилу IQR: Периодика. Это описательная диагностика.

## Проверка устойчивости

Значение p относится к основной метрике и выбранной агрегации.

- false_positive_rate: средняя разность +0.19079; групп с определённой метрикой 6.

## Интерпретация

По парному тесту обнаружено улучшение основной метрики.

Число парных групп ограничивает точность и переносимость оценки.

damaged reels, полных пар 5. Baseline 0.2000, кандидат 0.8000, разность +0.6000 доли.

Следующий эксперимент. Набрать новые размеченные наблюдения на площадке damaged reels и повторить парное сравнение с тем же критерием.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
