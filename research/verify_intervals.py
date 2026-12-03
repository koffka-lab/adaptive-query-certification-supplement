"""Independently verify affine Bellman identities on whole rational intervals.
Uses serialized line coefficients and pairwise crossings, not Curve.envelope.
"""
from budget_game import *
from pathlib import Path
import json,time,hashlib
ROOT=Path(__file__).resolve().parent
start=time.perf_counter();intervals=0;curves=0
for prices in [(F(1),F(1)),(F(2),F(1)),(F(1),F(3,2))]:
 g=ExactGame(prices)
 for q in product(range(1,6),repeat=4):
  for B in range(5):
   value=g.curve(q,B);cc=[]
   for k in ([B] if B==0 else [B,B-1]):
    for a in (0,1):
     p,u,v=children(q,a);cc.extend([g.curve(u,k),g.curve(v,k)])
   pts=sorted(set(value.starts+tuple(x for c in cc for x in c.starts)))
   for i,lo in enumerate(pts):
    hi=pts[i+1] if i+1<len(pts) else None
    lines=[]
    for k in ([B] if B==0 else [B,B-1]):
     for a in (0,1):
      p,u,v=children(q,a);x,y=g.curve(u,k).coeff(lo);z,w=g.curve(v,k).coeff(lo)
      lines.append((prices[a]+p*x+(1-p)*z,p*y+(1-p)*w))
    primitive=lines[:2]
    if B:
     a,b=lines[2];c,d=lines[3];primitive += [(a,b+1),(c,d),(a,b),(c,d+1)]
    cuts={lo}
    for a,b in primitive:
     for c,d in primitive:
      if b!=d:
       x=(c-a)/(b-d)
       if x>lo and (hi is None or x<hi):cuts.add(x)
    cuts=sorted(cuts)
    for j,x in enumerate(cuts):
     end=cuts[j+1] if j+1<len(cuts) else hi
     probe=(x+end)/2 if end is not None else x+1
     key=lambda p:p[0]+p[1]*probe
     selected=min(primitive[:2],key=key)
     if B:selected=max([selected,min(primitive[2:4],key=key),min(primitive[4:6],key=key)],key=key)
     assert selected==value.coeff(probe),(q,B,prices,x,selected,value.coeff(probe))
     intervals+=1
   curves+=1
 print('certified price pair',prices,flush=True)
 for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:getattr(g,name).cache_clear()
summary={'curves':curves,'whole_affine_intervals':intervals,'failures':0,'elapsed_seconds':time.perf_counter()-start,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'method':'Refine child coefficient intervals at every primitive affine crossing, then verify exact coefficient equality for the Bellman-selected line. Infinite tails are included.'}
(ROOT/'results'/'interval_certificate_summary.json').write_text(json.dumps(summary,indent=2));print(summary)
