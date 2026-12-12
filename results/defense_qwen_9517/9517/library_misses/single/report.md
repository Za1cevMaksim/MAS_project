# Does the trial review flag achieve a higher equally weighted average of true unreadable and readable page detection across collections compared to the current review flag?

## Постановка

Фрагмент постановки — «Усредните полноту по коллекциям поровну, лишние проверки покажите отдельно.»
Ошибка — equal_class_error. Знаменатель — each_true_class_separately.
Приоритет ошибок — The two class-specific rates receive equal weight.

This metric equally weights the detection of unreadable pages and the avoidance of false positives, aligning with the objective to reduce missed unreadable pages while tracking excess reviews separately.

Основная метрика — balanced_accuracy. Единица сравнения — collection. Исходная модель — current_review, кандидат — trial_review.

The term 'fullness' in the observation could be interpreted as recall only, but the research objective explicitly requires equal weighting of both true classes, necessitating a balanced accuracy approach rather than simple recall.

- H0: mean with equal group weights across eligible collection groups of balanced_accuracy(trial_review) minus balanced_accuracy(current_review) = 0
- H1: mean with equal group weights across eligible collection groups of balanced_accuracy(trial_review) minus balanced_accuracy(current_review) != 0

## Данные и результат

Полных пар 112 из 114. Пропущено строк 2. Групп с определённой основной метрикой 5 из 7.

Средняя парная разность +0.14323 доли, 95% bootstrap-интервал [0.04254, 0.27681]. exact paired sign flip, p = 0.0625, α = 0.05.

| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |
|---|---:|---:|---:|---:|---:|
| local papers | 21 | 7 | 0.6071 | 0.7143 | +0.1071 |
| photo archive | 20 | 4 | 0.6250 | 0.7812 | +0.1562 |
| posters | 15 | 6 | 0.7778 | 0.8056 | +0.0278 |
| rare books | 18 | 10 | 0.6250 | 0.6500 | +0.0250 |
| Периодика | 22 | 2 | 0.4750 | 0.8750 | +0.4000 |

Группы с необычной парной разностью по правилу IQR: Периодика. Это описательная диагностика.

## Проверка устойчивости

Значение p относится к основной метрике и выбранной агрегации.

- recall: средняя разность +0.49921; групп с определённой метрикой 6.
- false_positive_rate: средняя разность +0.19079; групп с определённой метрикой 6.

## Интерпретация

Парный тест не выявил статистически значимого различия по основной метрике.

Число парных групп ограничивает точность и переносимость оценки.

posters, полных пар 15. Baseline 0.7778, кандидат 0.8056, разность +0.0278 доли.

Следующий эксперимент. Набрать новые размеченные наблюдения на площадке posters и повторить парное сравнение с тем же критерием.

Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`.
