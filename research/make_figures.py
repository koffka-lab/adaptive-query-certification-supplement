from budget_game import *
from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';MAN=ROOT.parent/'manuscript'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
g=ExactGame();q=(1,4,2,2)
fig,axes=plt.subplots(1,2,figsize=(178/25.4,2.8))
for b,col,style in zip(range(1,5),['#2563a6','#cf6b25','#2a7f62','#854c9c'],['-','--','-.',':']):
 curve=g.curve(q,b);xx=sorted(set([0.,2.]+[float(x) for x in curve.starts if x<=2]));yy=[float(curve(F(str(x)))) for x in xx]
 axes[0].plot(xx,yy,lw=2,label=f'{b} token' + ('s' if b>1 else ''),color=col,linestyle=style)
 axes[0].axvline(float(curve.p[-1][0]),color='#cccccc',ls=':',lw=.5)
axes[0].set(xlabel='Surcharge',ylabel='Minimax expected cost',title='Value curves: state (1,4,2,2)');axes[0].legend(fontsize=7)
x=list(range(5));y=[float(g.curve(q,b)(F(2))) for b in x]
axes[1].plot(x,y,'o-',color='#2563a6',lw=2,label='Adaptive')
axes[1].plot(x,[float(g.commitment_curve(q,b)(F(2))) for b in x],'s--',color='#cf6b25',label='Commitment')
axes[1].set(xlabel='Intervention budget',ylabel='Worst-case expected cost',title='Policy comparison at surcharge 2',xticks=x);axes[1].legend(fontsize=7)
fig.tight_layout();fig.savefig(MAN/'budget_curves.pdf');fig.savefig(MAN/'budget_curves.eps');fig.savefig(OUT/'budget_curves.png',dpi=180);plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(178/25.4,2.8))
for n,col in [(4,'#2563a6'),(8,'#cf6b25'),(16,'#2a7f62')]:
 ell=list(range(n+2));vals=[1+float(F(min(b,n-1)*n-min(b,n-1)*(min(b,n-1)-1)//2,n+1)) for b in ell]
 axes[0].plot(ell,vals,'o-',ms=3,color=col,label=f'n={n}')
axes[0].set(xlabel='Intervention budget',ylabel='Large-surcharge value',title='Singleton: exact budget law');axes[0].legend(fontsize=7)
q2=(1,1,1,6);curve=g.curve(q2,2);com=g.commitment_curve(q2,2)
xx=[F(i,20) for i in range(161)]+list(curve.starts)+list(com.starts);xx=sorted(set(x for x in xx if x<=8))
axes[1].plot(list(map(float,xx)),[float(curve(x)) for x in xx],lw=2,label='Adaptive',color='#2563a6')
axes[1].plot(list(map(float,xx)),[float(com(x)) for x in xx],lw=2,ls='--',label='Commitment',color='#cf6b25')
axes[1].set(xlabel='Surcharge',ylabel='Worst-case expected cost',title='Two tokens: adaptive versus commitment');axes[1].legend(fontsize=7)
fig.tight_layout();fig.savefig(MAN/'forcing_commitment.pdf');fig.savefig(MAN/'forcing_commitment.eps');fig.savefig(OUT/'forcing_commitment.png',dpi=180);plt.close(fig)
