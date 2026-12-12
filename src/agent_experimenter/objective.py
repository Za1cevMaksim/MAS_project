"""Translate the researcher's primary criterion into a supported statistical estimand."""
import re

from .research import choice, obj

# Criterion names describe the eligible population and what happens inside it.
# The displayed scores express missed/wrong rates as their complements where noted.
CRITERIA = {
    "events_missed_among_real_events": ("missed_positive", "actual_positives", "recall"),
    "false_alerts_among_event_free_items": ("false_alarm", "actual_negatives", "false_positive_rate"),
    "any_error_among_all_items": ("any_wrong_decision", "all_observations", "accuracy"),
    "two_true_classes_weighted_equally": ("equal_class_error", "each_true_class_separately", "balanced_accuracy"),
}
MEASURES = {(event, population): metric for event, population, metric in CRITERIA.values()}
READ_INTENT = (
    "Match the primary research criterion to one option. Pick the passage containing the main goal; "
    "read neighbouring passages for scope. A check for reference or an appendix is secondary. "
    "events_missed_among_real_events: among items confirmed to have the event, count the missed ones "
    "(or equivalently maximize detections among them). "
    "false_alerts_among_event_free_items: among items confirmed NOT to have the event, count the ones "
    "wrongly flagged, rejected, or sent for a check. "
    "any_error_among_all_items: count either wrong decision per item, or count correct decisions per item. "
    "two_true_classes_weighted_equally: calculate two rates by true class, then give the rates equal weight. "
    "unspecified: no primary criterion is given (e.g. 'which model works better?'). "
    "unsupported: a specific criterion outside these definitions, e.g. false alarms among flagged items. "
    "Class imbalance and the kind of secondary check cannot supply a missing primary criterion."
)
NUMERIC_CRITERIA = {
    "equal_group_weight": "equal",
    "equal_record_weight": "by_rows",
}
READ_NUMERIC_INTENT = (
    "Identify the main requested way to aggregate absolute errors of paired numeric predictions. "
    "equal_group_weight means compute MAE within each group, then average the group MAEs equally "
    "regardless of group size. equal_record_weight means each record contributes equally across "
    "the whole table, equivalently weight group MAEs by their number of complete records. "
    "Choose the requested primary aggregation. A secondary slice or sensitivity check is not the main goal. "
    "Use unspecified if neither weighting is defined and unsupported if the requested main measure is not MAE. "
    "Choose the numbered passage that best supports the main criterion."
)
PRIORITY = {
    "missed_positive": "The primary criterion concerns missed events among confirmed events.",
    "false_alarm": "The primary criterion concerns false alerts among confirmed event-free items.",
    "any_wrong_decision": "Both kinds of mistakes count equally per item.",
    "equal_class_error": "The two class-specific rates receive equal weight.",
    "unspecified": "The relative priority of the two kinds of errors was not specified.",
}


def numbered_passages(observation):
    parts = re.split(r"(?<=[.!?;])[^\S\n]+|\n+", observation.strip())
    return {str(i): part for i, part in enumerate((p.strip() for p in parts if p.strip()), 1)}


def criterion_contract(brief):
    numeric = brief.get("task_type") == "numeric"
    options = NUMERIC_CRITERIA if numeric else CRITERIA
    prompt = READ_NUMERIC_INTENT if numeric else READ_INTENT
    return prompt, dict(passage_id=choice(*numbered_passages(brief["observation"])),
                        criterion=choice(*options, "unspecified", "unsupported"))


def read_objective(query, role, brief, roles=None):
    prompt, fields = criterion_contract(brief)
    payload = {"passages": numbered_passages(brief["observation"])}
    truth_column = (roles or brief.get("columns") or {}).get("truth")
    definition = (brief.get("ontology") or {}).get(truth_column)
    if definition:
        payload["label_definition"] = definition
    answer = query(role, prompt, payload, obj(**fields))
    return objective_from_selection(brief, answer)


def objective_from_selection(brief, answer):
    passages = numbered_passages(brief["observation"])
    passage_id = answer["passage_id"]
    criterion = answer["criterion"]
    evidence = passages[passage_id]
    if criterion == "unsupported":
        raise ValueError(f"requested objective is outside the supported measures: {evidence}")
    if brief.get("task_type") == "numeric":
        return dict(passage_id=passage_id, primary_evidence=evidence, criterion=criterion,
                    group_weight=NUMERIC_CRITERIA.get(criterion)), "mae"
    error, population, metric = CRITERIA.get(criterion, ("unspecified", "unspecified", None))
    objective = dict(passage_id=passage_id, primary_evidence=evidence, criterion=criterion,
                     error_to_reduce=error, denominator=population, error_cost_priority=PRIORITY[error])
    return objective, metric


def schema_for_objective(schema, metric, group_weight=None):
    fields = dict(schema["properties"])
    if metric:
        fields["metric"] = choice(metric)
    if group_weight:
        fields["group_weight"] = choice(group_weight)
    return obj(**fields)


def plan_design(query, role, context, schema, instruction, roles=None):
    objective, metric = read_objective(query, role, context["brief"], roles)
    if objective.get("criterion") == "unspecified":
        instruction += " State the assumption under which you choose the unspecified part of the design."
    if context["brief"].get("task_type") == "numeric":
        instruction += " Use MAE and the specified weighting when formulating the research question."
    elif metric:
        instruction += " Use the locked primary metric in the question. Explain the chosen sensitivity metric."
    planning_input = context | {"research_objective": objective}
    plan_schema = schema_for_objective(schema, metric, objective.get("group_weight"))
    plan = query(role, instruction, planning_input, plan_schema)
    return plan, objective, planning_input, plan_schema
