import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

process.on("uncaughtException", (error) => {
  console.error("PRESENTATION_BUILD_ERROR", error?.name, error?.message);
  if (error?.issues) console.error(JSON.stringify(error.issues, null, 2));
  console.error(error?.stack?.split("\n").slice(0, 8).join("\n"));
  process.exit(1);
});
process.on("unhandledRejection", (error) => {
  console.error("PRESENTATION_BUILD_REJECTION", error?.name, error?.message);
  if (error?.issues) console.error(JSON.stringify(error.issues, null, 2));
  console.error(error?.stack?.split("\n").slice(0, 8).join("\n"));
  process.exit(1);
});

const projectDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const resultDir = path.resolve(projectDir, process.argv[2] ?? "results/demo_v3_repeats");
const finalPath = path.resolve(projectDir, process.argv[3] ?? "presentation/output/agent_experimenter_22_oct_v3_audited.pptx");
const buildDir = path.join(projectDir, "presentation", ".build");
const skillDir = "/home/maksim/.codex/plugins/cache/openai-primary-runtime/presentations/26.1015.12040/skills/presentations";
const runtimePython = "/home/maksim/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3";
const runtimeNodeModules = "/home/maksim/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules";
process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES = runtimeNodeModules;
const FONT = "Noto Sans";

const COLORS = {
  ink: "#14213D",
  blue: "#2264DC",
  cyan: "#12A7B5",
  orange: "#F29E4C",
  red: "#D4515C",
  green: "#258A67",
  pale: "#F4F7FB",
  pink: "#FFF4F3",
  gray: "#5C667A",
  line: "#D7DEEA",
  white: "#FFFFFF",
  dark: "#0C1930",
};

function parseCsv(text) {
  const lines = text.trim().split(/\r?\n/);
  const headers = lines[0].split(",");
  return lines.slice(1).map((line) => {
    const values = line.split(",");
    return Object.fromEntries(headers.map((header, index) => [header, values[index]]));
  });
}

function parseJsonl(text) {
  return text.split(/\r?\n/).filter(Boolean).map((line) => JSON.parse(line));
}

const summaries = parseCsv(await fs.readFile(path.join(resultDir, "summary.csv"), "utf8"));
const audit = parseCsv(await fs.readFile(path.join(resultDir, "audit_summary.csv"), "utf8"));
const records = parseJsonl(await fs.readFile(path.join(resultDir, "runs.jsonl"), "utf8"));
const modelName = records.find((record) => record.variant !== "baseline")?.model ?? "не указана";
const sourceRelative = path.relative(projectDir, resultDir);
const auditByVariant = Object.fromEntries(audit.map((row) => [row.variant, row]));
const summaryByVariant = Object.fromEntries(summaries.map((row) => [row.variant, row]));
const single = auditByVariant.single;
const mas = auditByVariant.mas;

function pct(value) {
  return Math.round(Number(value) * 100);
}

function num(value) {
  return Number(value);
}

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(path.dirname(finalPath), { recursive: true });

const artifactUtils = await import(pathToFileURL(path.join(skillDir, "container_tools/artifact_tool_utils.mjs")).href);
const { applyPresentationChartFont, finalizePresentation } = artifactUtils;
const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function addShape(slide, geometry, position, fill = "none", line = "none", radius) {
  const spec = {
    geometry,
    position,
    fill,
    line: line === "none" ? { style: "solid", fill: "none", width: 0 } : line,
  };
  if (radius) spec.borderRadius = radius;
  return slide.shapes.add(spec);
}

function addText(slide, text, position, options = {}) {
  const box = addShape(slide, "textbox", position, options.fill ?? "none", options.line ?? "none", options.radius);
  box.text = text;
  box.text.style = {
    typeface: FONT,
    fontSize: options.fontSize ?? 24,
    bold: options.bold ?? false,
    color: options.color ?? COLORS.ink,
    alignment: options.alignment ?? "left",
    verticalAlignment: options.verticalAlignment ?? "top",
    autoFit: "shrinkText",
  };
  return box;
}

function addTitle(slide, title, number) {
  addText(slide, title, { left: 72, top: 42, width: 1050, height: 52 }, { fontSize: 34, bold: true });
  addText(slide, String(number).padStart(2, "0"), { left: 1160, top: 48, width: 48, height: 28 }, { fontSize: 16, bold: true, color: COLORS.blue, alignment: "right" });
  addShape(slide, "rect", { left: 72, top: 106, width: 1136, height: 2 }, COLORS.line);
}

