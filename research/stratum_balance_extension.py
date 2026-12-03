"""Size-imbalance extension holding total population and positive count fixed.
The original quota-skew family changes threshold and positive density but keeps
stratum sizes equal. This extension isolates a different axis of imbalance.
"""
from scaling_study import reset,timing,metrics
from budget_game import *
from pathlib import Path
import time,json,hashlib,statistics,tracemalloc
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';rows=[]
for k in [2,4,6]:
 q=(k//2,k-k//2,2*k-k//2,k+k//2)
 for B in [1,2,4]:
  for prices in [(F(1),F(1)),(F(2),F(1))]:
   def full():return ExactGame(prices).curve(q,B).serial()
   raw,answer=timing(full)
   reset();tracemalloc.start();other=full();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert other==answer
   reset()
   with metrics() as metric:other=full()
   assert other==answer
   curve=ExactGame(prices).curve(q,B)
   for cap in [F(0),F(B,2)*max(prices),F(B)*max(prices)]:assert curve(cap)==make_scalar(cap,prices)(q,B)
   rows.append({'q':q,'N':sum(q)-2,'shape':'unequal_strata','budget':B,'prices':list(map(str,prices)),'seconds':raw,'median_seconds':statistics.median(raw),'peak_python_bytes':peak,'root_pieces':len(answer),'metrics':metric})
   result={'protocol':'18 added cases: k=2,4,6; q=(k/2,k/2,3k/2,3k/2); stratum sizes k-1 and 3k-1; total positives 2k-1, matching the symmetric quota cases. Budgets 1,2,4 and prices (1,1),(2,1). Same timing/memory/instrumentation protocol as scaling_study.py.','cases':rows,'failures':0,'sources':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['stratum_balance_extension.py','scaling_study.py','budget_game.py']}}
   (OUT/'stratum_balance_extension.json').write_text(json.dumps(result,indent=2));print('stratum balance',len(rows),q,B,prices,round(rows[-1]['median_seconds'],3),flush=True)
