# Предварительные результаты

Общий набор задач и автоматический критерий успеха описаны в `benchmark/tasks.json`. Все неудачные попытки сохранены в `runs.jsonl`.

> Протокол v3: несколько дизайнов исследования, внешнее измерение ресурсов, повторные запуски и 95% Wilson CI. Baseline трактуется как детерминированный референс; основное архитектурное сравнение — single против MAS.

| Вариант | Роль | Задач × повторов | Успех с первой попытки (95% CI) | Итоговый успех (95% CI) | Методология | Время, с | Память, MiB | Токены |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | deterministic_reference | 9 × 5 | 100% (92%–100%) | 100% (92%–100%) | 100% | 6.13 | 13.1 | 0 |
| single | agentic_candidate | 9 × 5 | 0% (0%–8%) | 0% (0%–8%) | 86% | 1516.28 | 12.9 | 126350 |
| mas | agentic_candidate | 9 × 5 | 0% (0%–8%) | 0% (0%–8%) | 79% | 2276.06 | 11.7 | 227047 |

> `baseline` — проверка достижимости эталона фиксированным workflow. Его нельзя использовать для заявления, что workflow в целом лучше LLM. Для архитектурного вывода сравниваются `single` и `mas` при одинаковых задачах, модели и лимитах.

## Устойчивость по задачам

| Задача | Вариант | Успех | Запусков |
|---|---|---:|---:|
| binary_conversion_no_signal | baseline | 100% | 5 |
| binary_conversion_no_signal | mas | 0% | 5 |
| binary_conversion_no_signal | single | 0% | 5 |
| binary_conversion_positive | baseline | 100% | 5 |
| binary_conversion_positive | mas | 0% | 5 |
| binary_conversion_positive | single | 0% | 5 |
| independent_negative | baseline | 100% | 5 |
| independent_negative | mas | 0% | 5 |
| independent_negative | single | 0% | 5 |
| independent_no_signal | baseline | 100% | 5 |
| independent_no_signal | mas | 0% | 5 |
| independent_no_signal | single | 0% | 5 |
| independent_outlier_trap | baseline | 100% | 5 |
| independent_outlier_trap | mas | 0% | 5 |
| independent_outlier_trap | single | 0% | 5 |
| independent_positive | baseline | 100% | 5 |
| independent_positive | mas | 0% | 5 |
| independent_positive | single | 0% | 5 |
| outlier_with_real_effect | baseline | 100% | 5 |
| outlier_with_real_effect | mas | 0% | 5 |
| outlier_with_real_effect | single | 0% | 5 |
| paired_no_signal | baseline | 100% | 5 |
| paired_no_signal | mas | 0% | 5 |
| paired_no_signal | single | 0% | 5 |
| paired_positive | baseline | 100% | 5 |
| paired_positive | mas | 0% | 5 |
| paired_positive | single | 0% | 5 |

## Парное сравнение single и MAS

Совпадающих task/repeat-пар: 45. Побед single: 0; побед MAS: 0; ничьих: 45. 
Двусторонний exact sign test по несовпадающим исходам: p=1.0000. При отсутствии несовпадающих исходов p=1 и данных недостаточно для различения архитектур.

## Конкретные случаи

- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `independent_positive` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:syntax_error:unexpected character after line continuation character:line_95; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_invalid:baseline; methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_direction.
- `independent_negative` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_anomaly_flag; wrong_test_type.
- `paired_positive` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_test_type.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `paired_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_positive` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `outlier_with_real_effect` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:syntax_error:closing parenthesis ']' does not match opening parenthesis '(':line_40; methodology_rubric:test_type; methodology_rubric:primary_metric.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `independent_positive` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:syntax_error:unexpected character after line continuation character:line_87; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_invalid:baseline; methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `independent_negative` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_test_type; analysis_inconsistent_with_log:robustness.
- `paired_positive` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_anomaly_flag; wrong_test_type.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `paired_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_positive` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:test_type; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: провал; вывод `reject_h0`; проблемы: attempt_1:syntax_error:unexpected character after line continuation character:line_70; methodology_rubric:primary_metric.
- `outlier_with_real_effect` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_positive` / `mas`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:syntax_error:unexpected character after line continuation character:line_81; attempt_2:nonzero_exit:1; experiment_log_invalid:not_object; methodology_rubric:primary_metric; execution_failed; wrong_conclusion; wrong_direction.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_invalid:baseline; methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_negative` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_anomaly_flag; wrong_test_type.
- `paired_positive` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_test_type; analysis_inconsistent_with_log:robustness.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `paired_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_positive` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:test_type; methodology_rubric:primary_metric.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:anomalies; methodology_rubric:primary_metric; wrong_conclusion; wrong_direction; analysis_inconsistent_with_log:conclusion; analysis_inconsistent_with_log:direction; analysis_inconsistent_with_log:robustness.
- `binary_conversion_no_signal` / `mas`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:syntax_error:unmatched ')':line_47; attempt_2:nonzero_exit:1; experiment_log_invalid:not_object; methodology_rubric:test_type; methodology_rubric:primary_metric; execution_failed.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `outlier_with_real_effect` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:test_type; methodology_rubric:primary_metric.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_positive` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:primary_metric; wrong_anomaly_flag.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_no_signal` / `mas`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:nonzero_exit:1; attempt_2:nonzero_exit:1; experiment_log_invalid:not_object; methodology_rubric:primary_metric; execution_failed.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_invalid:baseline; methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `independent_negative` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_test_type; analysis_inconsistent_with_log:robustness.
- `paired_positive` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_test_type.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `paired_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_positive` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_direction; analysis_inconsistent_with_log:conclusion; analysis_inconsistent_with_log:direction; analysis_inconsistent_with_log:robustness.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: провал; вывод `reject_h0`; проблемы: attempt_1:syntax_error:unexpected character after line continuation character:line_76; methodology_rubric:primary_metric.
- `outlier_with_real_effect` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric.
- `independent_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_positive` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `independent_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `independent_outlier_trap` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_outlier_trap` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `independent_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `independent_negative` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `independent_negative` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `paired_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `paired_positive` / `single`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_direction; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `paired_positive` / `mas`: провал; вывод `reject_h0`; проблемы: attempt_1:nonzero_exit:1; experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_anomaly_flag; wrong_test_type.
- `paired_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `paired_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `paired_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `binary_conversion_positive` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; analysis_inconsistent_with_log:robustness.
- `binary_conversion_positive` / `mas`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:syntax_error:expected an indented block after 'if' statement on line 83:line_86; attempt_2:nonzero_exit:1; experiment_log_invalid:not_object; methodology_rubric:test_type; methodology_rubric:primary_metric; execution_failed; wrong_conclusion; wrong_direction.
- `binary_conversion_no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `binary_conversion_no_signal` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `binary_conversion_no_signal` / `mas`: провал; вывод `reject_h0`; проблемы: experiment_log_invalid:test_type; methodology_rubric:test_type; methodology_rubric:primary_metric; wrong_conclusion; wrong_test_type; analysis_inconsistent_with_log:conclusion.
- `outlier_with_real_effect` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `outlier_with_real_effect` / `single`: провал; вывод `reject_h0`; проблемы: methodology_rubric:primary_metric.
- `outlier_with_real_effect` / `mas`: провал; вывод `reject_h0`; проблемы: methodology_rubric:test_type; methodology_rubric:primary_metric.

## Предварительный вывод

Протокол v3 устраняет основные дефекты первого пилота. Вывод о роли архитектуры всё ещё относится только к выбранной модели, задачам и лимитам; baseline служит референсом, а не конкурентом.

## Следующий эксперимент

Повторить серию на второй локальной модели и добавить негативные задачи с некорректными входными данными. Сравнить single и MAS по парным результатам на одинаковых task/repeat, числу ремонтов и стоимости одного успешного решения.