function addFooter(slide, text = "Агент-экспериментатор • протокол 3.0") {
  addText(slide, text, { left: 82, top: 682, width: 1080, height: 20 }, { fontSize: 10, color: COLORS.gray });
}

function addLabel(slide, text, left, top, color) {
  addShape(slide, "rect", { left, top: top + 3, width: 8, height: 28 }, color);
  addText(slide, text, { left: left + 24, top, width: 360, height: 38 }, { fontSize: 24, bold: true });
}

function addNotes(slide, extra = "") {
  slide.speakerNotes.text = `Источники: ${sourceRelative}/runs.jsonl; ${sourceRelative}/summary.csv; ${sourceRelative}/AUDIT.md; ${sourceRelative}/audit_summary.csv.${extra ? `\n${extra}` : ""}`;
}

// 1. Cover
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.dark;
  addText(slide, "Агент-экспериментатор", { left: 88, top: 184, width: 780, height: 80 }, { fontSize: 50, bold: true, color: COLORS.white });
  addText(slide, "Полный пилот протокола 3.0", { left: 92, top: 294, width: 650, height: 54 }, { fontSize: 29, color: "#C6D3EA" });
  addText(slide, "9 задач × 5 повторов × 3 варианта", { left: 92, top: 418, width: 620, height: 42 }, { fontSize: 22, bold: true, color: "#72D6DF" });
  addShape(slide, "rect", { left: 1006, top: 116, width: 18, height: 470 }, COLORS.blue);
  addShape(slide, "rect", { left: 1048, top: 212, width: 18, height: 374 }, COLORS.cyan);
  addShape(slide, "rect", { left: 1090, top: 330, width: 18, height: 256 }, COLORS.orange);
  addText(slide, "Результаты и аудит корректности", { left: 92, top: 594, width: 620, height: 30 }, { fontSize: 16, color: "#9BAAC4" });
  addNotes(slide);
}

// 2. Task
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Задача проекта", 2);
  addText(slide, "Проект сравнивает способы автоматизировать короткий исследовательский цикл: от постановки гипотез до исполняемого кода и интерпретации численного лога.", { left: 82, top: 142, width: 1110, height: 74 }, { fontSize: 24, color: COLORS.gray });
  addLabel(slide, "Вход", 80, 256, COLORS.blue);
  addText(slide, "Предметная область\nДизайн исследования\nДанные и наблюдение", { left: 104, top: 318, width: 280, height: 150 }, { fontSize: 22 });
  addLabel(slide, "Цикл", 454, 256, COLORS.cyan);
  addText(slide, "H0 и H1\nСтатистический тест\nКод и sandbox\nАнализ результата", { left: 478, top: 318, width: 300, height: 180 }, { fontSize: 22 });
  addLabel(slide, "Выход", 838, 256, COLORS.orange);
  addText(slide, "JSON-контракты\nЛоги попыток\nВремя, память и токены\nИтоговый вывод", { left: 862, top: 318, width: 320, height: 180 }, { fontSize: 22 });
  addText(slide, "Вопрос сравнения: повышает ли разделение ролей надёжность результата и сколько дополнительных ресурсов оно требует?", { left: 82, top: 554, width: 1090, height: 76 }, { fontSize: 25, bold: true, fill: COLORS.pale });
  addFooter(slide);
  addNotes(slide);
}

// 3. Benchmark
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Benchmark протокола 3.0", 3);
  addText(slide, "45 task/repeat-пар для каждого варианта", { left: 82, top: 142, width: 700, height: 42 }, { fontSize: 25, bold: true, color: COLORS.blue });
  const columns = [
    ["5", "Независимые непрерывные", "Положительный эффект\nНет сигнала\nОтрицательный эффект\nДва сценария с выбросами", COLORS.blue],
    ["2", "Парные наблюдения", "Эффект до и после\nОтсутствие эффекта", COLORS.cyan],
    ["2", "Бинарные исходы", "Рост конверсии\nНет различий", COLORS.orange],
  ];
  columns.forEach((item, index) => {
    const left = 82 + index * 380;
    addText(slide, item[0], { left, top: 226, width: 90, height: 70 }, { fontSize: 50, bold: true, color: item[3] });
    addText(slide, item[1], { left, top: 312, width: 330, height: 64 }, { fontSize: 24, bold: true });
    addText(slide, item[2], { left, top: 392, width: 330, height: 150 }, { fontSize: 20, color: COLORS.gray });
  });
  addText(slide, "Для каждого задания: 5 seed, скрытая эталонная разметка и одинаковые лимиты. Итоговая серия содержит 135 записей.", { left: 82, top: 574, width: 1090, height: 66 }, { fontSize: 23, bold: true, fill: COLORS.pale });
  addFooter(slide);
  addNotes(slide);
}

