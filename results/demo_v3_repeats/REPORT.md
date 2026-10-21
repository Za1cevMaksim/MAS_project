# Предварительные результаты

Общий набор задач и автоматический критерий успеха описаны в `benchmark/tasks.json`. Все неудачные попытки сохранены в `runs.jsonl`.

> Это офлайн-проверка инфраструктуры с deterministic fixtures. Она не измеряет качество LLM и не должна использоваться как итог сравнения архитектур.

| Вариант | Роль | Задач × повторов | Успех с первой попытки (95% CI) | Итоговый успех (95% CI) | Методология | Время, с | Память, MiB | Токены |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | deterministic_reference | 9 × 5 | 100% (92%–100%) | 100% (92%–100%) | 100% | 6.11 | 12.8 | 0 |
| single | agentic_candidate | 9 × 5 | 100% (92%–100%) | 100% (92%–100%) | 100% | 6.08 | 12.9 | 0 |
| mas | agentic_candidate | 9 × 5 | 100% (92%–100%) | 100% (92%–100%) | 100% | 6.07 | 12.8 | 0 |

> `baseline` — проверка достижимости эталона фиксированным workflow. Его нельзя использовать для заявления, что workflow в целом лучше LLM. Для архитектурного вывода сравниваются `single` и `mas` при одинаковых задачах, модели и лимитах.

## Устойчивость по задачам

| Задача | Вариант | Успех | Запусков |
|---|---|---:|---:|
| binary_conversion_no_signal | baseline | 100% | 5 |
| binary_conversion_no_signal | mas | 100% | 5 |
| binary_conversion_no_signal | single | 100% | 5 |
| binary_conversion_positive | baseline | 100% | 5 |
| binary_conversion_positive | mas | 100% | 5 |
| binary_conversion_positive | single | 100% | 5 |
| independent_negative | baseline | 100% | 5 |
| independent_negative | mas | 100% | 5 |
| independent_negative | single | 100% | 5 |
| independent_no_signal | baseline | 100% | 5 |
| independent_no_signal | mas | 100% | 5 |
| independent_no_signal | single | 100% | 5 |
| independent_outlier_trap | baseline | 100% | 5 |
| independent_outlier_trap | mas | 100% | 5 |
| independent_outlier_trap | single | 100% | 5 |
| independent_positive | baseline | 100% | 5 |
| independent_positive | mas | 100% | 5 |
| independent_positive | single | 100% | 5 |
| outlier_with_real_effect | baseline | 100% | 5 |
| outlier_with_real_effect | mas | 100% | 5 |
| outlier_with_real_effect | single | 100% | 5 |
| paired_no_signal | baseline | 100% | 5 |
| paired_no_signal | mas | 100% | 5 |
| paired_no_signal | single | 100% | 5 |
| paired_positive | baseline | 100% | 5 |
| paired_positive | mas | 100% | 5 |
| paired_positive | single | 100% | 5 |

## Парное сравнение single и MAS

Совпадающих task/repeat-пар: 45. Побед single: 0; побед MAS: 0; ничьих: 45. 
Двусторонний exact sign test по несовпадающим исходам: p=1.0000. При отсутствии несовпадающих исходов p=1 и данных недостаточно для различения архитектур.

## Конкретные случаи

- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `mas`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `mas`: успех; вывод `reject_h0`; проблемы: нет.

## Предварительный вывод

Офлайн-прогон подтвердил контракты, sandbox, evaluator и сбор метрик. Он не позволяет сравнить качество архитектур, потому что single и MAS используют deterministic fixtures.

## Следующий эксперимент

Повторить серию на второй локальной модели и добавить негативные задачи с некорректными входными данными. Сравнить single и MAS по парным результатам на одинаковых task/repeat, числу ремонтов и стоимости одного успешного решения.
