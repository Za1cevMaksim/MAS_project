import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const input = path.resolve(root, process.argv[2] ?? "results/defense_summary.json");
const output = path.resolve(root, process.argv[3] ?? "presentation/output/agent_experimenter_13_dec.pptx");
const build = path.join(root, "presentation", ".build-defense");
const tools = process.env.PRESENTATIONS_SKILL_DIR;
const python = process.env.PRESENTATIONS_PYTHON;
if (!tools || !python) {
  throw new Error("Set PRESENTATIONS_SKILL_DIR and PRESENTATIONS_PYTHON to the local presentation runtime.");
}
const helper = (file) => path.join(tools, "container_tools", file);
const { finalizePresentation, makeSpeakerNotesParagraphs } =
  await import(pathToFileURL(helper("artifact_tool_utils.mjs")).href);
const { defineLayoutSlot, fillLayoutSlot } =
  await import(pathToFileURL(helper("native_layout_slots.mjs")).href);

const data = JSON.parse(await fs.readFile(input, "utf8"));
const font = "Noto Sans";
const c = {
  dark: "#0C1930", ink: "#14213D", muted: "#4F6076", blue: "#2264DC",
  teal: "#057E88", azure: "#72D6DF", orange: "#EF9F52",
  white: "#FFFFFF", pale: "#F3F6FB", line: "#DAE3EF", bluePale: "#E6F3F9",
};
const labels = {
  baseline: "Фиксированный workflow", single: "Single",
  mas: "Последовательная MAS", mas_review: "MAS с рецензентом",
  mas_review_no_handoff: "MAS без передачи плана",
};
const goals = {
  equal_group_weight: "Равный вес групп", equal_record_weight: "Равный вес наблюдений",
  events_missed_among_real_events: "Пропуски среди реальных событий",
  false_alerts_among_event_free_items: "Ложные тревоги среди отрицательных",
  any_error_among_all_items: "Ошибки среди всех наблюдений",
  two_true_classes_weighted_equally: "Равный вес двух классов",
  unspecified: "Критерий оставлен открытым", unsupported: "Критерий вне схемы",
};
const number = (value, digits = 0) => new Intl.NumberFormat("ru-RU", {
  minimumFractionDigits: digits, maximumFractionDigits: digits,
}).format(value);
const count = (n, m) => `${n}/${m}`;
const bounds = (left, top, width, height) => ({ left, top, width, height });
const zeroLine = { fill: "none", width: 0 };
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const master = deck.masters.add("Агент-экспериментатор");
const layout = deck.layouts.add("Основной слайд");
layout.setParentLayoutId(master.id);

function typography(size, options = {}) {
  return {
    typeface: font, fontSize: `${size}pt`, color: c.ink, insets: 0, autoFit: "none",
    verticalAlignment: "top", ...options,
  };
}
const titleSlot = defineLayoutSlot(layout, {
  name: "Заголовок", type: "title", index: 0, position: bounds(72, 50, 1136, 62),
  style: typography(32, { bold: true }),
});
const subtitleSlot = defineLayoutSlot(layout, {
  name: "Подзаголовок", type: "subtitle", index: 1, position: bounds(72, 121, 1136, 78),
  style: typography(18, { color: c.muted }),
});

function txt(slide, value, left, top, width, height, size, options = {}) {
  const shape = slide.shapes.add({
    name: value.split("\n")[0].slice(0, 68),
    geometry: "textbox", position: bounds(left, top, width, height), fill: "none", line: zeroLine,
  });
  shape.text = value;
  shape.text.style = typography(size, options);
  return shape;
}

function bar(slide, left, top, width, height, fill) {
  slide.shapes.add({ geometry: "rect", position: bounds(left, top, width, height), fill, line: zeroLine });
}

function page(headline, subtitle) {
  const slide = deck.slides.add({ layoutId: layout.id });
  slide.background.fill = c.white;
  fillLayoutSlot(slide, titleSlot, headline);
  fillLayoutSlot(slide, subtitleSlot, subtitle.replace(/\.$/, ""));
  return slide;
}

function notes(slide, cues, sources) {
  slide.speakerNotes.text = makeSpeakerNotesParagraphs({ cues, sources });
}

function finding(slide, value, top = 574, height = 86) {
  bar(slide, 72, top, 1136, height, c.pale);
  bar(slide, 72, top, 5, height, c.teal);
  txt(slide, value, 94, top + 16, 1090, height - 23, 18, { bold: true });
}