// 4. Variants
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Три варианта", 4);
  const variants = [
    ["Baseline", "Детерминированный reference workflow\nLLM-вызовы: 0\nПроверяет достижимость эталона", COLORS.blue],
    ["Single", "Один агент создаёт методологию и код\nЗатем интерпретирует лог\nРемонт: максимум один", COLORS.cyan],
    ["MAS", "Методолог формирует контракт\nИнженер пишет код\nАналитик читает структурированный лог", COLORS.orange],
  ];
  variants.forEach((item, index) => {
    const left = 78 + index * 390;
    addShape(slide, "rect", { left, top: 164, width: 332, height: 8 }, item[2]);
    addText(slide, item[0], { left: left + 8, top: 214, width: 320, height: 52 }, { fontSize: 30, bold: true, color: item[2] });
    addText(slide, item[1], { left: left + 8, top: 304, width: 320, height: 190 }, { fontSize: 21 });
  });
  addText(slide, "Архитектурное сравнение проводится между single и MAS. Baseline служит референсом и не доказывает превосходство workflow над LLM.", { left: 82, top: 560, width: 1090, height: 78 }, { fontSize: 24, bold: true, fill: COLORS.pale });
  addFooter(slide);
  addNotes(slide);
}

// 5. MAS
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "MAS: роли и контракты", 5);
  const roles = [
    ["1", "Методолог", "study_design\nH0 и H1\ntest_type\nassumptions", COLORS.blue],
    ["2", "Инженер", "Python stdlib\nAST allowlist\nJSON log\nодин ремонт", COLORS.cyan],
    ["3", "Аналитик", "p-value\nнаправление\nустойчивость\nследующий шаг", COLORS.orange],
  ];
  roles.forEach((item, index) => {
    const left = 88 + index * 390;
    addShape(slide, "ellipse", { left, top: 144, width: 58, height: 58 }, item[3]);
    addText(slide, item[0], { left, top: 153, width: 58, height: 40 }, { fontSize: 26, bold: true, color: COLORS.white, alignment: "center" });
    addText(slide, item[1], { left, top: 238, width: 320, height: 52 }, { fontSize: 29, bold: true, color: item[3] });
    addText(slide, item[2], { left, top: 330, width: 320, height: 190 }, { fontSize: 22 });
  });
  addText(slide, "Предположение MAS: узкий контекст каждой роли уменьшит ошибки. Пилот проверяет, перевешивает ли это дополнительные точки отказа.", { left: 82, top: 560, width: 1090, height: 78 }, { fontSize: 23, bold: true, fill: COLORS.pale });
  addFooter(slide);
  addNotes(slide);
}

// 6. Evaluation
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Строгая метрика и постфактум-аудит", 6);
  addLabel(slide, "Заранее заданный final_success", 76, 146, COLORS.red);
  addText(slide, "Требует одновременного прохождения всех контрактов и точного совпадения служебных строк.\n\nSingle: 0/45\nMAS: 0/45", { left: 100, top: 214, width: 470, height: 260 }, { fontSize: 22 });
  addLabel(slide, "Диагностический пересчёт", 664, 146, COLORS.blue);
  addText(slide, "Нормализует эквивалентные названия метрик и тестов, но сохраняет требования к коду, численному выводу и анализу.\n\nSingle: 10/45\nMAS: 3/45", { left: 688, top: 214, width: 490, height: 260 }, { fontSize: 22 });
  addText(slide, "Постфактум E2E помогает найти место отказа, но не заменяет основную метрику. Интервалы по 45 запускам описательные: повторы внутри одной задачи не независимы.", { left: 82, top: 532, width: 1090, height: 94 }, { fontSize: 21, bold: true, color: COLORS.red, fill: COLORS.pink });
  addFooter(slide);
  addNotes(slide, "Правила семантической нормализации описаны в AUDIT.md и реализованы в src/agent_experimenter/audit.py.");
}

