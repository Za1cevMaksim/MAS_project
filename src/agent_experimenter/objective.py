"""Ground the business objective in the brief before consulting the table profile."""
import re

from .research import STRING, choice, obj

# (Error to reduce, reference population) -> a supported score.
# Recall and accuracy are complements of the corresponding error rates.
MEASURES = {
    ("missed_positive", "actual_positives"): "recall",
    ("false_alarm", "actual_negatives"): "false_positive_rate",
    ("any_wrong_decision", "all_observations"): "accuracy",
    ("equal_class_error", "each_true_class_separately"): "balanced_accuracy",
}
INTENT = obj(
    denominator=choice(*(population for _, population in MEASURES), "unspecified", "other"),
    error_to_reduce=choice(*(event for event, _ in MEASURES), "unspecified", "other"),
    error_cost_priority=STRING,
)
SELECT = (
    "Choose the numbered passage that states the PRIMARY decision criterion. "
    "A side check or a measure requested for reference is secondary. "
    "If several passages concern the same decision, prefer the one defining what is measured. "
    "For an ambiguous question choose the passage posing it."
)
READ_INTENT = (
    "Interpret the selected primary passage in context. First decide which items are eligible "
    "for the rate within one site. Specify denominator independently of class frequencies: "
    "actual_positives = only items with a verified event/defect; actual_negatives = only verified "
    "event-free/healthy items; all_observations = every inspected item; each_true_class_separately "
    "= compute one rate in each true class then weight the two rates equally. "
    "Then name the primary error: missed_positive = a real event went undetected; false_alarm = "
    "an event-free item was flagged; any_wrong_decision = any wrong answer costs one per item; "
    "equal_class_error = equal weighting of the two class-specific rates. Explain the cost priority. "
    "If no priority or criterion is given use unspecified for both fields. For an explicit objective "
    "outside the listed options use other for the unsupported component."
)


def numbered_passages(observation):
    parts = re.split(r"(?<=[.!?;])[^\S\n]+|\n+", observation.strip())
    return {str(i): part for i, part in enumerate((p.strip() for p in parts if p.strip()), 1)}


def plan_design(query, role, context, schema, instruction):
    brief = context["brief"]
    passages = numbered_passages(brief["observation"])
    selection = query(role, SELECT, {"passages": passages}, obj(passage_id=choice(*passages)))
    passage_id = selection["passage_id"]
    evidence = passages[passage_id]
    evidence_input = dict(primary_passage=evidence, passages=passages)
    truth_column = brief.get("columns", {}).get("truth")
    definition = brief.get("ontology", {}).get(truth_column)
    if definition:
        evidence_input["label_definition"] = definition
    payload = evidence_input
    for attempt in range(2):
        objective = query(role, READ_INTENT, payload, INTENT)
        pair = (objective["error_to_reduce"], objective["denominator"])
        metric = MEASURES.get(pair)
        issues = []
        if metric is None and pair != ("unspecified", "unspecified") and "other" not in pair:
            issues.append(f"{pair[0]} and {pair[1]} are inconsistent. Which items are counted in the denominator of the primary rate?")
        if "other" in pair and not attempt:
            issues.append("confirm that the objective really is unsupported after checking the definitions")
        if not issues:
            break
        if attempt:
            raise ValueError("; ".join(issues))
        payload = evidence_input | dict(previous=objective, contract_errors=issues)
    if "other" in pair:
        raise ValueError(f"requested objective is outside the supported measures: {evidence}")
    objective = objective | dict(passage_id=passage_id, primary_evidence=evidence)

    fields = dict(schema["properties"])
    if metric:
        fields["metric"] = choice(metric)
    else:
        instruction += " State the assumption under which you choose the primary metric."
    planning_input = context | {"research_objective": objective}
    plan_schema = obj(**fields)
    plan = query(role, instruction, planning_input, plan_schema)
    return plan, objective, planning_input, plan_schema