function labeled(slide, title, paragraph, left, top, width, height) {
  txt(slide, title, left, top, width, 36, 20, { bold: true, color: c.teal });
  txt(slide, paragraph, left, top + 49, width, height, 17.5);
}

{
  const slide = deck.slides.add();
  slide.background.fill = c.dark;
  bar(slide, 1002, 103, 18, 497, c.blue);
  bar(slide, 1045, 194, 18, 406, c.azure);
  bar(slide, 1088, 316, 18, 284, c.orange);
  txt(slide, "Агент-экспериментатор", 84, 182, 911, 90, 43, { bold: true, color: c.white });
  txt(slide, "От исследовательского вопроса\nдо воспроизводимого вывода", 88, 303, 800, 102, 27, {
    color: "#CBDAEC",
  });
  txt(slide, "Защита проекта · 13 декабря 2026", 88, 560, 800, 40, 17.5, { color: c.azure });
  notes(slide, [
    "Покажите короткий исследовательский цикл на парных прогнозах. Затем сравните четыре способа пройти этот цикл.",
    "Обе серии и программные артефакты приложены к комплекту.",
  ], ["README.md", "docs/DEFENSE_REPORT.md"]);
}

{
  const slide = page("Что автоматизируем", "Исследователь сравнивает прогнозы действующей системы и кандидата.");
  labeled(slide, "Постановка и данные",
    "Текст задачи, словарь колонок, исходы и парные прогнозы обеих систем.",
    72, 231, 323, 152);
  labeled(slide, "План и эксперимент",
    "Система фиксирует метрику, H₀ и H₁, затем генерирует проверяемую функцию расчёта.",
    457, 231, 330, 165);
  labeled(slide, "Лог и вывод",
    "Расчёт даёт эффект, интервал и p. Отчёт поясняет ограничения и следующий шаг.",
    842, 231, 339, 165);
  txt(slide, "→", 405, 292, 35, 44, 21, { color: c.muted });
  txt(slide, "→", 792, 292, 35, 44, 21, { color: c.muted });
  finding(slide, "Зачёт требует верной метрики и агрегации, правильного вывода и воспроизводимого лога.");
  notes(slide, [
    "Baseline внутри исследования — уже действующая система прогнозирования. Фиксированный workflow в таблице архитектур — отдельный контроль.",
    "Оркестратор хранит постановку, профиль данных, версии плана, программу, лог и трассу. Недоступность истинной метки останавливает расчёт.",
    "H₀ утверждает, что агрегированная разность метрики равна нулю. H₁ допускает оба направления. Уровень значимости 0,05.",
  ], ["docs/DEFENSE_REPORT.md", "src/agent_experimenter/open_study.py"]);
}

{
  const slide = page("Четыре способа пройти один цикл", "Один оценщик и общий исполнитель для всех вариантов.");
  const rows = [
    ["Фиксированный workflow", "Детерминированный выбор метрики и расчёт без LLM."],
    ["Single", "Один агент формирует план, сам его проверяет, пишет код и читает лог."],
    ["Последовательная MAS", "Методолог передаёт JSON инженеру. Аналитик получает численный лог."],
    ["MAS с рецензентом", "Отдельный рецензент сверяет критерий с исходным текстом и возвращает замечания автору."],
  ];
  rows.forEach(([label, explanation], i) => {
    const top = 213 + i * 91;
    if (i > 0) bar(slide, 72, top, 1136, 1, c.line);
    txt(slide, label, 72, top + 15, 329, 54, 18, { color: i === 3 ? c.teal : c.ink, bold: true });
    txt(slide, explanation, 425, top + 15, 779, 63, 17.5);
  });
  txt(slide, "Контракт инженера задаёт функцию, численный валидатор возвращает ошибку для одной правки.",
    72, 601, 1136, 62, 16, { color: c.muted });
  notes(slide, [
    "Методолог читает основной критерий, затем формулирует план с использованием агрегированного профиля.",
    "MAS с рецензентом использует отдельный запрос и структурированное обсуждение. При замечаниях появляется новая версия плана со схемой, привязанной к уточнённому критерию.",
    "Single выполняет те же стадии идентичностью researcher. Контроль формата и численный ремонт есть у всех LLM-вариантов.",
  ], ["src/agent_experimenter/open_study.py", "docs/DEFENSE_REPORT.md"]);
}