// 7. Quality funnel
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Качество падает на этапе интерпретации", 7);
  const categories = ["Методология", "Код выполнен", "Численный вывод", "Анализ лога", "E2E-аудит"];
  const chart = slide.charts.add("bar", {
    position: { left: 76, top: 150, width: 760, height: 440 },
    categories,
    series: [
      { name: "Single, %", values: [pct(single.methodology_semantic_rate), pct(single.execution_final_rate), pct(single.statistical_result_rate), pct(single.analysis_consistent_rate), pct(single.audited_e2e_rate)], fill: COLORS.cyan },
      { name: "MAS, %", values: [pct(mas.methodology_semantic_rate), pct(mas.execution_final_rate), pct(mas.statistical_result_rate), pct(mas.analysis_consistent_rate), pct(mas.audited_e2e_rate)], fill: COLORS.orange },
    ],
    hasLegend: true,
    legend: { position: "bottom" },
    dataLabels: { showValue: true, position: "outEnd" },
    categoryAxis: {},
    valueAxis: { minimumScale: 0, maximumScale: 100, majorGridlines: { style: "solid", fill: COLORS.line, width: 1 } },
  });
  applyPresentationChartFont(chart, { fontFamily: FONT });
  addText(slide, "Single", { left: 866, top: 168, width: 280, height: 42 }, { fontSize: 27, bold: true, color: COLORS.cyan });
  addText(slide, "Методология 45/45\nКод 45/45\nАнализ согласован 13/45\nE2E 10/45", { left: 866, top: 226, width: 310, height: 160 }, { fontSize: 21 });
  addText(slide, "MAS", { left: 866, top: 420, width: 280, height: 42 }, { fontSize: 27, bold: true, color: COLORS.orange });
  addText(slide, "Методология 24/45\nКод 41/45\nАнализ согласован 12/45\nE2E 3/45", { left: 866, top: 478, width: 310, height: 160 }, { fontSize: 21 });
  addFooter(slide, `Источник: ${sourceRelative}/audit_summary.csv`);
  addNotes(slide);
}

// 8. Cost and reliability
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "MAS потребовал больше ресурсов и ремонтов", 8);
  addText(slide, "Токены, тыс.", { left: 90, top: 144, width: 420, height: 36 }, { fontSize: 23, bold: true });
  const tokenChart = slide.charts.add("bar", {
    position: { left: 82, top: 188, width: 500, height: 300 },
    categories: ["Single", "MAS"],
    series: [{ name: "тыс. токенов", values: [Math.round(num(summaryByVariant.single.total_tokens) / 100) / 10, Math.round(num(summaryByVariant.mas.total_tokens) / 100) / 10], fill: COLORS.blue }],
    hasLegend: false,
    dataLabels: { showValue: true, position: "outEnd" },
    categoryAxis: {},
    valueAxis: { minimumScale: 0, majorGridlines: { style: "solid", fill: COLORS.line, width: 1 } },
  });
  applyPresentationChartFont(tokenChart, { fontFamily: FONT });
  addText(slide, "Полное время, мин.", { left: 684, top: 144, width: 420, height: 36 }, { fontSize: 23, bold: true });
  const timeChart = slide.charts.add("bar", {
    position: { left: 676, top: 188, width: 500, height: 300 },
    categories: ["Single", "MAS"],
    series: [{ name: "минуты", values: [Math.round(num(summaryByVariant.single.total_time_s) / 6) / 10, Math.round(num(summaryByVariant.mas.total_time_s) / 6) / 10], fill: COLORS.orange }],
    hasLegend: false,
    dataLabels: { showValue: true, position: "outEnd" },
    categoryAxis: {},
    valueAxis: { minimumScale: 0, majorGridlines: { style: "solid", fill: COLORS.line, width: 1 } },
  });
  applyPresentationChartFont(timeChart, { fontFamily: FONT });
  addText(slide, "Single: 3 ремонта, все успешны; код выполнен 45/45.   MAS: 16 ремонтов, 12 успешны; код выполнен 41/45.", { left: 82, top: 530, width: 1090, height: 72 }, { fontSize: 23, bold: true, fill: COLORS.pale });
  addText(slide, "MAS: +80% токенов и +50% времени относительно single", { left: 82, top: 618, width: 1090, height: 38 }, { fontSize: 22, bold: true, color: COLORS.red, alignment: "center" });
  addFooter(slide, `Источник: ${sourceRelative}/summary.csv и audit_summary.csv`);
  addNotes(slide);
}

