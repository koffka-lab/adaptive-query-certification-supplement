"""Declared exact policy comparisons and paired computational benchmarks.
No efficacy claim outside the specified finite audit game. Run without -O.
"""
from budget_game import *
from pathlib import Path
import time,statistics,gc,tracemalloc,json,csv,hashlib,platform
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'

def reset():
 children.cache_clear()
 for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:
  getattr(ExactGame,name).cache_clear()
 gc.collect()

def measure(fn,repeats=3,memory=False):
 times=[];answer=None
 for _ in range(repeats):
  reset();t=time.perf_counter();value=fn();times.append(time.perf_counter()-t)
  if answer is not None:assert answer==value
  answer=value
 peak=None
 if memory:
  reset();tracemalloc.start();value=fn();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert answer==value
 return {'seconds':times,'median_seconds':statistics.median(times),'peak_python_bytes':peak,'answer':str(answer)}

# Same finite-cap task; fresh caches, three repetitions; memory run separate.
representations=[]
for q in [(2,2,2,2),(2,3,2,3),(2,4,2,4)]:
 a,b,c,d=q;m=a+b-1;n=c+d-1;K=a+c-1;t=a-1
 quota=measure(lambda:make_scalar(F(1))(q,2),memory=True)
 world=measure(lambda:world_value(m,n,K,t,2,F(1)),memory=True)
 assert quota['answer']==world['answer']
 representations.append({'q':q,'N':m+n,'budget':2,'surcharge':'1','quota':quota,'labelled_worlds':world})
 print('representation',q,quota['median_seconds'],world['median_seconds'],flush=True)
# A full curve versus 31 independently solved scalar problems (same queried caps).
curves=[]
caps=[F(i,15) for i in range(31)]
for k in [2,4,6,8]:
 q=(2,k,3,k+1)
 def full():
  g=ExactGame();c=g.curve(q,2);return tuple(c(x) for x in caps)
 def grid():return tuple(make_scalar(x)(q,2) for x in caps)
 full_rec=measure(full);grid_rec=measure(grid);assert full_rec['answer']==grid_rec['answer']
 reset();g=ExactGame();curve=g.curve(q,2)
 curves.append({'q':q,'N':sum(q)-2,'budget':2,'caps':[str(x) for x in caps], 'segments':len(curve.p),'full_curve':full_rec,'scalar_grid':grid_rec})
 print('curve',q,full_rec['median_seconds'],grid_rec['median_seconds'],flush=True)
# Same announced-cost response interface for two implementable adaptive controls.
rows=[];g=ExactGame()
def evaluate_control(delta,mode):
 @lru_cache(None)
 def value(q,b):
  if min(q)==0:return F(0)
  def choose(target):
   planned_budget=min(b,1) if mode=='one_token' else 0
   future_budget=max(0,planned_budget-(target>=0))
   costs=[]
   for act in (0,1):
    p,u,v=children(q,act)
    future=lambda s:g.curve(s,future_budget)(delta) if mode=='one_token' else g.base(s)
    costs.append(1+delta*(target==act)+p*future(u)+(1-p)*future(v))
   return min((0,1),key=lambda act:(costs[act],act))
  def branch(target):
   act=choose(target);p,u,v=children(q,act);left=b-(target>=0)
   return 1+delta*(target==act)+p*value(u,left)+(1-p)*value(v,left)
  return max([branch(-1)]+([branch(0),branch(1)] if b else []))
 return value
for delta in [F(1,2),F(1),F(2)]:
 greedy=evaluate_control(delta,'greedy');limited=evaluate_control(delta,'one_token');optimal=make_scalar(delta)
 for q in product(range(1,5),repeat=4):
  for b in [1,2,3]:
   opt=optimal(q,b);gre=greedy(q,b);one=limited(q,b);com=g.commitment_curve(q,b)(delta)
   assert min(gre,one,com)>=opt
   if b==1:assert one==opt
   rows.append({'q':str(q),'budget':b,'surcharge':str(delta),'optimal':str(opt),'reactive_baseline':str(gre),'receding_one_token':str(one),'commitment':str(com)})
 print('policies',delta,flush=True)
with (OUT/'policy_comparison.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
summary={}
for key in ['reactive_baseline','receding_one_token','commitment']:
 gains=[(F(row[key])-F(row['optimal']))/F(row[key]) for row in rows]
 summary[key]={'strict_improvement_cases':sum(x>0 for x in gains),'ties':sum(x==0 for x in gains),'worse_cases':sum(x<0 for x in gains),'median_cost_reduction_percent':100*float(statistics.median(gains)),'maximum_cost_reduction_percent':100*float(max(gains)),'mean_cost_reduction_percent':100*float(sum(gains)/len(gains))}
result={'python':platform.python_version(),'platform':platform.platform(),'representation_benchmarks':representations,'curve_benchmarks':curves,'policy_instances':len(rows),'policy_summary':summary,'failures':0,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(OUT/'submission_benchmarks.json').write_text(json.dumps(result,indent=2));print(json.dumps(summary,indent=2))