{
  const slide = page("Четыре задачи на двух таблицах", "Вопрос исследователя определяет формулу расчёта и единицу веса.");
  bar(slide, 625, 221, 1, 293, c.line);
  labeled(slide, "Библиотека · классификация",
    "Доля ложных перепроверок среди читаемых страниц.\n\nПолнота обнаружения среди нечитаемых страниц.",
    72, 224, 505, 225);
  labeled(slide, "Транспорт · числовой прогноз",
    "MAE с равным весом маршрутов.\n\nMAE с равным весом рейсов.",
    671, 224, 507, 225);
  finding(slide, `Один Qwen 27B · seed ${data.seeds.join(" и ")} · 2500 токенов на запрос · ${data.episodes} эпизодов`);
  notes(slide, [
    "В каждой таблице неизменны исходы и прогнозы. Меняется исследовательский вопрос. Поэтому успех требует понять знаменатель или агрегацию.",
    "На транспорте смена весов меняет знак наблюдаемого эффекта. При обоих способах агрегации сравнение остаётся парным по маршрутам.",
    "Восемь эпизодов на конфигурацию — повторения четырёх постановок. Синтетические таблицы и маленький объём ограничивают обобщение.",
    "Температура 0,1. Тайм-аут 240 секунд на один запрос. Серии выполнялись последовательно на одной машине.",
  ], ["benchmark/cross_domain/rubric.json", ...data.seeds.map((seed) => `results/defense_qwen_${seed}/matrix.json`)]);
}

{
  const slide = page("Результаты эксперимента", "Зачёт по внешней рубрике. Время и токены за восемь эпизодов каждой конфигурации.");
  const values = [
    ["Конфигурация", "Сразу", "Итог", "Время, с", "Токены", "Усл. ₽/зачёт"],
    ...data.metrics.map((m) => [
      labels[m.variant], count(m.first, m.n), count(m.success, m.n), number(m.seconds, 1),
      number(m.tokens), m.indicative_cost === null ? "—" : number(m.indicative_cost, 3),
    ]),
  ];
  const widths = [375, 108, 108, 159, 170, 216];
  const table = slide.tables.add({
    rows: values.length, columns: widths.length, left: 72, top: 220, width: 1136, height: 318,
    columnWidths: widths, values,
  });
  table.styleOptions = { headerRow: false, bandedRows: false };
  table.borders.assign({ style: "solid", fill: c.line, width: 1 });
  values.forEach((row, i) => {
    table.rows[i].height = 53;
    const winner = i > 0 && data.metrics[i - 1].variant === data.best.variant;
    const fill = i === 0 ? c.dark : winner ? c.bluePale : i % 2 ? c.white : c.pale;
    table.cells.block({row: i, column: 0, rowCount: 1, columnCount: widths.length}).assign({
      fill, margins: { left: 14, right: 14, top: 4, bottom: 4 }, anchor: "middle",
    });
    row.forEach((_, j) => {
      table.getCell(i, j).text.style = {
        typeface: font, fontSize: "16.5pt", color: i === 0 ? c.white : c.ink,
        bold: i === 0 || winner, alignment: j === 0 ? "left" : "right",
      };
    });
  });
  txt(slide, `Условная ставка ${data.cost_rate} ₽/млн токенов. Стоимость включает неудачные попытки.\nПрямой счёт за локальный API составил 0 ₽.`,
    72, 584, 1136, 78, 16, { color: c.muted });
  notes(slide, [
    "Первичный успех засчитывается до исправлений формата, плана или программы. Последний столбец делит общий расход всех попыток на количество итоговых зачётов.",
    "В условную стоимость не включены электроэнергия и оборудование. Затраты фиксированного workflow по токенам равны нулю.",
    `Пропущенных значений usage в ответах API в этой матрице: ${data.metrics.reduce((n, m) => n + m.missing_usage, 0)}.`,
  ], ["results/defense_episodes.csv", "results/defense_summary.json", "docs/DEFENSE_REPORT.md"]);
}