// 9. Findings
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Что работало и что нужно исправить", 9);
  addLabel(slide, "Подтверждено", 76, 144, COLORS.green);
  addText(slide, "135 записей, 5 seed и полная стоимость сохранены.\n\nSingle выполнил код во всех 45 запусках.\n\nОсновное решение по p-value корректно в 44/45 single и 41/41 выполненных MAS.\n\nВнешние runtime и peak memory заполнены.", { left: 100, top: 204, width: 510, height: 280 }, { fontSize: 20 });
  addLabel(slide, "Критические дефекты", 660, 144, COLORS.red);
  addText(slide, "Аналитик часто записывает reject_h0 при p > 0.05.\n\nMAS выбрал неверный дизайн теста в 21/45 методологий.\n\nBootstrap CI имеет нулевую ширину в 44/45 single и 35/41 выполненных MAS.\n\nСтрогий evaluator создаёт ложные отказы по названиям полей.", { left: 684, top: 204, width: 500, height: 300 }, { fontSize: 20 });
  addText(slide, "Следующая итерация: нормализовать допустимые названия, независимо пересчитывать статистику, проверять согласованность conclusion с p-value и повторить ту же замороженную матрицу.", { left: 82, top: 540, width: 1090, height: 92 }, { fontSize: 23, bold: true, fill: COLORS.pale });
  addFooter(slide);
  addNotes(slide, "Числа p-value correctness получены прямой проверкой experiment_log относительно expected_conclusion. Они диагностические и не заменяют final_success.");
}

// 10. Contribution
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.white;
  addTitle(slide, "Личный вклад команды на 22 октября", 10);
  const people = [
    ["Участник 1", "34%", "Постановка темы\nBenchmark: 9 задач и 3 дизайна\nКритерии успеха\nBaseline reference", COLORS.blue],
    ["Участник 2", "33%", "Single-agent и LM Studio client\nSandbox и внешние метрики\nПовторы и unit-тесты", COLORS.cyan],
    ["Участник 3", "33%", "MAS и JSON-контракты\nАудит результатов\nОтчёт и презентация", COLORS.orange],
  ];
  people.forEach((item, index) => {
    const left = 76 + index * 390;
    addShape(slide, "rect", { left, top: 164, width: 328, height: 8 }, item[3]);
    addText(slide, item[0], { left, top: 204, width: 240, height: 44 }, { fontSize: 27, bold: true, color: item[3] });
    addText(slide, item[1], { left: left + 248, top: 204, width: 80, height: 44 }, { fontSize: 27, bold: true, color: item[3], alignment: "right" });
    addText(slide, item[2], { left, top: 292, width: 328, height: 190 }, { fontSize: 21 });
  });
  addText(slide, "Перед показом заменить “Участник” на имена и оставить только фактически выполненные задачи.", { left: 82, top: 554, width: 1090, height: 70 }, { fontSize: 23, bold: true, color: COLORS.red, fill: COLORS.pink });
  addFooter(slide);
  addNotes(slide);
}

const previewDir = path.join(buildDir, "previews");
await fs.mkdir(previewDir, { recursive: true });
for (const [index, slide] of presentation.slides.items.entries()) {
  const png = await presentation.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(path.join(previewDir, `slide-${String(index + 1).padStart(2, "0")}.png`), new Uint8Array(await png.arrayBuffer()));
}
const montage = await presentation.export({ format: "webp", montage: true });
await fs.writeFile(path.join(buildDir, "montage.webp"), new Uint8Array(await montage.arrayBuffer()));

const candidatePath = path.join(buildDir, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);
const requirements = {
  explicitTotalSlideCount: 10,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [7, 8],
  materializeLiteralChartWorkbooks: true,
  nativeChartTargetApplication: "powerpoint",
};
await finalizePresentation({
  ...requirements,
  workspaceDir: projectDir,
  candidatePath,
  finalPath,
  pythonExecutable: runtimePython,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit"],
  fontPolicy: { basis: "design", families: [FONT] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, `${path.basename(finalPath)}.validation.json`),
});

console.log(JSON.stringify({ finalPath, previewDir, montage: path.join(buildDir, "montage.webp") }, null, 2));
