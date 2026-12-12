"""Audit the measured defense matrix and generate the report, evidence, and slide data."""
import csv
import hashlib
import itertools
import json
import math
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ("baseline", "single", "mas", "mas_review")
VARIANTS = (*MAIN, "mas_review_no_handoff")
SEEDS = (9517, 9569)
CASES = ("library_reviews", "library_misses", "transport_routes", "transport_trips")
NAMES = {
    "baseline": "Фиксированный workflow",
    "single": "Сильный Single",
    "mas": "Последовательная MAS",
    "mas_review": "MAS с рецензентом",
    "mas_review_no_handoff": "MAS без передачи плана",
}
CASE_NAMES = {
    "library_reviews": "Ложные перепроверки",
    "library_misses": "Пропуски нечитаемых страниц",
    "transport_routes": "MAE с равным весом маршрутов",
    "transport_trips": "MAE с равным весом рейсов",
}
REFERENCE_RUBLES_PER_MILLION = 100


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_exchanges(folder, variant, trace):
    profile = load(folder/"profile.json") if (folder/"profile.json").is_file() else None
    brief = load(folder/"brief.json")
    plan = load(folder/"plan.json") if (folder/"plan.json").is_file() else None
    log = load(folder/"log.json") if (folder/"log.json").is_file() else None
    review_calls = []
    for call in trace["calls"]:
        role = call["role"]
        payload = call["input"]
        assert "rubric" not in payload and "expected_effect" not in payload and "rows" not in payload
        if variant == "single":
            assert role == "researcher"
        else:
            assert role in {"methodologist", "reviewer", "engineer", "analyst"}
        common_repairs = {"previous", "contract_errors"}
        if "passages" in payload and "plan" in payload:
            review_calls.append(call)
            assert role in {"reviewer", "researcher"}
            assert set(payload) - common_repairs == {"passages", "ontology", "profile", "plan"}
            assert payload["plan"] == trace["initial_plan"] and payload["profile"] == profile
            assert payload["ontology"] == brief.get("ontology", {})
        if "function_arguments_example" in payload:
            core = {"interface", "function_arguments_example"}
            if variant != "mas_review_no_handoff":
                core |= {"plan", "brief"}
                assert payload["plan"] == plan and payload["brief"] == brief
            assert role in {"engineer", "researcher"}
            assert set(payload) - common_repairs - {"previous_code", "error"} == core
            sample = payload["function_arguments_example"]
            assert sample["metric"] == plan["metric"]
            assert all(row[0] == "example_group" for row in sample["rows"])
        if "log" in payload:
            assert role in {"analyst", "researcher"}
            assert set(payload) - common_repairs == {"log", "recommendations", "limitations"}
            analyst_log = payload["log"]
            assert all(analyst_log[label]==value for label,value in log.items() if label!="unit_scores")
            for group, (baseline, candidate) in log["unit_scores"].items():
                pair = analyst_log["unit_scores"][group]
                assert (pair["baseline"],pair["candidate"]) == (baseline,candidate)
    if variant in ("baseline", "mas"):
        assert not review_calls
    if variant in ("single", "mas_review", "mas_review_no_handoff") and trace.get("initial_plan"):
        assert review_calls


