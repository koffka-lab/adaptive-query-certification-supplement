"""Focused, untimed measurement and policy checks for release TCJ-FCI-3.2.1.

Preserves existing benchmark timings. Outputs pre/post-normalization counts,
213 additional labelled-world comparisons, and recorded crossover ranges.
"""
from pathlib import Path
import hashlib
import json
from budget_game import Curve, ExactGame, F, world_value
from certification_policy import CertificationPolicy
from scaling_study import reset
from verify_policy_execution import induced_world_value

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'

def list_counts():
    reset()
    original = Curve.__init__
    stats = dict(constructor_calls=0, max_input_triples=0,
                 max_normalized_pieces=0, cumulative_input_triples=0,
                 cumulative_normalized_pieces=0)
    def observed(self, pieces):
        rows = list(pieces)
        stats['constructor_calls'] += 1
        stats['max_input_triples'] = max(stats['max_input_triples'], len(rows))
        stats['cumulative_input_triples'] += len(rows)
        original(self, rows)
        stats['max_normalized_pieces'] = max(stats['max_normalized_pieces'], len(self.p))
        stats['cumulative_normalized_pieces'] += len(self.p)
    Curve.__init__ = observed
    try:
        result = ExactGame((2, 1)).curve((1, 11, 6, 6), 4)
        stats['root_pieces'] = len(result.p)
    finally:
        Curve.__init__ = original
        reset()
    assert stats == dict(constructor_calls=50873, max_input_triples=156,
                        max_normalized_pieces=109, cumulative_input_triples=268468,
                        cumulative_normalized_pieces=232033, root_pieces=25)
    return dict(q=[1,11,6,6], budget=4, prices=['2','1'], **stats)

def extended_policy_checks():
    cases = []
    for prices in [(F(2,3),F(7,5)), (F(7,5),F(2,3))]:
        policy = CertificationPolicy(prices)
        for q in [(1,4,1,2),(3,1,2,1),(1,2,3,1),(2,2,2,2),(1,1,1,4)]:
            a,b,c,d = q
            m,n,K,t = a+b-1,c+d-1,a+c-1,a-1
            for budget in (0,1,3,7):
                curve = policy.game.curve(q,budget)
                for cap in sorted(set(curve.starts) | {F(1,7), F(4,3), F(7)}):
                    actual = induced_world_value(policy,m,n,K,t,budget,cap)
                    optimum = world_value(m,n,K,t,budget,cap,prices)
                    assert actual == optimum == curve(cap), (prices,q,budget,cap)
                    cases.append(dict(q=q,prices=list(map(str,prices)),budget=budget,
                                      cap=str(cap),induced_cost=str(actual)))
    assert len(cases) == 213
    return cases

def recorded_crossover():
    records = json.loads((OUT/'cap_reuse.json').read_text())['cases']
    rows = []
    for r in (8,16,31):
        x = next(x for x in records if x['q']==[2,2,3,3] and x['requested_caps']==r)
        rows.append(dict(requested_caps=r,
                         curve_range_ms=[1000*min(x['curve_seconds']),1000*max(x['curve_seconds'])],
                         scalar_range_ms=[1000*min(x['grid_seconds']),1000*max(x['grid_seconds'])],
                         ratio_of_medians=x['grid_median']/x['curve_median']))
    return rows

if __name__ == '__main__':
    result = dict(constructor_diagnostic=list_counts(),
                  extended_policy_cases=extended_policy_checks(),
                  recorded_crossover=recorded_crossover(), failures=0)
    result['protocol'] = ('Untimed constructor-input and post-merge curve counts for one declared case; '
        'additional exact policy comparisons under both unequal fractional price orders, '
        'five quota states, budgets 0,1,3,7, root breakpoints and caps 1/7,4/3,7; '
        'crossover ranges derived from existing three-repetition timing records, with no new timings.')
    result['sources'] = {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in
        ['verify_revision_details.py','budget_game.py','certification_policy.py',
         'verify_policy_execution.py','scaling_study.py']}
    result['input_sha256'] = {'cap_reuse.json':hashlib.sha256((OUT/'cap_reuse.json').read_bytes()).hexdigest()}
    (OUT/'revision_detail_checks.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in ('extended_policy_cases','sources')},indent=2))
    print('Additional policy comparisons passed:',len(result['extended_policy_cases']))
