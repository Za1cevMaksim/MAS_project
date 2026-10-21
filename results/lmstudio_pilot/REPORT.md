# Предварительные результаты

Общий набор задач и автоматический критерий успеха описаны в `benchmark/tasks.json`. Все неудачные попытки сохранены в `runs.jsonl`.

> LEGACY PILOT V1: результаты получены до разделения публичных данных и скрытой эталонной разметки. Их можно использовать только как разбор технических отказов, но не как сравнение архитектур. Нужен чистый повтор по протоколу 2.0.

| Вариант | Протокол | Backend | Задач | Успех с первой попытки | Итоговый успех | Точность вывода | Время, с | Токены | Неудачные попытки |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | legacy-v1 | workflow | 4 | 100% | 100% | 100% | 1.09 | 0 | 0 |
| single | legacy-v1 | lmstudio | 4 | 0% | 25% | 25% | 103.13 | 7560 | 6 |
| mas | legacy-v1 | lmstudio | 4 | 25% | 25% | 50% | 114.33 | 10033 | 5 |

## Конкретные случаи

- `clear_positive` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `clear_positive` / `single`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:syntax_error:unterminated string literal (detected at line 74):line_74; attempt_2:invalid_experiment_log_schema; experiment_log_invalid:not_object; execution_failed; wrong_conclusion; wrong_direction.
- `clear_positive` / `mas`: успех; вывод `reject_h0`; проблемы: нет.
- `no_signal` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `no_signal` / `single`: провал; вывод `error`; проблемы: runner_error:JSONDecodeError:Unterminated string starting at: line 10 column 11 (char 521).
- `no_signal` / `mas`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:nonzero_exit:1; attempt_2:nonzero_exit:1; experiment_log_invalid:not_object; execution_failed.
- `outlier_trap` / `baseline`: успех; вывод `insufficient_evidence`; проблемы: нет.
- `outlier_trap` / `single`: успех; вывод `insufficient_evidence`; проблемы: attempt_1:syntax_error:invalid syntax:line_73.
- `outlier_trap` / `mas`: провал; вывод `reject_h0`; проблемы: wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `clear_negative` / `baseline`: успех; вывод `reject_h0`; проблемы: нет.
- `clear_negative` / `single`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:syntax_error:invalid syntax:line_71; wrong_conclusion; analysis_inconsistent_with_log:conclusion.
- `clear_negative` / `mas`: провал; вывод `insufficient_evidence`; проблемы: attempt_1:nonzero_exit:1; attempt_2:nonzero_exit:1; experiment_log_invalid:not_object; execution_failed; wrong_conclusion; wrong_direction.

## Предварительный вывод

Эта серия обнаружила полезные технические отказы, но не даёт валидного ответа о превосходстве baseline, single или MAS. Причина — дефекты протокола v1, а не только поведение модели.

## Следующий эксперимент

Повторить каждую задачу минимум 5 раз, добавить задачу с парными наблюдениями и задачу с некорректными входными данными. Затем сравнить не только итоговый успех, но и стабильность JSON-контрактов, число ремонтов и стоимость успешного решения.