{
  const slide = page("Две абляции MAS", "Контроль — MAS с рецензентом. В каждой паре совпадают задача и seed.");
  const names = ["Отключили рецензирование плана", "Отключили передачу плана инженеру"];
  const treatments = [
    "Последовательная MAS принимает план методолога. Инженер по-прежнему получает план и постановку.",
    "Рецензент остаётся. Инженер получает схему функции и выбранную метрику.",
  ];
  data.comparisons.forEach((a, i) => {
    const top = 221 + i * 190;
    if (i > 0) bar(slide, 72, top, 1136, 1, c.line);
    txt(slide, names[i], 72, top + 16, 636, 40, 20, { bold: true });
    txt(slide, treatments[i], 72, top + 70, 650, 104, 17);
    txt(slide, `${a.improved} / ${a.worsened} / ${a.tied}`, 757, top + 21, 430, 63, 29, {
      color: c.teal, bold: true,
    });
    txt(slide, "Полная MAS лучше / отключение лучше / ничья",
      757, top + 91, 435, 75, 15.5, { color: c.muted });
  });
  notes(slide, [
    "Счёт в каждом сравнении состоит из числа пар, выигранных полной MAS, числа пар, выигранных при отключённом механизме, и совпадений.",
    "В первом опыте меняем узел рецензирования и ветку исправления по рецензии. Во втором убираем только brief и plan из запроса инженеру. Все прочие этапы остаются.",
    "Нулевой эффект по зачёту на этих задачах допускает различия во времени, числе вызовов или внутренней траектории.",
  ], ["docs/DEFENSE_REPORT.md", "docs/DEFENSE_TRACE.md", "results/defense_summary.json"]);
}

{
  const example = data.example;
  const trip = example.weight === "by_rows";
  const weight = trip ? "каждому рейсу" : "каждому маршруту";
  const slide = page("Демонстрация на прогнозе прибытия",
    `${labels[example.variant]} · seed ${example.seed} · MAE с одинаковым весом ${trip ? "рейсов" : "маршрутов"}`);
  labeled(slide, "Вход",
    "Маршрут R02, рейс 0\nФакт 20 минут\nBaseline 26 · кандидат 18",
    72, 212, 325, 151);
  labeled(slide, "Решение методолога",
    `Одинаковый вес ${weight}. Сравнение парное по маршрутам.`,
    456, 212, 333, 128);
  const delta = `${example.effect >= 0 ? "+" : "−"}${number(Math.abs(example.effect), 2)}`;
  labeled(slide, "Результат расчёта",
    `Δ MAE = ${delta} мин.\np = ${number(example.p, 3)}`,
    841, 212, 359, 128);
  bar(slide, 72, 445, 1136, 133, c.dark);
  txt(slide, "./run.sh defense-demo", 97, 468, 1060, 43, 21, { bold: true, color: c.azure });
  txt(slide, "Сохранённый эксперимент выполняется, его JSON сверяется с измеренным логом.",
    97, 518, 1060, 48, 16, { color: c.white });
  notes(slide, [
    `Откройте benchmark/cross_domain/${example.case}.json и прочтите главную фразу постановки.`,
    `В сохранённый план попал фрагмент «${example.evidence}».`,
    "Запустите команду. Скрипт покажет выбор, MAE обеих моделей, интервал и p, затем подтвердит точное воспроизведение.",
    "Знак эффекта — кандидат минус действующая система. Формальный вывод берётся из лога.",
  ], [example.data, `${example.path}/plan.json`, `${example.path}/log.json`, "docs/DEFENSE_DEMO.md"]);
}

