"""Independent hypergeometric moments and complete complementarity witness checks."""
from budget_game import *
from math import comb
from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parent
g=ExactGame();counts={'hypergeometric_moments':0,'witness_labelled_policy_pairs':0,'witness_gap_checks':0}
for q in product(range(1,6),repeat=4):
 a,b,c,d=q;N=sum(q)-2;K=a+c-1
 for act,(u,v) in enumerate([(a,b),(c,d)]):
  for j in range(21):
   total=F(0)
   for h in range(min(j,u+v-1)):
    total+=sum((F(comb(K,i)*comb(N-K,h-i),comb(N,h)) for i in range(max(0,h-v+1),min(u-1,h)+1) if i<=K and h-i<=N-K),F(0))
   assert total==g.truncated(q,act,j),(q,act,j,total)
   counts['hypergeometric_moments']+=1
q=(1,4,2,2);force=make_scalar(None);table=[];maxgap=F(0)
for b,c,d in product(range(1,5),range(1,3),range(1,3)):
 s=(1,b,c,d);vals=[force(s,k) for k in range(4)];table.append({'q':s,'forcing_values':list(map(str,vals))})
 for k in range(1,4):
  scores=[1+g.expect(force,s,a,k-1) for a in (0,1)]
  maxgap=max(maxgap,abs(scores[0]-scores[1]));counts['witness_gap_checks']+=1
assert maxgap==F(9,5)
for b in range(5):
 for delta in [F(0),F(7,10),F(1),F(9,5),F(2),F(10)]:
  assert world_value(4,3,2,0,b,delta)==g.curve(q,b)(delta)
  assert world_value(4,3,2,0,b,delta,committed=True)==g.commitment_curve(q,b)(delta)
  counts['witness_labelled_policy_pairs']+=1
assert [force(q,b) for b in range(4)]==list(map(F,[F(52,21),F(62,21),F(67,21),F(73,21)]))
summary={'counts':counts,'failures':0,'witness_maximum_gap':str(maxgap),'witness_rows':table,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(root/'results'/'formula_certificate_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(counts), 'failures: 0')
