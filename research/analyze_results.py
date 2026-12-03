from budget_game import *
from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';MAN=ROOT.parent/'manuscript'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
g=ExactGame();q=(1,4,2,2)
fig,axes=plt.subplots(1,2,figsize=(10.2,3.7))
for b,col in zip(range(1,5),['#2563a6','#cf6b25','#2a7f62','#854c9c']):
 curve=g.curve(q,b);xx=sorted(set([0.,2.]+[float(x) for x in curve.starts if x<=2]));yy=[float(curve(F(str(x)))) for x in xx]
 axes[0].plot(xx,yy,lw=2,label=f'{b} tokens',color=col)
 axes[0].axvline(float(curve.p[-1][0]),color=col,ls=':',lw=.7,alpha=.5)
axes[0].set(xlabel='Surcharge',ylabel='Minimax expected cost',title='Exact value curves: quota state (1,4,2,2)');axes[0].legend(fontsize=8)
x=list(range(5));y=[float(g.curve(q,b)(F(2))) for b in x]
axes[1].plot(x,y,'o-',color='#2563a6',lw=2,label='Adaptive')
axes[1].plot(x,[float(g.commitment_curve(q,b)(F(2))) for b in x],'s--',color='#cf6b25',label='Initial-responsive commitment')
axes[1].set(xlabel='Intervention budget',ylabel='Worst-case expected cost',title='Policy comparison at surcharge 2',xticks=x);axes[1].legend(fontsize=8)
fig.tight_layout();fig.savefig(MAN/'budget_curves.pdf');fig.savefig(OUT/'budget_curves.png',dpi=180);plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(10.2,3.7))
for n,col in [(4,'#2563a6'),(8,'#cf6b25'),(16,'#2a7f62')]:
 ell=list(range(n+2));vals=[1+float(F(min(b,n-1)*n-min(b,n-1)*(min(b,n-1)-1)//2,n+1)) for b in ell]
 axes[0].plot(ell,vals,'o-',ms=3,color=col,label=f'n={n}')
axes[0].set(xlabel='Intervention budget',ylabel='Large-surcharge value',title='Singleton stratum: exact budget law');axes[0].legend(fontsize=8)
q2=(1,1,1,6);curve=g.curve(q2,2);com=g.commitment_curve(q2,2)
xx=[F(i,20) for i in range(161)]+list(curve.starts)+list(com.starts);xx=sorted(set(x for x in xx if x<=8))
axes[1].plot(list(map(float,xx)),[float(curve(x)) for x in xx],lw=2,label='Adaptive',color='#2563a6')
axes[1].plot(list(map(float,xx)),[float(com(x)) for x in xx],lw=2,ls='--',label='Initial-responsive commitment',color='#cf6b25')
axes[1].set(xlabel='Surcharge',ylabel='Worst-case expected cost',title='Two tokens: bounded adaptive cost');axes[1].legend(fontsize=8)
fig.tight_layout();fig.savefig(MAN/'forcing_commitment.pdf');fig.savefig(OUT/'forcing_commitment.png',dpi=180);plt.close(fig)
# New sharp-cap and universal benchmark-slope checks, and exact phase reporting.
counts={'sharp_cap_curves':0,'unbounded_gap_states':0};phase=[];complement=[]
def equality_regions(a,b):
 pts=sorted(set(a.starts+b.starts));out=[]
 for i,x in enumerate(pts):
  y=pts[i+1] if i+1<len(pts) else None
  u,v=a.coeff(x);s,t=b.coeff(x);c=u-s;d=v-t
  if c==d==0:out.append((x,y))
  elif d:
   z=-c/d
   if z>=x and (y is None or z<=y):out.append((z,z))
 merged=[]
 for x,y in sorted(set(out),key=lambda row:row[0]):
  if merged and (merged[-1][1] is None or x<=merged[-1][1]):
   oldx,oldy=merged[-1];merged[-1]=(oldx,None if oldy is None or y is None else max(oldy,y))
  else:merged.append((x,y))
 return [[str(x),'inf' if y is None else str(y)] for x,y in merged]
for prices in [(F(1),F(1)),(F(2),F(1)),(F(1),F(3,2))]:
 g=ExactGame(prices)
 for q in product(range(1,6),repeat=4):
  curves=[g.curve(q,b) for b in range(5)]
  for b,c in enumerate(curves):
   assert c.p[-1][0]<=b*max(prices)
   com=g.commitment_curve(q,b)
   if b>=2 and q!=(1,1,1,1):assert com.p[-1][2]>0;counts['unbounded_gap_states']+=1
   for x,a,s in c.p:
    bound=min(prices[0]*g.commitment(q,0)+b*min(x,prices[1]),prices[1]*g.commitment(q,1)+b*min(x,prices[0]))
    assert c(x)<=bound
   counts['sharp_cap_curves']+=1
   phase.append({'prices':list(map(str,prices)),'q':q,'budget':b,'equality_regions':equality_regions(c,com)})
  for D in [F(1,2),F(1),F(2)]:
   vals=[c(D) for c in curves]
   for b in range(1,4):
    if vals[b+1]-vals[b]>vals[b]-vals[b-1]:complement.append({'prices':list(map(str,prices)),'q':q,'surcharge':str(D),'middle_budget':b,'values':list(map(str,vals))})
 for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:getattr(g,name).cache_clear()
(OUT/'commitment_phases.json').write_text(json.dumps(phase,indent=2))
(OUT/'budget_complementarity.json').write_text(json.dumps(complement,indent=2))
counts['strict_complementarity_comparisons']=len(complement)
counts['disconnected_commitment_regions']=sum(len(r['equality_regions'])>1 for r in phase)
(OUT/'structural_summary.json').write_text(json.dumps(counts,indent=2));print(counts)
