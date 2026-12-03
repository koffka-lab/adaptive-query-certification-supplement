from budget_game import *
from pathlib import Path
import json,time,hashlib,platform,csv
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
t0=time.perf_counter();counts={};tables=[]
prices_list=[(F(1),F(1)),(F(2),F(1)),(F(1),F(3,2))]
deltas=[F(0),F(1,10),F(1,3),F(1,2),F(1),F(2),F(10)]
for prices in prices_list:
 game=ExactGame(prices);scalars={d:make_scalar(d,prices) for d in deltas};forcing=make_scalar(None,prices)
 for q in product(range(1,6),repeat=4):
  assert game.base(q)==min(prices[g]*game.commitment(q,g) for g in (0,1))
  counts['baseline_price_states']=counts.get('baseline_price_states',0)+1
  vals_force=[forcing(q,b) for b in range(5)]
  critical=game.forcing_budget(q)
  assert forcing(q,critical)==game.maximum(q)
  if critical:assert forcing(q,critical-1)<game.maximum(q)
  counts['forcing_budget_states']=counts.get('forcing_budget_states',0)+1
  for b in range(5):
   curve=game.curve(q,b);com=game.commitment_curve(q,b)
   assert curve.p[-1][2]==0 and curve.p[-1][1]==forcing(q,b)
   assert all(0<=s<=b for x,a,s in curve.p)
   if b:
    gap=game.gap(q)
    if gap is not None:
     for D in [gap/(2*b),gap/b]:assert curve(D)==game.base(q)+D*game.exposure(q,b)
    assert curve.p[0][2]==game.exposure(q,b)
   for D in deltas:
    val=scalars[D](q,b);assert curve(D)==val
    assert game.base(q)<=val<=min(game.base(q)+b*D,game.maximum(q))
    assert com(D)>=val
    if b:assert val>=scalars[D](q,b-1)
    counts['scalar_curve_comparisons']=counts.get('scalar_curve_comparisons',0)+1
   # Compare at all own and benchmark breakpoints and adjacent rational midpoints.
   pts=sorted(set(curve.starts+com.starts));pts+= [(x+y)/2 for x,y in zip(pts,pts[1:])]+[pts[-1]+1]
   for D in pts:
    assert com(D)>=curve(D)
    assert make_scalar(D,prices)(q,b)==curve(D)
    counts['additional_rational_points']=counts.get('additional_rational_points',0)+1
   tables.append({'prices':str(prices),'q':str(q),'budget':b,'segments':len(curve.p),'saturation':str(curve.p[-1][0]),'value_limit':str(forcing(q,b)),'commitment_slope':str(com.p[-1][2]),'exposure':str(game.exposure(q,b))})
 print('completed prices',prices,'elapsed',round(time.perf_counter()-t0,2),flush=True)
 # Do not retain all curve objects from finished price run.
 for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:
  getattr(game,name).cache_clear()
# Labelled worlds: complete quota family N<=6, asymmetric prices, b=0..3.
for q in product(range(1,5),repeat=4):
 if sum(q)>8:continue
 a,bq,c,d=q;m=a+bq-1;n=c+d-1;K=a+c-1;t=a-1
 for prices in [(F(1),F(1)),(F(2),F(1))]:
  game=ExactGame(prices)
  for B in range(4):
   for D in [F(1,3),F(1),F(3)]:
    actual=world_value(m,n,K,t,B,D,prices)
    assert actual==game.curve(q,B)(D)
    committed=world_value(m,n,K,t,B,D,prices,True)
    assert committed==game.commitment_curve(q,B)(D)
    counts['labelled_world_policy_pairs']=counts.get('labelled_world_policy_pairs',0)+1
# Infinite-family formulas tested on finite deterministic grid.
g=ExactGame();f=make_scalar(None)
for m in range(1,26):
 for n in range(m,31):
  N=m+n;V=F(m*(2*N-m+1),2*N)
  for b in range(n+2):
   j=min(b,n-1)
   assert f((1,m,1,n),b)==V+F(j*n-j*(j-1)//2,N)
   counts['one_positive_limit_checks']=counts.get('one_positive_limit_checks',0)+1
  assert g.forcing_budget((1,m,1,n))==n-1
for D in deltas:
 v=make_scalar(D)
 for n in range(1,41):
  for b in range(1,n+3):
   j=min(b,n-1);assert v((1,1,1,n),b)==1+min(D,F(j*n-j*(j-1)//2,n+1))
   counts['singleton_finite_checks']=counts.get('singleton_finite_checks',0)+1
# Exact witness and reproducible piecewise outputs.
g=ExactGame();selected={}
for q in [(1,4,2,2),(1,7,3,2),(1,1,1,6),(1,4,1,4),(2,3,3,2)]:
 selected[str(q)]={str(b):{'value':g.curve(q,b).serial(),'commitment':g.commitment_curve(q,b).serial()} for b in range(5)}
(OUT/'selected_exact_curves.json').write_text(json.dumps(selected,indent=2))
with (OUT/'quota_grid.csv').open('w') as out:
 writer=csv.DictWriter(out,fieldnames=tables[0].keys());writer.writeheader();writer.writerows(tables)
summary={'counts':counts,'failures':0,'elapsed_seconds':time.perf_counter()-t0,'python':platform.python_version(),'platform':platform.platform(),'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'budget_game.py',Path(__file__)]},'grid_rows':len(tables),'maximum_segments':max(r['segments'] for r in tables)}
(OUT/'audit_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
