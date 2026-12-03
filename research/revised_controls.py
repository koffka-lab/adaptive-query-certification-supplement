"""Full declared grid, public policy interface, three tie rules and budget summaries."""
from budget_game import F, children, make_scalar, product, lru_cache
from certification_policy import CertificationPolicy
from pathlib import Path
import csv,json,hashlib,statistics
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'results'

def evaluator(policy, delta):
    @lru_cache(None)
    def value(q,b):
        if min(q)==0:return F(0)
        def branch(target):
            act=policy.choose(q,b,delta,target);p,u,v=children(q,act);left=b-(target>=0)
            return policy.game.prices[act]+delta*(target==act)+p*value(u,left)+(1-p)*value(v,left)
        return max([branch(-1)]+([branch(0),branch(1)] if b else []))
    return value

def summarize(rows, key):
    g=[(F(r[key])-F(r['optimal']))/F(r[key]) for r in rows]
    return {'instances':len(g),'strict':sum(x>0 for x in g),'ties':sum(x==0 for x in g),'worse':sum(x<0 for x in g),
            'mean_percent':float(100*sum(g)/len(g)),'median_percent':float(100*statistics.median(g)), 'max_percent':float(100*max(g))}

if __name__=='__main__':
    policies={mode+'_'+tie:CertificationPolicy(mode=mode,tie=tie) for mode in ['reactive','one_intervention'] for tie in ['A','B','residual']}
    rows=[]
    for delta in [F(1,2),F(1),F(2)]:
        funcs={key:evaluator(p,delta) for key,p in policies.items()};optimal=make_scalar(delta)
        for q in product(range(1,5),repeat=4):
            for b in [1,2,3]:
                o=optimal(q,b); row={'q':str(q),'budget':b,'surcharge':str(delta),'optimal':str(o)}
                for key,f in funcs.items():
                    val=f(q,b); assert val>=o
                    if key.startswith('one_intervention') and b==1:assert val==o
                    row[key]=str(val)
                rows.append(row)
        print('finished cap',delta,flush=True)
    with (OUT/'revised_policy_comparison.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    summary={key:{'all':summarize(rows,key),'by_budget':{b:summarize([r for r in rows if r['budget']==b],key) for b in [1,2,3]}} for key in policies}
    # Reproduce the preceding implementation's complete A-first costs, not only summary counts.
    old=list(csv.DictReader((OUT/'policy_comparison.csv').open()))
    oldmap={(r['q'],int(r['budget']),r['surcharge']):r for r in old}
    for r in rows:
        x=oldmap[(r['q'],r['budget'],r['surcharge'])]
        assert r['optimal']==x['optimal'] and r['reactive_A']==x['reactive_baseline'] and r['one_intervention_A']==x['receding_one_token']
    result={'summary':summary,'failures':0,'sources':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['revised_controls.py','certification_policy.py','budget_game.py']}}
    (OUT/'revised_controls.json').write_text(json.dumps(result,indent=2));print(json.dumps(summary,indent=2),flush=True)