def read_episodes():
    rubric = {item["id"]: item for item in load(ROOT/"benchmark/cross_domain/rubric.json")}
    expected = {(seed, case, variant) for seed in SEEDS for case in CASES for variant in VARIANTS}
    rows, reference = {}, None
    for seed in SEEDS:
        series = ROOT/"results"/f"defense_qwen_{seed}"
        manifest = load(series/"matrix.json")
        assert manifest["seeds"] == [seed]
        assert manifest["suite"] == "defense" and manifest["jobs"] == 1
        assert manifest["variants"] == list(VARIANTS) and manifest["cases"] == list(CASES)
        assert all(sha(ROOT/"benchmark/cross_domain"/name) == checksum
                   for name,checksum in manifest["inputs"].items())
        assert all(sha(ROOT/"src/agent_experimenter"/(name+".py")) == checksum
                   for name,checksum in manifest["source"].items())
        comparable = {key:value for key,value in manifest.items() if key!="seeds"}
        if reference is not None:
            assert comparable == reference, "benchmark manifests differ"
        reference = comparable
        for row in load(series/"summary.json"):
            case, variant = row["case"], row["variant"]
            ident = (row["seed"], case, variant)
            assert ident in expected and ident not in rows and row["seed"]==seed
            folder = series/str(seed)/case/variant
            trace = load(folder/"trace.json")
            calls = trace["calls"]
            assert trace["variant"]==variant and trace["seed"]==seed and trace["status"]==row["status"]
            assert row["calls"]==len(calls) and row["tokens"]==trace["tokens"] and row["seconds"]==trace["seconds"]
            assert row["tokens"]==sum(call.get("usage",{}).get("total_tokens",0) for call in calls)
            assert trace["brief_sha256"]==manifest["inputs"][rubric[case]["brief"]]
            assert trace["data_sha256"]==manifest["inputs"][rubric[case]["data"]]
            if calls and variant != "baseline":
                assert trace["model"]==manifest["model"]
            audit_exchanges(folder, variant, trace)
            rows[ident] = row | dict(path=str(folder.relative_to(ROOT)),
                                     usage_missing=sum("total_tokens" not in c.get("usage",{}) for c in calls))
    assert set(rows)==expected, f"missing episodes: {sorted(expected - rows.keys())}"
    for variant in MAIN:
        assert any(r["rubric_ok"] for r in rows.values() if r["variant"]==variant), variant
    assert all(any(r.get("reproduced") and r["variant"]==variant for r in rows.values())
               for variant in VARIANTS)
    safety = load(ROOT/"results/defense_security/checks.json")
    assert len(safety)==6 and all(c["passed"] for c in safety)
    return rows, reference["model"]


def summarize(rows, variant):
    selected = [r for r in rows.values() if r["variant"]==variant]
    n = len(selected)
    success = sum(r["rubric_ok"] for r in selected)
    tokens = sum(r["tokens"] for r in selected)
    return dict(variant=variant, name=NAMES[variant], n=n, success=success,
                first=sum(r["first"] for r in selected), technical=sum(r["technical"] for r in selected),
                seconds=sum(r["seconds"] for r in selected), tokens=tokens, calls=sum(r["calls"] for r in selected),
                tokens_per_success=tokens/success if success else None,
                indicative_cost=REFERENCE_RUBLES_PER_MILLION*tokens/(success*1_000_000) if success else None,
                missing_usage=sum(r["usage_missing"] for r in selected))


def describe(row):
    if row["rubric_ok"]:
        return "зачёт"
    if not row.get("objective_correct"):
        metric = row.get("metric") or "план не завершён"
        weighting = row.get("group_weight")
        return f"постановка ({metric}, {weighting or 'вес не зафиксирован'})"
    if not row.get("reproduced"):
        return "код или воспроизведение"
    if not row.get("conclusion_correct"):
        return "вывод"
    return "расхождение с численной рубрикой"


def reference_from_csv(fixture, brief, metric, weight):
    """Recalculate the defense fixtures without importing production scoring or inference."""
    groups = defaultdict(list)
    with fixture.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            group, truth, baseline, candidate = [row[brief["columns"][role]].strip()
                                                  for role in ("group", "truth", "baseline", "candidate")]
            if all((group, truth, baseline, candidate)):
                groups[group].append(tuple(map(Fraction, (truth, baseline, candidate))))

    def metric_for(records, model):
        labels = [r[0] for r in records]
        predicted = [r[model] for r in records]
        if metric == "mae":
            return sum(abs(y-p) for y,p in zip(labels, predicted)) / len(records)
        if metric == "accuracy":
            return Fraction(sum(y==p for y,p in zip(labels, predicted)), len(records))
        target = 0 if metric == "false_positive_rate" else 1
        indices = [i for i,y in enumerate(labels) if y==target]
        if not indices:
            return None
        event_rate = sum(predicted[i] for i in indices) / len(indices)
        if metric in ("recall", "false_positive_rate"):
            return event_rate
        assert metric == "balanced_accuracy", metric
        opposite = [1-p for y,p in zip(labels, predicted) if y==0]
        return (event_rate + sum(opposite)/len(opposite))/2 if opposite else None

    scores = {}
    for group, records in groups.items():
        pair = [metric_for(records, model) for model in (1, 2)]
        if None not in pair:
            scores[group] = pair
    weighted_differences = []
    total_weight = 0
    for group, (old, new) in scores.items():
        group_weight = len(groups[group]) if weight == "by_rows" else 1
        weighted_differences.append((new-old)*group_weight)
        total_weight += group_weight
    observed = sum(weighted_differences)
    signs = itertools.product((-1, 1), repeat=len(weighted_differences))
    extreme = sum(abs(sum(s*d for s,d in zip(assignment, weighted_differences))) >= abs(observed)
                  for assignment in signs)
    return scores, observed/total_weight, Fraction(extreme, 2**len(weighted_differences))


