"""Exact repeated-expiring-surcharge game. Standard-library rational arithmetic."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import bisect

class Curve:
    """Continuous piecewise-affine curve on [0,infinity): (start,intercept,slope)."""
    def __init__(self, pieces):
        out=[]
        for x,a,b in sorted(pieces):
            row=(F(x),F(a),F(b))
            if out and out[-1][1:]==row[1:]: continue
            out.append(row)
        self.p=tuple(out); self.starts=tuple(p[0] for p in self.p)
        assert self.starts[0]==0
        for old,new in zip(self.p,self.p[1:]):
            assert old[1]+old[2]*new[0]==new[1]+new[2]*new[0]
    @classmethod
    def line(cls,a=0,b=0): return cls([(0,a,b)])
    def coeff(self,x):return self.p[bisect.bisect_right(self.starts,x)-1][1:]
    def __call__(self,x):
        a,b=self.coeff(x);return a+b*x
    def scale(self,w):return Curve([(x,a*w,b*w) for x,a,b in self.p])
    def __add__(self,other):
        if not isinstance(other,Curve):other=Curve.line(other)
        pts=sorted(set(self.starts+other.starts));rows=[]
        for x in pts:
            a,b=self.coeff(x);c,d=other.coeff(x);rows.append((x,a+c,b+d))
        return Curve(rows)
    def envelope(self,other,kind):
        pts=sorted(set(self.starts+other.starts));rows=[]
        for i,lo in enumerate(pts):
            hi=pts[i+1] if i+1<len(pts) else None
            a,b=self.coeff(lo);c,d=other.coeff(lo);cuts=[lo]
            if b!=d:
                z=(c-a)/(b-d)
                if z>lo and (hi is None or z<hi):cuts.append(z)
            for j,x in enumerate(cuts):
                end=cuts[j+1] if j+1<len(cuts) else hi
                probe=(x+end)/2 if end is not None else x+1
                use_self=(a+b*probe<=c+d*probe) if kind=='min' else (a+b*probe>=c+d*probe)
                rows.append((x,a,b) if use_self else (x,c,d))
        return Curve(rows)
    def minimum(self,other):return self.envelope(other,'min')
    def maximum(self,other):return self.envelope(other,'max')
    def serial(self):return [[str(x),str(a),str(b)] for x,a,b in self.p]

@lru_cache(None)
def children(q,g):
    a,b,c,d=q;p=F(a+c-1,sum(q)-2);j=2*g
    u=list(q);v=list(q);u[j]-=1;v[j+1]-=1
    return p,tuple(u),tuple(v)

def make_scalar(delta=None,prices=(F(1),F(1))):
    @lru_cache(None)
    def value(q,b):
        if min(q)==0:return F(0)
        def action(g,k):
            p,u,v=children(q,g)
            return prices[g]+p*value(u,k)+(1-p)*value(v,k)
        waiting=min(action(g,b) for g in (0,1))
        if b==0:return waiting
        A,B=(action(g,b-1) for g in (0,1))
        hitting=max(A,B) if delta is None else max(min(A+delta,B),min(A,B+delta))
        return max(waiting,hitting)
    return value

class ExactGame:
    def __init__(self,prices=(F(1),F(1))):self.prices=tuple(map(F,prices))
    def expect(self,fun,q,g,b=None):
        p,u,v=children(q,g)
        return p*fun(u)+(1-p)*fun(v) if b is None else p*fun(u,b)+(1-p)*fun(v,b)
    @lru_cache(None)
    def base(self,q):
        if min(q)==0:return F(0)
        return min(self.prices[g]+self.expect(self.base,q,g) for g in (0,1))
    @lru_cache(None)
    def maximum(self,q):
        if min(q)==0:return F(0)
        return max(self.prices[g]+self.expect(self.maximum,q,g) for g in (0,1))
    @lru_cache(None)
    def forcing_budget(self,q):
        if min(q)==0:return 0
        scores=[self.prices[g]+self.expect(self.maximum,q,g) for g in (0,1)]
        need=[]
        for g in (0,1):
            p,u,v=children(q,g);need.append(max(self.forcing_budget(u),self.forcing_budget(v)))
        good=[g for g in (0,1) if scores[g]==max(scores)]
        force=1+min(need[g] for g in good)
        return min(force,max(need)) if len(good)==2 else force
    @lru_cache(None)
    def commitment(self,q,g):
        if min(q)==0:return F(0)
        return 1+self.expect(lambda x:self.commitment(x,g),q,g)
    @lru_cache(None)
    def truncated(self,q,g,b):
        if min(q)==0 or b==0:return F(0)
        return 1+self.expect(lambda x:self.truncated(x,g,b-1),q,g)
    def commitment_curve(self,q,b):
        if min(q)==0:return Curve.line()
        x=[self.prices[g]*self.commitment(q,g) for g in (0,1)]
        if b==0:return Curve.line(min(x))
        wait=[Curve.line(x[g],self.truncated(q,g,b+1)-1) for g in (0,1)]
        targets=[]
        for j in (0,1):
            lines=[Curve.line(x[g],self.truncated(q,g,b)-1+(g==j)) for g in (0,1)]
            targets.append(lines[0].minimum(lines[1]))
        return wait[0].minimum(wait[1]).maximum(targets[0]).maximum(targets[1])
    @lru_cache(None)
    def curve(self,q,b):
        if min(q)==0:return Curve.line()
        def action(g,k):
            p,u,v=children(q,g)
            return self.curve(u,k).scale(p)+self.curve(v,k).scale(1-p)+self.prices[g]
        A,B=action(0,b),action(1,b)
        wait=A.minimum(B)
        if b==0:return wait
        A,B=action(0,b-1),action(1,b-1);D=Curve.line(0,1)
        return wait.maximum((A+D).minimum(B)).maximum(A.minimum(B+D))
    @lru_cache(None)
    def exposure(self,q,b):
        if min(q)==0 or b==0:return F(0)
        good=[g for g in (0,1) if self.prices[g]+self.expect(self.base,q,g)==self.base(q)]
        wait=min(self.expect(self.exposure,q,g,b) for g in good)
        hit=max(min(F(g==j)+self.expect(self.exposure,q,g,b-1) for g in good) for j in (0,1))
        return max(wait,hit)
    @lru_cache(None)
    def gap(self,q):
        if min(q)==0:return None
        r=[self.prices[g]+self.expect(self.base,q,g)-self.base(q) for g in (0,1)]
        candidates=[x for x in r if x>0]
        for g in (0,1):
            p,u,v=children(q,g)
            candidates += [x for x in (self.gap(u),self.gap(v)) if x is not None]
        return min(candidates) if candidates else None


def world_value(m,n,K,t,b,delta,prices=(F(1),F(1)),committed=False):
    """Independent labelled-world posterior enumeration; no quota transitions."""
    worlds=tuple(w for w in range(1<<(m+n)) if w.bit_count()==K)
    maskA=(1<<m)-1; allmask=(1<<(m+n))-1
    @lru_cache(None)
    def solve(ws,unseen,k,lock):
        answers={(w&maskA).bit_count()<=t for w in ws}
        if len(answers)==1:return F(0)
        options=[g for g in (0,1) if (lock<0 or lock==g) and unseen&(maskA if g==0 else allmask^maskA)]
        def after(g,k2):
            pool=unseen&(maskA if g==0 else allmask^maskA);bit=pool&-pool
            total=F(0)
            for label in (0,1):
                sub=tuple(w for w in ws if bool(w&bit)==bool(label))
                if sub:total+=F(len(sub),len(ws))*solve(sub,unseen^bit,k2,g if committed else -1)
            return prices[g]+total
        wait=min(after(g,k) for g in options)
        if k==0:return wait
        return max(wait,max(min(after(g,k-1)+delta*(g==j) for g in options) for j in (0,1)))
    return solve(worlds,allmask,b,-1)
