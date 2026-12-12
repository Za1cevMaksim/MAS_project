import itertools, random, statistics as st

def inference(log, seed):
    values = [b - a for _, (a, b) in sorted(log["units"].items())]
    effect = st.mean(values)
    if not 2 <= len(values) <= 16:
        raise ValueError("exact inference supports 2..16 independent paired units")
    extreme = sum(abs(sum(d*s for d,s in zip(values, signs))) >= abs(sum(values)) - 1e-10
                  for signs in itertools.product((-1, 1), repeat=len(values)))
    rng = random.Random(seed)
    boot = sorted(st.mean(rng.choices(values, k=len(values))) for _ in range(2000))
    quartiles = st.quantiles(values, n=4, method="inclusive")
    q1, _, q3 = quartiles
    spread = q3 - q1
    unusual = [k for k,(a,b) in log["units"].items()
               if b-a < q1-1.5*spread-1e-10 or b-a > q3+1.5*spread+1e-10]
    return {"effect": effect, "p": extreme / 2**len(values), "ci95": [boot[49], boot[1949]],
            "n_units": len(values), "n_used": log["n_used"], "alpha": 0.05,
            "unit_deltas": values, "iqr_flagged_units": sorted(unusual),
            "leave_one_out_effect_range": [min((sum(values)-v)/(len(values)-1) for v in values),
                                          max((sum(values)-v)/(len(values)-1) for v in values)]}

def test_units(scores,seed):
    if len(scores)<=16:
        s=inference({"units":scores,"n_used":len(scores)},seed)
        return {k:s[k] for k in ("effect","p","ci95","iqr_flagged_units")} | {"test":"exact paired sign flip"}
    rng=random.Random(seed)
    deltas=[b-a for a,b in scores.values()]
    extreme=sum(abs(sum(rng.choice((-1,1))*v for v in deltas))>=abs(sum(deltas))-1e-12 for _ in range(9999))
    draws=sorted(st.mean(rng.choices(deltas,k=len(deltas))) for _ in range(2000))
    q1,_,q3=st.quantiles(deltas,n=4,method="inclusive")
    return dict(effect=st.mean(deltas),p=(1+extreme)/10000,ci95=[draws[49],draws[1949]],
                iqr_flagged_units=[k for k,(a,b) in scores.items() if not q1-1.5*(q3-q1)<=b-a<=q3+1.5*(q3-q1)],
                test="Monte Carlo paired sign flip, 9999 draws")