def audit_numerical_logs(rows):
    cache, checked = {}, 0
    fixtures = ROOT/"benchmark/cross_domain"
    rubric = {item["id"]: item for item in load(fixtures/"rubric.json")}
    for episode in rows.values():
        path = ROOT/episode["path"]/"log.json"
        if not path.is_file():
            continue
        log = load(path)
        case = rubric[episode["case"]]
        key = (episode["case"], log["metric"], episode["group_weight"])
        if key not in cache:
            cache[key] = reference_from_csv(fixtures/case["data"], load(fixtures/case["brief"]), *key[1:])
        units, effect, p = cache[key]
        assert set(units) == set(log["unit_scores"]), episode["path"]
        for group, expected in units.items():
            assert all(math.isclose(a,b,abs_tol=1e-10) for a,b in zip(log["unit_scores"][group],expected)), group
        assert math.isclose(log["effect"], effect, abs_tol=1e-10), episode["path"]
        assert math.isclose(log["p"], p, abs_tol=1e-10), episode["path"]
        checked += 1
    return checked


def pair_counts(rows, counterpart):
    improved = worsened = 0
    evidence = []
    for seed in SEEDS:
        for case in CASES:
            full = rows[seed, case, "mas_review"]
            other = rows[seed, case, counterpart]
            improved += full["rubric_ok"] and not other["rubric_ok"]
            worsened += other["rubric_ok"] and not full["rubric_ok"]
            if full["rubric_ok"]!=other["rubric_ok"]:
                evidence.append(dict(seed=seed,case=case,full=full,other=other))
    return dict(counterpart=counterpart, improved=improved, worsened=worsened,
                tied=len(SEEDS)*len(CASES)-improved-worsened, evidence=evidence)


def read_trace(row):
    folder = ROOT/row["path"]
    return load(folder/"trace.json")


def relative_trace(row):
    return "../"+row["path"]+"/trace.json"


def trace_case(rows, comparisons):
    changes = [pair for result in comparisons for pair in result["evidence"]]
    if changes:
        change = next((pair for pair in changes if pair["full"]["rubric_ok"]),changes[0])
        return change | {"by_rubric":True}
    for seed in SEEDS:
        for case in CASES:
            full, other = (rows[seed,case,v] for v in ("mas_review","mas"))
            trace = read_trace(full)
            if trace.get("review") and trace.get("initial_objective")!=trace.get("research_objective"):
                return dict(seed=seed,case=case,full=full,other=other,by_rubric=False)
    return dict(seed=9517, case="library_misses", full=rows[9517,"library_misses","mas_review"],
                other=rows[9517,"library_misses","mas"],by_rubric=False)


def grade_cell(x):
    return f"{x['success']}/{x['n']}"


def format_local(value, digits):
    return "—" if value is None else f"{value:.{digits}f}".replace(".",",")