{
  const trace = data.trace;
  const [full, other] = trace.breakdown;
  const slide = page("Разбор пары трасс", `${data.cases[trace.case]}, seed ${trace.seed}. Сопоставляем решения и итог по рубрике.`);
  bar(slide, 625, 212, 1, 348, c.line);
  [full, other].forEach((item, i) => {
    const left = [72, 672][i];
    txt(slide, item.name, left, 213, 522, 43, 19.5, { bold: true, color: i ? c.ink : c.teal });
    txt(slide, `Первый критерий\n${goals[item.initial_goal] ?? "—"}`, left, 280, 515, 87, 17);
    txt(slide, `Критерий в плане\n${goals[item.final_goal] ?? "—"}`, left, 381, 515, 86, 17);
    const outcome = item.p == null ? item.verdict : `${item.metric} · ${item.groups} групп · p = ${number(item.p, 5)}`;
    txt(slide, outcome, left, 474, 515, 43, 16, { bold: true });
    txt(slide, `${item.verdict === "зачёт" ? "Зачёт" : "Рубрика не пройдена"} · вызовов ${item.calls}`,
      left, 517, 515, 39, 15, { color: c.muted });
  });
  const traceFinding = trace.finding ?? (trace.different ?
    "На одинаковых данных изменение механизма повлияло на полный зачёт." :
    "Одинаковый зачёт может скрывать разные решения и затраты по этапам.");
  finding(slide, traceFinding, 581, 84);
  notes(slide, [
    ...trace.breakdown.map((item) => `${item.name}. Стадия инженера получила поля ${item.engineer_context.join(", ") || "—"}. Итог — ${item.verdict}.`),
    ...trace.breakdown.flatMap((item) => item.review_notes.map((entry) => `Рецензия на ${entry.field}. ${entry.reason}`)),
    ...trace.breakdown.filter((item) => item.error).map((item) => `${item.name}. ${item.error.split("\n")[0]}`),
    "Подробные этапы, ссылки на запросы и причины остановки вынесены в разбор трасс.",
  ], ["docs/DEFENSE_TRACE.md", ...trace.breakdown.map((item) => `${item.path}/trace.json`)]);
}

{
  const best = data.best;
  const slide = page("Выбор архитектуры и границы", "Сначала сравниваем итоговый зачёт, затем токены на успешную задачу.");
  bar(slide, 625, 212, 1, 333, c.line);
  labeled(slide, labels[best.variant],
    `${count(best.success, best.n)} зачётов и ${number(best.tokens_per_success)} токенов на зачёт. Выбор относится к четырём измеренным постановкам.`,
    72, 217, 490, 190);
  labeled(slide, "6 проверок безопасности",
    "Проверили разрешённый код, запрет стороннего импорта, неверный JSON, тайм-аут, подмену чисел и отсутствие истинной метки.",
    672, 217, 506, 200);
  finding(slide, "Следующий опыт — закрепить знаменатель и единицу веса в контракте и проверить на новых таблицах.");
  notes(slide, [
    "Ограничения исполнения включают проверку AST, временный рабочий каталог, сокращённое окружение, лимиты времени, адресного пространства и размера файла.",
    "Тесты подтверждают отдельные защитные свойства учебного runner. Для публичной обработки недоверенного кода требуется изоляция на уровне ОС.",
    "Четыре постановки и два seed дают наблюдения о поведении на этих задачах. На новых таблицах в следующем опыте можно сравнить точность выбора контракта и полный зачёт до и после изменения.",
  ], ["docs/DEFENSE_REPORT.md", "results/defense_security/checks.json"]);
}

{
  const slide = page("Личный вклад", "Распределение работы между тремя участниками команды.");
  const members = [
    ["Участник 1", "Подготовил задачи и рубрику.\n\nРеализовал фиксированный workflow."],
    ["Участник 2", "Реализовал Single и контракт запуска.\n\nНастроил логирование и проверку исполнения."],
    ["Участник 3", "Собрал обе MAS и контракты обмена.\n\nПровёл абляции и разобрал трассы."],
  ];
  members.forEach(([title, detail], i) => {
    const left = 72 + 386 * i;
    bar(slide, left, 222, 326, 4, [c.blue, c.teal, c.orange][i]);
    labeled(slide, title, detail, left, 261, 332, 235);
  });
  notes(slide, [
    "Каждый участник называет свой компонент и показывает соответствующий результат в архиве.",
  ], []);
}

await fs.mkdir(build, { recursive: true });
await fs.mkdir(path.dirname(output), { recursive: true });
const staging = await fs.mkdtemp(path.join(build, "pptx-"));
const candidate = path.join(staging, "candidate.pptx");
await (await PresentationFile.exportPptx(deck)).save(candidate);
await finalizePresentation({
  workspaceDir: root, candidatePath: candidate, finalPath: output, pythonExecutable: python,
  receiptPath: path.join(staging, "validation.json"),
  integrityValidatorPath: helper("inspect_presentation_package_integrity.py"),
  layoutValidatorPath: helper("inspect_presentation_layout_geometry.py"),
  explicitTotalSlideCount: 10, requiredNativeTableOwnerSlides: [5],
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--require-native-table-slide", "5"],
  fontPolicy: { basis: "design", families: [font] },
  verifyArtifactToolImport: true,
});
console.log(output);
