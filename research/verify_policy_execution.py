"""Evaluate the executable record-level policy with independent labelled posteriors."""
from certification_policy import CertificationPolicy
from budget_game import F, product, world_value, ExactGame, children
from pathlib import Path
from collections import Counter
import json,hashlib,time
ROOT=Path(__file__).resolve().parent;counts=Counter();t0=time.perf_counter();cases=[]

def induced_world_value(policy,m,n,K,t,b,delta):
    worlds=tuple(w for w in range(1<<(m+n)) if w.bit_count()==K)
    maskA=(1<<m)-1;cache={}
    def solve(ws,session):
        answers={(w&maskA).bit_count()<=t for w in ws}
        verdict=session.verdict()
        if len(answers)==1:
            assert verdict==next(iter(answers));assert session.query() is None
            cert=session.certificate();assert cert['accepts_subgroup_threshold']==verdict
            assert len({x[0] for x in cert['observations']})==len(cert['observations'])
            for w in ws:
                assert all(((w>>rec)&1)==label for rec,act,label,target,cost in cert['observations'])
            counts['terminal_certificate_checks']+=1
            counts['accept_certificates' if verdict else 'reject_certificates']+=1
            return F(0)
        assert verdict is None
        key=(ws,session.remaining_A,session.remaining_B,session.total,session.cutoff,session.budget)
        if key in cache:return cache[key]
        counts['nonterminal_posterior_states']+=1
        values=[]
        for target in [-1]+([0,1] if session.budget else []):
            record=session.query(target);assert record in session.remaining_A+session.remaining_B
            scores,_=policy.scores(session.quota(),session.budget,session.cap,target)
            if scores[0]==scores[1]:
                counts['response_ties']+=1
                if delta>0:counts['positive_cap_response_ties']+=1
            act=0 if record<m else 1
            value=policy.game.prices[act]+delta*(target==act)
            for label in (0,1):
                sub=tuple(w for w in ws if ((w>>record)&1)==label)
                if sub:
                    after=session.observe(record,label,target)
                    assert after.budget==session.budget-(target>=0)
                    assert after.history[-1][4]==policy.game.prices[act]+delta*(target==act)
                    value+=F(len(sub),len(ws))*solve(sub,after)
                    counts['executed_observation_edges']+=1
            values.append(value)
        result=max(values);cache[key]=result;return result
    return solve(worlds,policy.session(m,n,K,t,b,delta))

if __name__=='__main__':
    domain=[q for q in product(range(1,4),repeat=4) if sum(q)<=7]+[(1,4,2,2)]
    for prices in [(F(1),F(1)),(F(2),F(1))]:
        policy=CertificationPolicy(prices)
        for q in domain:
            a,bq,c,d=q;m=a+bq-1;n=c+d-1;K=a+c-1;t=a-1
            for b in range(4):
                curve=policy.game.curve(q,b)
                caps=sorted(set([F(0),F(1,2),F(1),F(2),curve.starts[-1]+1]+list(curve.starts)+[(x+y)/2 for x,y in zip(curve.starts,curve.starts[1:])]))
                for delta in caps:
                    actual=induced_world_value(policy,m,n,K,t,b,delta)
                    independent_optimum=world_value(m,n,K,t,b,delta,prices)
                    assert actual==independent_optimum==curve(delta),(q,b,delta,actual,independent_optimum)
                    counts['root_policy_value_comparisons']+=1
                    if delta in curve.starts:counts['root_breakpoint_comparisons']+=1
                    cases.append({'q':q,'prices':list(map(str,prices)),'budget':b,'cap':str(delta),'induced_cost':str(actual)})
            for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:getattr(ExactGame,name).cache_clear()
        print('verified prices',prices,dict(counts),flush=True)
    # Initially decided problems produce a verdict without a query.
    p=CertificationPolicy()
    for m,n,K,t,answer in [(2,3,0,0,True),(2,3,5,0,False),(0,3,1,0,True),(2,0,1,0,False)]:
        session=p.session(m,n,K,t,2,1);assert session.query() is None;assert session.certificate()['accepts_subgroup_threshold']==answer
        counts['initial_terminal_checks']+=1
    assert counts['positive_cap_response_ties']>0 and counts['accept_certificates']>0 and counts['reject_certificates']>0
    result={'counts':dict(counts),'failures':0,'elapsed_seconds':time.perf_counter()-t0,'cases':cases,'sources':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['verify_policy_execution.py','certification_policy.py','budget_game.py']}}
    (ROOT/'results/policy_execution.json').write_text(json.dumps(result,indent=2));print(dict(counts),flush=True)