def build_report(rows, metrics, comparisons, example, model, audited_logs):
    seed_list = " и ".join(map(str, SEEDS))
    lines = [
        "# Агент-экспериментатор", "", "## Пользователь и критерий успеха", "",
        "Пользователь — исследователь или аналитик, который сравнивает действующую систему и кандидата по парным прогнозам. "
        "Он передаёт CSV или JSON с исходами и прогнозами, словарь колонок и исследовательский вопрос. "
        "Успех — правильно понять метрику и уровень агрегации, исполнить проверяемый расчёт и получить "
        "воспроизводимый результат с формальным статистическим выводом. При отсутствии истинных меток система останавливается с объяснением.", "",
        "## Роли, состояние и границы действий", "",
        "- Фиксированный workflow использует balanced accuracy для классификации и MAE с равным весом групп для числового прогноза.",
        "- Single выполняет тот же исследовательский цикл одной ролью и сам проверяет план. "
        "Один агент получает те же схемы ответа и инструменты запуска, что роли в MAS.",
        "- Последовательная MAS передаёт утверждённый план от методолога инженеру и проверенный численный лог аналитику.",
        "- MAS с рецензентом разделяет автора и проверяющего. Рецензент самостоятельно читает исходный критерий, "
        "возвращает структурированные замечания и может сменить критерий. Оркестратор повторно фиксирует схему плана "
        "и разрешает одну смысловую переработку.",
        "",
        "Оркестратор хранит brief, профиль, исходный и финальный план, рецензию, код и результаты в каталоге эпизода. "
        "Методолог сначала видит постановку и описание истинной метки, затем агрегированный профиль. "
        "Инженер получает контракт, план и brief. Сырые строки передаются в локальное исполнение через stdin. "
        "Аналитик получает лог и допустимые рекомендации. Значения p, интервалы и сравнения моделей поступают в отчёт непосредственно из лога.",
        "",
        "Во всех агентных версиях численный валидатор возвращает инженеру диагностическую ошибку для одной правки программы. "
        "Сгенерированная функция считает парные показатели по группам. Исполнитель сам ведёт лог, оценивает эффект "
        "и 95%-й bootstrap-интервал, проводит двусторонний парный тест и отмечает группы с аномальными разностями.", "",
        "В каждой коллекции полнота равна доле выявленных среди истинно нечитаемых страниц. Доля ложных перепроверок "
        "равна доле отправленных на проверку среди читаемых. Группа без нужного знаменателя исключается из расчёта этой метрики. "
        "MAE усредняет абсолютные ошибки в минутах. Чтобы перейти от одинакового веса маршрута к одинаковому весу рейса, "
        "маршрутные MAE взвешиваются по числу полных пар. Парный тест перебирает знаки разностей «кандидат минус baseline» "
        "целых групп. Bootstrap пересэмплирует группы, сохраняя пары. H₀ отклоняется при p < 0,05.", "",
        "## Условия эксперимента", "",
        f"Одна локальная модель `{model}` (Q4_K_M), seed {seed_list}, температура 0,1, "
        "до 2500 выходных токенов и 240 секунд на запрос. Серии выполнялись последовательно. "
        "Схемы JSON, исполнение, валидация, данные и оценщик общие. Дополнительные вызовы проверки входят в расходы. "
        "Допускается одна правка формата на шаг и одна повторная генерация инженера при ошибке программы. "
        "Для полного зачёта внешняя рубрика проверяет метрику, вес групп, допустимые группы, эффект, воспроизведение и формальное решение. "
        "Успех с первой попытки означает полный зачёт до любых исправлений.",
        "",
        "Бенчмарк состоит из четырёх постановок на двух синтетических таблицах. В классификации библиотеки "
        "проверяются две разные популяции ошибок. В задаче транспорта меняется вес маршрутов и рейсов. "
        "После фиксации плана численные эффекты проверяются по заранее рассчитанным значениям. "
        "Повторы используют те же четыре постановки. Таблицы уже использовались в пилоте переноса.",
        f"В итоговом аудите проверено {audited_logs} численных логов. Метрики по группам, эффект "
        "и точное значение p независимо пересчитаны из CSV на рациональных числах. "
        "Отдельно проверено побайтовое воспроизведение.",
        "",
        "## Общая таблица результатов", "",
        "| Конфигурация | Успех сразу | Итоговый зачёт | Воспроизведено | Время, с | Токены | Токенов на зачёт | Условных ₽ на зачёт |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in metrics:
        lines.append(
            f"| {item['name']} | {item['first']}/{item['n']} | {grade_cell(item)} | "
            f"{sum(x.get('reproduced',False) for x in rows.values() if x['variant']==item['variant'])}/{item['n']} | "
            f"{format_local(item['seconds'],1)} | {item['tokens']} | {format_local(item['tokens_per_success'],0)} | "
            f"{format_local(item['indicative_cost'],3)} |"
        )
    lines.extend(["", "Токены и время суммируются по всем эпизодам и всем попыткам. Токены на зачёт равны сумме токенов, "
                  "делённой на число успешных задач. Условная оценка использует 100 ₽ за миллион токенов обоих направлений. "
                  "LM Studio работал локально, прямой счёт за API составил 0 ₽. Электроэнергия и оборудование в оценку не входят. "
                  "Для конфигурации с нулём зачётов деление не определено. При отсутствии usage в ответе токены соответствующего вызова неизвестны.",
                  f"В итоговой матрице вызовов без usage — {sum(m['missing_usage'] for m in metrics)}.", "",
                  "## Две абляции", ""])
    labels = {"mas": "Убрали проверку плана",
              "mas_review_no_handoff": "Оставили проверку и убрали передачу исходной постановки и плана инженеру"}
    by_variant = {metric["variant"]: metric for metric in metrics}
    reviewed = by_variant["mas_review"]
    for index,data in enumerate(comparisons,1):
        variant = data["counterpart"]
        ablated = by_variant[variant]
        lines.append(f"{index}. **{labels[variant]}**. Число пар с полной MAS с рецензентом — {len(SEEDS)*len(CASES)}. "
                     f"Полная MAS выиграла {data['improved']}, выключение выиграло {data['worsened']}, совпадений {data['tied']}.")
        lines.append(f"   После отключения суммарное время изменилось с {format_local(reviewed['seconds'],1)} "
                     f"до {format_local(ablated['seconds'],1)} с, токены с {reviewed['tokens']} до {ablated['tokens']}.")
        if variant=="mas_review_no_handoff":
            lines.append("   Инженер по-прежнему получает контракт функции и выбранную метрику. Остальные роли, "
                         "инструменты, порядок шагов и лимиты сохранены.")
        for diff in data["evidence"]:
            lines.append(f"   - {CASE_NAMES[diff['case']]}, seed {diff['seed']}. Полная MAS — "
                         f"{describe(diff['full'])}. Абляция — {describe(diff['other'])}.")
    lines.extend(["", "Последовательная MAS измеряется один раз. Её эпизоды используются как один из четырёх вариантов и как абляция без рецензента.", "",
                  "## Выбор архитектуры", ""])
    best = min((m for m in metrics if m["variant"] in MAIN),
               key=lambda m: (-m["success"], m["tokens_per_success"] if m["success"] else float("inf"),m["seconds"]))
    lines.append(f"Для измеренных задач по правилу «сначала итоговый зачёт, затем токены на зачёт» выбираем "
                 f"**{best['name']}** ({grade_cell(best)}, {format_local(best['tokens_per_success'],0)} токенов на зачёт). "
                 "Этот выбор относится к модели и постановкам из текущего эксперимента.")
    lines.append("")
    wins = [(seed,case,v,rows[seed,case,v]) for seed in SEEDS for case in CASES
            if rows[seed,case,"single"]["rubric_ok"] for v in ("mas","mas_review")
            if not rows[seed,case,v]["rubric_ok"]]
    if wins:
        for seed,case,v,other in wins:
            lines.append(f"- Single выиграл у {NAMES[v]} на задаче «{CASE_NAMES[case]}», seed {seed}. "
                         f"Остановка или промах соперника — {describe(other)}. [Трасса Single]({relative_trace(rows[seed,case,'single'])}), "
                         f"[трасса соперника]({relative_trace(other)}).")
    else:
        lines.append("На каждом эпизоде с зачётом у Single обе MAS тоже получили зачёт.")
    direct = by_variant["mas"]
    lines.append(f"Последовательная MAS дала {direct['first']}/{direct['n']} зачётов с первой попытки "
                 f"и заняла {format_local(direct['seconds'],1)} с. "
                 f"С рецензентом было {reviewed['first']}/{reviewed['n']} первых зачётов "
                 f"и {format_local(reviewed['seconds'],1)} с. "
                 "Трасса маршрутов показывает, как положительная рецензия инициировала лишний повтор плана. "
                 "[Лишняя переработка](DEFENSE_TRACE.md#лишняя-переработка-после-рецензии).")
    lines.extend(["", "## Демонстрация и разбор сбоя", "",
                  f"Вход — «{CASE_NAMES[example['case']]}», seed {example['seed']}. Модель выбрала {example['metric']} "
                  f"и вес `{example['weight']}`. Экспорт повторяет сохранённый лог. "
                  f"[Сценарий показа](DEFENSE_DEMO.md), [разбор пары трасс](DEFENSE_TRACE.md).", "",
                  "## Проверка безопасности", "",
                  "Проверена обработка обычного Python-кода, импорта вне списка разрешённых, неверной схемы вывода, "
                  "жёсткого тайм-аута, неправильных численных значений и входа без истинной метки. Код запускается "
                  "отдельным процессом с временным рабочим каталогом, сокращённым окружением и лимитами 5 секунд CPU, "
                  "256 МиБ адресного пространства и 2 МиБ на файл. Для исполнения есть отдельный лимит 8 секунд. "
                  "Импорт `collections` был отклонён до исполнения, потому что модуль отсутствует в списке разрешённых. "
                  "Вход без разметки остановился до запроса к модели. Эти проверки подтверждают заданные ограничения исполнителя. "
                  "Для публичного запуска с недоверенным кодом нужен отдельный изолирующий контур ОС.", "",
                  "[Протокол шести проверок](../results/defense_security/checks.json).",
                  "", "## Ограничения", "",
                  "Выводы предварительные в пределах двух синтетических таблиц. Sign-flip тест предполагает допустимость смены знака "
                  "парных разностей групп при H0. Переносимость на другие области и произвольные исследовательские постановки проверяется отдельным набором. "
                  "Эксперимент измеряет помощь агентов при наличии парных прогнозов и истинных меток. "
                  "В проекте отдельно реализован [прогноз по исходному месячному ряду](../README.md#прогноз-по-месячному-ряду). "
                  "Рубрика проверяет статистический выбор и атрибуцию результата. Свободные текстовые поля плана "
                  "могут требовать редакторской правки. В демонстрационном запуске модель записала `None` "
                  "в собственном поле ограничения, а аналитический отчёт вывел ограничение по малому числу групп из лога.", "",
                  "Для следующего опыта можно разделить в контракте первичного критерия три поля: событие, знаменатель и единицу усреднения. "
                  "Единственное изменение проверяется парой запусков с одинаковыми ресурсами на свежих таблицах "
                  "с неравными размерами групп и разным балансом классов. Сначала сравнивается точность выбора критерия, "
                  "затем итоговый зачёт и затраты. Дополнительные seed проверят устойчивость на тех же формулировках.", "",
                  ", ".join(f"[Серия {seed}](../results/defense_qwen_{seed}/comparison.md)" for seed in SEEDS) + ", "
                  "[эпизоды и затраты](../results/defense_episodes.csv)."])
    return "\n".join(lines)+"\n", best


def build_trace_report(crossover, rows, breakdown):
    case, seed = crossover["case"], crossover["seed"]
    pair = (crossover["full"], crossover["other"])
    head = [
        "# Разбор трасс", "",
        f"## {CASE_NAMES[case]}, seed {seed}", "",
        "У пары одинаковые входные таблица, описание, модель и seed. Рубрика находится вне промпта. "
        "Стадии сравниваются по записанным запросам и фактическим результатам.",
        "",
        "| Конфигурация | Первичный критерий | Финальный критерий | Метрика и вес | Итог |",
        "|---|---|---|---|---|",
    ]
    for row, item in zip(pair, breakdown):
        head.append(f"| [{item['name']}]({relative_trace(row)}) | `{item['initial_goal']}` | "
                    f"`{item['final_goal']}` | {item['metric'] or '—'} / {item['weight'] or '—'} | {item['verdict']} |")
    for row,item in zip(pair,breakdown):
        head.extend(["", f"### {item['name']}", "", f"Вызовов {item['calls']}. "
                      f"Поля запроса инженера — {', '.join(item['engineer_context']) or 'этап не запускался'}."])
        if item["review_notes"]:
            head.append("")
            for review in item["review_notes"]:
                head.append(f"- Поле `{review['field']}`. {review['reason']}")
        if item["error"]:
            head.append(f"\nПричина остановки из журнала — `{item['error'].splitlines()[0]}`.")
        if row.get("reproduced"):
            head.append(f"\nЧисленный лог воспроизвёлся. [Отчёт запуска](../{row['path']}/report.md).")
    left,right=breakdown
    head.extend(["", "## Механизм и результат", ""])
    if pair[1]["variant"]=="mas_review_no_handoff":
        head.append("В отключённом варианте запрос инженера лишился исходного brief и утверждённого плана. "
                    "Контракт функции и выбранная метрика остались доступны. Рецензирование плана сохранилось.")
    else:
        head.append("Последовательная MAS берёт решение методолога сразу. Полная MAS получает независимую "
                    "проверку и при необходимости снова вызывает автора с замечаниями и заданным критерием.")
    if left["initial_goal"]!=left["final_goal"] and left["final_goal"]:
        head.append(f"В полной MAS критерий изменился с `{left['initial_goal']}` на `{left['final_goal']}`.")
    if left["verdict"]!=right["verdict"]:
        head.append(f"По рубрике у варианта «{left['name']}» — {left['verdict']}, "
                    f"у варианта «{right['name']}» — {right['verdict']}.")
    else:
        head.append(f"На этой паре итог совпал ({left['verdict']}). Различия в промежуточных решениях и затратах видны в журналах.")
    if recalls_corrected(crossover, breakdown):
        primary = left["evidence"]
        head.extend([
            "", f"Главная фраза, которую указал рецензент — «{primary}»",
            "",
            "1. Оба методолога сначала распространили требование равного веса на классы. "
            "Получился показатель balanced accuracy. Исследователь просил полноту отдельно в каждой коллекции.",
            "2. Рецензент выбрал подтверждённые нечитаемые страницы как знаменатель. "
            "После замечаний схема зафиксировала recall, и методолог пересобрал вопрос и план.",
            f"3. С исправлением в расчёт вошли {left['groups']} коллекций, "
            f"полнота выросла на {format_local(left['effect']*100,2)} п. п., p = {format_local(left['p'],5)}. "
            f"Без рецензии получилась balanced accuracy по {right['groups']} коллекциям, p = {format_local(right['p'],5)}. "
            "Оба лога воспроизводятся, однако оценивают разные исследовательские эффекты.",
            "",
            "Дополнительные вызовы принесли зачёт в этой паре. Разницу по всем восьми парам показывает отчёт.",
        ])
    stuck_review = failed_reviewer_repeat(rows)
    if stuck_review is not None:
        head.extend([
            "", "## Повтор ошибки при другом seed", "",
            f"На полноте обнаружения, seed {stuck_review['seed']}, рецензент подтвердил balanced accuracy. "
            "В обосновании он правильно описал эту формулу как среднее полноты и специфичности, затем использовал "
            "усреднение по коллекциям как аргумент в пользу усреднения по классам. "
            "Программа посчитала выбранную метрику и воспроизвела её лог. Рубрика отклонила постановку. "
            f"[Трасса повторного эпизода]({relative_trace(stuck_review)}).",
        ])
    handoff_full = rows[SEEDS[0], "library_misses", "mas_review"]
    handoff_ablated = rows[SEEDS[0], "library_misses", "mas_review_no_handoff"]
    repair = next((call for call in read_trace(handoff_ablated)["calls"]
                   if call["role"]=="engineer" and "previous_code" in call["input"]), None)
    if handoff_full["rubric_ok"] and handoff_ablated["rubric_ok"] and repair:
        head.extend([
            "", "## Стоимость отключения передачи плана", "",
            "На задаче о полноте с seed 9517 обе версии в итоге получили зачёт. Без передачи brief и плана в первом "
            f"ответе инженера получилась ошибка `{repair['input']['error']}`. "
            "Валидатор отклонил результат и отправил ошибку и код на повторную генерацию. "
            f"С планом — {handoff_full['calls']} вызовов и {handoff_full['tokens']} токенов. "
            f"После отключения — {handoff_ablated['calls']} вызовов и {handoff_ablated['tokens']} токенов. "
            f"[С передачей плана]({relative_trace(handoff_full)}), "
            f"[с сокращённым контрактом]({relative_trace(handoff_ablated)}).",
        ])
    extra_review = rows[SEEDS[0], "transport_routes", "mas_review"]
    extra_trace = read_trace(extra_review)
    if extra_review["rubric_ok"] and extra_trace.get("initial_objective")==extra_trace.get("research_objective"):
        findings = extra_trace.get("review", {}).get("findings", [])
        if findings and all("correct" in item["reason"] or "accurately" in item["reason"] for item in findings):
            head.extend([
                "", "## Лишняя переработка после рецензии", "",
                "При равном весе маршрутов на seed 9517 рецензент подтвердил выбор MAE, веса и формулировку вопроса. "
                "Он вернул эти подтверждения в массиве `findings`. Оркестратор отреагировал на непустой массив "
                "дополнительным запросом методологу. Критерий оставался прежним. "
                "Из-за дополнительной попытки эпизод считается итоговым зачётом. "
                "Следующий вариант контракта может разрешать переработку только по замечанию с решением о пересмотре. "
                f"[Трасса маршрутов]({relative_trace(extra_review)}).",
            ])
    single_row = rows[SEEDS[0], "library_misses", "single"]
    single_trace = read_trace(single_row)
    if (single_row["metric"] == "balanced_accuracy" and
            single_trace.get("review", {}).get("criterion") == "two_true_classes_weighted_equally"):
        head.extend(["", "## Самопроверка в Single", "",
                     "На полноте обнаружения, seed 9517, тот же агент при самопроверке подтвердил начальное "
                     "решение о равном весе двух классов. Он воспроизвёл программу для balanced accuracy. "
                     "Ошибка осталась в критерии, который попал в план. "
                     f"[Трасса Single]({relative_trace(single_row)})."])
    head.extend(["", "## Исходы по задачам", ""])
    for seed in SEEDS:
        head.extend([f"### Seed {seed}",""])
        for case in CASES:
            parts = []
            for v in VARIANTS:
                r=rows[seed,case,v]
                parts.append(f"[{NAMES[v]}]({relative_trace(r)}) — {describe(r)}")
            head.append(f"- **{CASE_NAMES[case]}**. " + ". ".join(parts)+".")
        head.append("")
    return "\n".join(head)+"\n"


def recalls_corrected(crossover, breakdown):
    improved, other = breakdown
    return (crossover["case"] == "library_misses" and crossover["full"]["rubric_ok"]
            and improved["initial_goal"] == other["final_goal"] == "two_true_classes_weighted_equally"
            and improved["final_goal"] == "events_missed_among_real_events"
            and improved["reproduced"] and other["reproduced"])


def failed_reviewer_repeat(rows):
    row = rows[SEEDS[-1], "library_misses", "mas_review"]
    review = read_trace(row).get("review", {})
    if row["metric"] == "balanced_accuracy" and review.get("criterion") == "two_true_classes_weighted_equally":
        return row
    return None


def main():
    rows, model = read_episodes()
    audited_logs = audit_numerical_logs(rows)
    metrics = [summarize(rows,v) for v in VARIANTS]
    comparisons = [pair_counts(rows,v) for v in ("mas","mas_review_no_handoff")]
    exemplar = next(rows[s,c,v] for s in SEEDS for c in ("transport_trips","transport_routes")
                    for v in ("mas_review","mas","single") if rows[s,c,v]["rubric_ok"])
    example_plan = load(ROOT/exemplar["path"]/"plan.json")
    example_log = load(ROOT/exemplar["path"]/"log.json")
    example = dict(case=exemplar["case"], seed=exemplar["seed"], variant=exemplar["variant"],path=exemplar["path"],
                   metric=example_plan["metric"],weight=example_plan["group_weight"],effect=example_log["effect"],
                   p=example_log["p"],ci=example_log["ci95"], overall=example_log.get("overall"),
                   evidence=example_plan.get("research_objective", {}).get("primary_evidence"),
                   data="benchmark/cross_domain/transport.csv")
    crossover = trace_case(rows, comparisons)
    full, other = crossover["full"], crossover["other"]
    traces = [read_trace(r) for r in (full, other)]
    breakdown = [{
        "name": NAMES[row["variant"]], "initial_goal": trace.get("initial_objective",{}).get("criterion"),
        "final_goal": trace.get("research_objective",{}).get("criterion"), "metric": row["metric"],
        "weight": row["group_weight"], "verdict": describe(row), "calls": row["calls"], "error": row.get("error"),
        "effect": row.get("effect"), "p": row.get("p"), "groups": row.get("groups"),
        "reproduced": row.get("reproduced"), "evidence": trace.get("research_objective",{}).get("primary_evidence"),
        "review_notes": trace.get("review",{}).get("findings",[]),
        "engineer_context": sorted(next((c["input"] for c in trace["calls"] if c["role"]=="engineer"),{})),
        "path": row["path"],
    } for row,trace in zip((full,other),traces)]
    meta = dict(model=model, seeds=list(SEEDS), episodes=len(rows), cases=CASE_NAMES,
                cost_rate=REFERENCE_RUBLES_PER_MILLION,metrics=metrics,comparisons=comparisons,
                example=example, trace=dict(case=crossover["case"],seed=crossover["seed"],
                                          different=crossover["by_rubric"],breakdown=breakdown))
    if recalls_corrected(crossover, breakdown):
        repeat = failed_reviewer_repeat(rows)
        meta["trace"]["finding"] = (
            f"Рецензент восстановил полноту в этой паре. На seed {repeat['seed']} он утвердил прежнюю ошибку."
            if repeat else "Рецензент уточнил критерий. Равный вес относится к коллекциям при расчёте полноты."
        )
    report, best = build_report(rows, metrics, comparisons, example, model, audited_logs)
    meta.update(best=best, audited_logs=audited_logs)
    results = ROOT/"results"
    (results/"defense_summary.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    fields = ("seed","case","variant","status","first","rubric_ok","reproduced","metric","group_weight",
              "effect","p","calls","tokens","usage_missing","seconds","path","error")
    with (results/"defense_episodes.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows[k] for k in sorted(rows))
    (ROOT/"docs/DEFENSE_REPORT.md").write_text(report,encoding="utf-8")
    trace_report = build_trace_report(crossover, rows, breakdown)
    (ROOT/"docs/DEFENSE_TRACE.md").write_text(trace_report,encoding="utf-8")
    print(f"Verified {len(rows)} measured episodes. Report: {ROOT/'docs/DEFENSE_REPORT.md'}")


if __name__=="__main__":
    main()
