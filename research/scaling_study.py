"""Deterministic factorial scaling and cap-reuse study; no parallel timing runs.
Run --phase scaling or --phase reuse; outputs are checkpointed after each case.
Instrumentation is separate from timing and tracemalloc runs.
"""
from budget_game import *
from pathlib import Path
from contextlib import contextmanager
import time,gc,json,hashlib,statistics,tracemalloc,argparse,platform
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'

def reset():
    children.cache_clear()
    for name in ['base','maximum','forcing_budget','commitment','truncated','curve','exposure','gap']:getattr(ExactGame,name).cache_clear()
    gc.collect()

def timing(fn,repeats=3):
    raw=[];expected=None
    for _ in range(repeats):
        reset();t=time.perf_counter();answer=fn();raw.append(time.perf_counter()-t)
        if expected is not None:assert answer==expected
        expected=answer
    return raw,expected

@contextmanager
def metrics():
    stats={'constructed_curves':0,'constructed_pieces_total':0,'max_intermediate_pieces':0,'max_stored_numerator_bits':0,'max_stored_denominator_bits':0,'state_budget_pairs':0,'nonterminal_state_budget_pairs':0,'stored_value_pieces':0}
    init=Curve.__init__;curve=ExactGame.curve
    def observed_init(self,pieces):
        init(self,pieces);stats['constructed_curves']+=1;stats['constructed_pieces_total']+=len(self.p)
        stats['max_intermediate_pieces']=max(stats['max_intermediate_pieces'],len(self.p))
        for row in self.p:
            for x in row:
                stats['max_stored_numerator_bits']=max(stats['max_stored_numerator_bits'],abs(x.numerator).bit_length())
                stats['max_stored_denominator_bits']=max(stats['max_stored_denominator_bits'],x.denominator.bit_length())
    seen=set()
    def observed_curve(self,q,b):
        answer=curve(self,q,b);key=(q,b)
        if key not in seen:
            seen.add(key);stats['state_budget_pairs']+=1
            if min(q)>0:stats['nonterminal_state_budget_pairs']+=1
            stats['stored_value_pieces']+=len(answer.p)
        return answer
    Curve.__init__=observed_init;ExactGame.curve=observed_curve
    try:yield stats
    finally:Curve.__init__=init;ExactGame.curve=curve

def save(name,cases,protocol):
    result={'protocol':protocol,'python':platform.python_version(),'platform':platform.platform(),'cases':cases,'failures':0,'sources':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['scaling_study.py','budget_game.py']}}
    (OUT/name).write_text(json.dumps(result,indent=2))

def scaling():
    rows=[]
    # 3 sizes x 2 balances x 3 budgets x 2 price pairs = 36 prespecified cases.
    for k in [2,4,6]:
      for shape in ['balanced','unbalanced']:
       q=(k,k,k,k) if shape=='balanced' else (1,2*k-1,k,k)
       for B in [1,2,4]:
        for prices in [(F(1),F(1)),(F(2),F(1))]:
         def full():return ExactGame(prices).curve(q,B).serial()
         raw,answer=timing(full)
         reset();tracemalloc.start();memory_answer=full();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert memory_answer==answer
         reset()
         with metrics() as metric:instrumented=full()
         assert instrumented==answer
         # Three independently computed scalar points, including the certified saturation cap.
         curve=ExactGame(prices).curve(q,B)
         for cap in [F(0),F(B,2)*max(prices),F(B)*max(prices)]:assert curve(cap)==make_scalar(cap,prices)(q,B)
         row={'q':q,'N':sum(q)-2,'shape':shape,'budget':B,'prices':list(map(str,prices)),'seconds':raw,'median_seconds':statistics.median(raw),'peak_python_bytes':peak,'root_pieces':len(answer),'metrics':metric}
         rows.append(row);save('scaling_study.json',rows,'36-case factorial; k=2,4,6; balanced (k,k,k,k), unbalanced (1,2k-1,k,k); budgets 1,2,4; prices (1,1),(2,1). Three fresh-cache timed runs; separate tracemalloc and metrics runs. Stored rational bits exclude temporary Fraction arithmetic operands.')
         print('scaling',len(rows),q,B,prices,round(row['median_seconds'],3),'seconds',flush=True)

def reuse():
    rows=[]
    # Same four simple and two complex instances; vary requested point counts.
    domain=[((2,k,3,k+1),2,(F(1),F(1))) for k in [2,4,6,8]]+[((3,5,5,3),4,(F(1),F(1))),((2,5,3,4),4,(F(2),F(1)))]
    for q,B,prices in domain:
        for count in [1,2,4,8,16,31,64,128]:
            caps=[F(B)*max(prices)/2] if count==1 else [F(i,count-1)*B*max(prices) for i in range(count)]
            def full():
                curve=ExactGame(prices).curve(q,B);return tuple(curve(x) for x in caps)
            def grid():return tuple(make_scalar(x,prices)(q,B) for x in caps)
            raw_curve,answer=timing(full);raw_grid,other=timing(grid);assert answer==other
            reset();pieces=len(ExactGame(prices).curve(q,B).p)
            row={'q':q,'N':sum(q)-2,'budget':B,'prices':list(map(str,prices)),'requested_caps':count,'cap_grid':list(map(str,caps)),'root_pieces':pieces,'curve_seconds':raw_curve,'grid_seconds':raw_grid,'curve_median':statistics.median(raw_curve),'grid_median':statistics.median(raw_grid)}
            rows.append(row);save('cap_reuse.json',rows,'Six fixed cases, requested cap counts 1,2,4,8,16,31,64,128. One cap at half the certified saturation bound; otherwise evenly spaced on [0,B*max(prices)]. Three fresh-cache repetitions; full curve construction plus evaluation versus independent scalar DPs, sharing only the transition helper cache within a batch.')
            print('reuse',q,count,round(row['curve_median'],3),round(row['grid_median'],3),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--phase',choices=['scaling','reuse'],required=True);args=parser.parse_args()
    (scaling if args.phase=='scaling' else reuse)()
