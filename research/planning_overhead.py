"""Separate wall-clock planning/decision costs; never converted into query prices."""
from certification_policy import CertificationPolicy
from scaling_study import reset
from budget_game import F
from pathlib import Path
import time,statistics,json,hashlib
ROOT=Path(__file__).resolve().parent;rows=[]
for q in [(4,4,1,1),(1,4,2,2),(4,4,4,4)]:
 for mode in ['reactive','one_intervention','exact']:
  cold=[];warm=[]
  for repeat in range(3):
   reset();p=CertificationPolicy(mode=mode);t=time.perf_counter()
   choices=[p.choose(q,3,F(1),target) for target in [-1,0,1]]
   cold.append(time.perf_counter()-t)
   t=time.perf_counter()
   for _ in range(100):
    for target in [-1,0,1]:p.choose(q,3,F(1),target)
   warm.append((time.perf_counter()-t)/300)
  rows.append({'q':q,'budget':3,'cap':'1','mode':mode,'cold_three_announcements_seconds':cold,'median_cold_seconds':statistics.median(cold),'warm_seconds_per_decision':warm,'median_warm_seconds':statistics.median(warm),'responses':choices})
  print(q,mode,rows[-1]['median_cold_seconds'],rows[-1]['median_warm_seconds'],flush=True)
(ROOT/'results/planning_overhead.json').write_text(json.dumps({'protocol':'Unit prices, budget three, surcharge one. Three repetitions; cold time for responses to wait/attack A/attack B together, then 100 repetitions of these three already-cached decisions. No record-list session copying.','cases':rows,'failures':0,'sources':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['planning_overhead.py','certification_policy.py','scaling_study.py','budget_game.py']}},indent=2))
