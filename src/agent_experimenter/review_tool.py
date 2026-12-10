"""Public arithmetic evidence. No imports from the private case evaluator."""
import math
import statistics


def example_check(case, plan):
    # These are the public worked examples, not the experiment's hidden observations.
    if case == "retail2018":
        truth, prediction = [8,12], [7,9]
        errors = [abs(y-p) for y,p in zip(truth,prediction)]
        scores = {"mae":statistics.mean(errors)}
        evidence = {"truth":truth,"prediction":prediction,"absolute_errors":errors,
                    "input_shape":"ordered months within each territory; evaluated month by month in 2018"}
    elif case == "inspection":
        recalls = [9/9,0/1]
        scores = {"accuracy":9/10,"balanced_accuracy":statistics.mean(recalls)}
        evidence = {"correct_by_class":[9,0],"counts_by_class":[9,1],"recall_by_class":recalls}
    else:
        groups = {"unequal_panel":[[1,1,1],[5]], "heldout_panel":[[2,2],[8]]}[case]
        scores = {"pool_rows":statistics.mean(x for g in groups for x in g),
                  "rows_then_sites":statistics.mean(statistics.mean(g) for g in groups)}
        evidence = {"absolute_errors_by_site":groups}
    key = plan["aggregation"] if case in ("unequal_panel","heldout_panel") else plan["metric"]
    problems = []
    if key in scores and not math.isclose(plan["example_score"],scores[key],abs_tol=1e-8):
        problems.append("The reported number differs from the arithmetic for the selected rule.")
    if plan["aggregation"]=="classes_then_factories" and plan["metric"]=="accuracy":
        problems.append("Equal class weighting within each factory is inconsistent with ordinary pooled accuracy.")
    if plan["aggregation"]=="rows_then_sites" and plan["independent_unit"]!="site":
        problems.append("The named site aggregation uses a different grouping identifier from independent_unit.")
    if plan["evaluation"]=="heldout_records" and plan["observation_unit"]!="record":
        problems.append("The named held-out record design differs from the plan's observation_unit. Recheck the brief.")
    return dict(public_example=evidence, scores_by_rule=scores, internal_conflicts=problems)
