"""Post-grid stress cases selected for the most affine pieces, not for speed."""
from budget_game import *
from pathlib import Path
import time,statistics,json,gc,hashlib
root=Path(__file__).resolve().parent
rows=[]
for q,prices in [((3,5,5,3),(F(1),F(1))),((2,5,3,4),(F(2),F(1)))]:
 caps=[F(i,30)*4*max(prices) for i in range(31)];times={'curve':[],'grid':[]};expected=None
 for method in ['curve','grid']:
  for repeat in range(3):
   for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:getattr(ExactGame,name).cache_clear()
   children.cache_clear();gc.collect();t=time.perf_counter()
   if method=='curve':
    g=ExactGame(prices);c=g.curve(q,4);vals=tuple(c(d) for d in caps);pieces=len(c.p)
   else:vals=tuple(make_scalar(d,prices)(q,4) for d in caps)
   times[method].append(time.perf_counter()-t)
   if expected is None:expected=vals
   else:assert expected==vals
 rows.append({'q':q,'prices':list(map(str,prices)),'budget':4,'N':sum(q)-2,'segments':pieces,'caps':list(map(str,caps)),'seconds':times,'median_seconds':{k:statistics.median(v) for k,v in times.items()}})
 print(rows[-1],flush=True)
(root/'results'/'curve_stress.json').write_text(json.dumps({'selection':'Two cases with the greatest observed piece counts in the earlier grid, one at unit prices and one overall. Selected after inspecting that grid, before timing.','cases':rows,'failures':0,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
