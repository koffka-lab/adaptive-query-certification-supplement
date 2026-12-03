"""Generate the revised computational section exclusively from completed records."""
from pathlib import Path
import json
R=Path(__file__).resolve().parent;O=R/'results';M=R.parent/'manuscript'
def read(name):return json.loads((O/name).read_text())
base=read('submission_benchmarks.json');ctl=read('revised_controls.json')['summary'];execution=read('policy_execution.json')['counts']
sc=read('scaling_study.json')['cases'];ext=read('stratum_balance_extension.json')['cases'];reuse=read('cap_reuse.json')['cases'];planning=read('planning_overhead.json')['cases']
assert len(sc)==36 and len(ext)==18 and len(reuse)==48 and len(planning)==9
allsc=sc+ext
detail=read('revision_detail_checks.json')
assert len(detail['extended_policy_cases'])==213 and detail['failures']==0
parts=[r'''\section{Computational comparisons and executable policies}\label{sec:comparisons}
We separate correctness, query expenditure and computation time. All workloads are deterministic finite-model experiments; no application-population average is inferred from the grids. Timings use Python 3.12.16 on a Linux x86-64 shared host reporting an AMD EPYC 9V74 processor. Each timing is the median of three sequential runs, clearing memoized values and the transition cache beforehand. No other experiment from this study ran concurrently with these timing batches; host contention and CPU frequency were not controlled. Memory measurements use a separate \texttt{tracemalloc} run and exclude interpreter and native-library allocations. Instrumented piece and bit counts are collected in another run. These distinctions prevent instrumentation overhead from being reported as solver time.

\subsection{Execution against labelled posteriors}
The record-level interface in Section~\ref{sec:algorithm} is evaluated against an adversary that chooses every legal announcement using an explicit posterior set of binary assignments. The evaluator branches on the actual requested record, counts compatible worlds to obtain label probabilities, calls the session's observation update, and checks its terminal verdict against every surviving assignment. It does not use quota transition probabilities to propagate the world posterior. It memoizes repeated physical posterior states, while checking representative observation histories. A separate labelled-world optimizer, which chooses its own optimal queries, supplies the comparison value.

The domain is every $q\in\{1,2,3\}^4$ with $\sum_iq_i\leq7$, together with $(1,4,2,2)$, budgets zero through three, and prices $(1,1),(2,1)$. Each root is checked at caps $0,1/2,1,2$, every root breakpoint, every adjacent-breakpoint midpoint, and one unit beyond its last breakpoint, with duplicates removed. All '''+str(execution['root_policy_value_comparisons'])+r''' root comparisons agree exactly with both the independent optimal world value and the stored curve; '''+str(execution['root_breakpoint_comparisons'])+r''' are at root breakpoints. The traversal performs '''+str(execution['executed_observation_edges'])+r''' observation updates and '''+str(execution['terminal_certificate_checks'])+r''' terminal certificate checks, covering both verdicts. It encounters '''+str(execution['response_ties'])+r''' tied response scores, including '''+str(execution['positive_cap_response_ties'])+r''' at positive caps. Four initially decided problems return certificates without querying. Counts aggregate executions over root cases and are not counts of distinct datasets. These tests verify the executable policy in the declared model; they do not formally verify the Python runtime. An additional 213 comparisons use prices $(2/3,7/5)$ and their reversal, states $(1,4,1,2)$, $(3,1,2,1)$, $(1,2,3,1)$, $(2,2,2,2)$ and $(1,1,1,4)$, budgets $0,1,3,7$, and every root breakpoint together with caps $1/7,4/3,7$. They include budgets beyond the remaining horizon. Executed policy cost, independent labelled-world optimum and curve value agree in every case; complete records are supplied.

\subsection{Adaptive controls and tie sensitivity}
The primary \emph{reactive} control minimizes the currently charged price plus expected fixed-price continuation $V$. The primary \emph{receding one-intervention} control plans with $\min(B,1)$ tokens and replans after each observation using the actual remaining budget. Its planning continuation after an attack has zero tokens; after a wait it retains one if available. Both controls receive the same public announcement as the exact policy. Among tied planning scores, the primary rule minimizes expected remaining baseline cost $\E_gV(q')$ and then selects $A$ only if that also ties. This secondary calculation adds no intervention lookahead.

For sensitivity we also evaluate rules that always choose $A$ or always choose $B$ at a planning-score tie. Each resulting policy is assessed against its own optimal adaptive adversary with the actual budget. The comparison set is all $q\in\{1,2,3,4\}^4$, budgets one through three, caps $1/2,1,2$, and unit prices: 2,304 instances per control. Reduction is $(C_{\mathrm{control}}-W)/C_{\mathrm{control}}$, with both terms denoting worst-case expected query cost. Every instance is retained; the mean is an unweighted grid summary. The exact optimum weakly dominates by policy inclusion, so the question is where the inequality is strict. The callable controls reproduce every reference A-first per-instance cost exactly.

\begin{table}[ht]\centering\small
\caption{Tie-rule sensitivity over all 2,304 instances per row. All remaining cases tie, none favour a restricted control, and every median reduction is zero.}\label{tab:tiesensitivity}
\begin{tabular}{llrrrr}\toprule
Control & Tie rule & Strict & Ties & Mean (\%) & Maximum (\%)\\\midrule''']
for mode,label in [('reactive','Reactive'),('one_intervention','One-intervention')]:
 for tie,name in [('A','A-first'),('B','B-first'),('residual','Remaining baseline cost')]:
  x=ctl[mode+'_'+tie]['all'];parts.append(f"{label} & {name} & {x['strict']} & {x['ties']} & {x['mean_percent']:.3f} & {x['max_percent']:.3f} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
Table~\ref{tab:tiesensitivity} shows that reversing the alphabetic priority leaves the aggregate results unchanged on the symmetric grid. In contrast, the remaining-cost rule materially strengthens both controls. The primary results therefore use that rule. Table~\ref{tab:policies} separates the budgets; exact agreement at budget one for the one-intervention control is structural and was checked on every instance.

\begin{table}[ht]\centering\small
\caption{Primary comparisons using the remaining-baseline-cost tie rule. There are 768 instances for each budget and control.}\label{tab:policies}
\begin{tabular}{rlrrrr}\toprule
Budget & Control & Strict & Ties & Mean (\%) & Maximum (\%)\\\midrule''')
for b in [1,2,3]:
 for mode,label in [('reactive','Reactive'),('one_intervention','One-intervention')]:
  x=ctl[mode+'_residual']['by_budget'][str(b)];parts.append(f"{b} & {label} & {x['strict']} & {x['ties']} & {x['mean_percent']:.3f} & {x['max_percent']:.3f} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
The aggregate primary strict counts are 221 and 191, with mean reductions approximately 0.512\% and 0.456\%. These are positive differences within the model; no minimum percentage is imposed. They are smaller than the A-first results because some apparent planning advantage was avoidable tie loss. At $q=(4,4,1,1)$, budget three and cap one, the A-first versions of both controls have worst-case expected query cost four while the optimum is two. Under an attack on $B$, paying two to query the singleton $B$ ends the decision, whereas querying $A$ has the same limited-planning score but leaves future exposure. The remaining-cost rule selects $B$ and reduces the controls' worst-case expected query cost to two. The code reports the unchanged full commitment comparison separately: 1,040 strict improvements and 1,264 ties, with mean reduction 9.345\%, for its explicitly narrower policy class.

\subsection{Posterior representation}
For the same two-token, unit-cap and unit-price scalar task, quota-state evaluation is compared with the independent labelled-world solver at $q=(2,k,2,k)$, $k=2,3,4$. Values agree exactly. The world solver includes enumeration of its initial bit vectors. These small cases assess representation overhead, not large-scale throughput.
\begin{table}[ht]\centering
\caption{Identical scalar tasks with different posterior representations. KiB denotes 1024 bytes of peak traced allocation.}\label{tab:representations}
\begin{tabular}{rrrrr}\toprule
$N$ & Quota (ms) & Worlds (ms) & Quota (KiB) & Worlds (KiB)\\\midrule''')
for x in base['representation_benchmarks']:
 a=x['quota'];b=x['labelled_worlds'];parts.append(f"{x['N']} & {1000*a['median_seconds']:.3f} & {1000*b['median_seconds']:.3f} & {a['peak_python_bytes']/1024:.1f} & {b['peak_python_bytes']/1024:.1f} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}

\subsection{Population, budget and price scaling}
The systematic construction study contains 54 instances. For $k=2,4,6$, the quota families are S: $(k,k,k,k)$; Q: $(1,2k-1,k,k)$; and U: $(k/2,k/2,3k/2,3k/2)$. Each is crossed with budgets $1,2,4$ and prices $(1,1),(2,1)$. All three families have $N=4k-2$. S and Q have equal stratum sizes but different threshold and positive-count structure. U has stratum sizes $k-1$ and $3k-1$; its positive count $2k-1$ matches S. Thus quota skew and unequal stratum sizes are distinct axes, rather than different names for the same experiment. All three families are included in the reported study.

Each construction returns the complete curve and serializes its rational triples. Timing includes that serialization. Separately, three scalar solves at zero, half the certified saturation cap and the full cap must agree exactly with each curve. Table~\ref{tab:scalesizes} reports ranges across budgets and prices at each size/family. The complete 54-case records include all timing repetitions and metrics.
\begin{table}[ht]\centering\small
\caption{Construction-time and memory ranges across six budget/price combinations per row. Memory is peak traced Python allocation in MiB (1,048,576 bytes); $P_{\mathrm{norm}}$ is the largest normalized curve size after merging adjacent identical pieces.}\label{tab:scalesizes}
\begin{tabular}{rrlrrr}\toprule
$N$ & Family & Stratum sizes & Time (s), min--max & MiB, min--max & $P_{\mathrm{norm}}$\\\midrule''')
for N in [6,14,22]:
 for shape,label in [('balanced','S'),('unbalanced','Q'),('unequal_strata','U')]:
  a=[x for x in allsc if x['N']==N and x['shape']==shape];q=a[0]['q'];m=q[0]+q[1]-1;n=q[2]+q[3]-1
  parts.append(f"{N} & {label} & $({m},{n})$ & {min(x['median_seconds'] for x in a):.3f}--{max(x['median_seconds'] for x in a):.3f} & {min(x['peak_python_bytes'] for x in a)/1048576:.2f}--{max(x['peak_python_bytes'] for x in a)/1048576:.2f} & {max(x['metrics']['max_intermediate_pieces'] for x in a)} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
\begin{table}[ht]\centering\small
\caption{Detailed budget and price effects at $N=22$. $S_v$ counts distinct visited state--budget entries including terminal entries; $P_0$ and $P_{\mathrm{norm}}$ count pieces at the root and in the largest normalized curve, respectively, after merging adjacent identical pieces. Bits are maximum stored numerator/denominator lengths.}\label{tab:scaledetail}
\begin{tabular}{rrlrrrrrr}\toprule
Family & $B$ & Prices & $S_v$ & $P_0$ & $P_{\mathrm{norm}}$ & Bits & Time (s) & MiB\\\midrule''')
for x in [x for x in allsc if x['N']==22]:
 label={'balanced':'S','unbalanced':'Q','unequal_strata':'U'}[x['shape']];m=x['metrics']
 parts.append(f"{label} & {x['budget']} & $({','.join(x['prices'])})$ & {m['state_budget_pairs']} & {x['root_pieces']} & {m['max_intermediate_pieces']} & {m['max_stored_numerator_bits']}/{m['max_stored_denominator_bits']} & {x['median_seconds']:.3f} & {x['peak_python_bytes']/1048576:.2f} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
Root complexity can substantially understate construction work. For example, the symmetric $N=22$, four-token, unit-price case has '''+str(next(x for x in allsc if x['q']==[6,6,6,6] and x['budget']==4 and x['prices']==['1','1'])['root_pieces'])+r''' root pieces but '''+str(next(x for x in allsc if x['q']==[6,6,6,6] and x['budget']==4 and x['prices']==['1','1'])['metrics']['max_intermediate_pieces'])+r''' pieces in its largest normalized intermediate curve. The cumulative piece counts likewise sum normalized sizes, not constructor input sizes. A separate untimed diagnostic at $q=(1,11,6,6)$, budget four and prices $(2,1)$ records 156 triples in the largest pre-merge constructor input versus 109 pieces in the largest normalized curve. Across its 50,873 constructor calls, the corresponding totals are 268,468 input triples and 232,033 normalized pieces. These measurements distinguish temporary constructor lists from normalized curves and from all-operation lengths in the complexity accounting. They do not prove an asymptotic bound on rational growth or certify the cost of every larger instance.

\subsection{How many surcharge evaluations justify a complete curve?}
The reuse experiment preserves four simple two-token unit-price cases $q=(2,k,3,k+1)$ for $k=2,4,6,8$, and the two previously selected stress cases: $(3,5,5,3)$ at unit prices and $(2,5,3,4)$ at prices $(2,1)$, each with four tokens. The stress cases were selected from the earlier verification grid for their 34 and 35 pieces, before timing. For each case we request $r\in\{1,2,4,8,16,31,64,128\}$ caps. At $r=1$ the cap is half $Bc_{\max}$; otherwise the caps are equally spaced on $[0,Bc_{\max}]$. Complete construction plus evaluation is compared with $r$ independent scalar dynamic programs. The latter share only the transition helper cache within the batch; each cap has its own value cache. All paired values agree exactly.

\begin{table}[ht]\centering\small
\caption{Scalar-grid time divided by complete-curve time; ratios above one favour the complete curve. ``First'' is the smallest tested point count favouring the curve, not an exact crossover theorem.}\label{tab:curvework}
\begin{tabular}{lrrrrrr}\toprule
Quota & Pieces & $r=1$ & $r=8$ & $r=31$ & $r=128$ & First\\\midrule''')
keys=[]
for x in reuse:
 key=tuple(x['q'])
 if key not in keys:keys.append(key)
for key in keys:
 a=[x for x in reuse if tuple(x['q'])==key];rat={x['requested_caps']:x['grid_median']/x['curve_median'] for x in a};first=min([r for r,v in rat.items() if v>=1],default=None)
 parts.append(f"${key}$ & {a[0]['root_pieces']} & {rat[1]:.2f} & {rat[8]:.2f} & {rat[31]:.2f} & {rat[128]:.2f} & {first if first else '>128'} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
The first tested crossover for $(2,2,3,3)$ occurs at $r=16$, with a ratio of median times approximately 1.029. Table~\ref{tab:nearparity} shows the three-repetition ranges on either side and at this workload. At $r=16$ those ranges overlap: the measured advantage is positive but close to parity on this host, and does not establish a stable operational threshold. The ranges describe observed repeats, not confidence intervals.
\begin{table}[ht]\centering\small
\caption{Recorded timing ranges around the earliest tested crossover, $q=(2,2,3,3)$, budget two and unit prices. Each range spans three runs; times are milliseconds.}\label{tab:nearparity}
\begin{tabular}{rrrr}\toprule
Requested caps & Curve min--max & Scalar min--max & Ratio of medians\\\midrule''')
for x in detail['recorded_crossover']:
 lo,hi=x['curve_range_ms'];a,b=x['scalar_range_ms']
 parts.append(f"{x['requested_caps']} & {lo:.3f}--{hi:.3f} & {a:.3f}--{b:.3f} & {x['ratio_of_medians']:.3f} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
The study reports the cost of answering the requested points and distinguishes it from the extra guarantee of a complete curve. A single requested cap usually favours direct scalar evaluation. The retained 31-point stress cases show the cost of constructing many affine pieces, while larger reuse counts can amortize that work. Timing ratios are descriptive on this host, and an observed tested-point crossover is not a hardware-independent recommendation. Root curves also provide exact breakpoints and all unqueried parameter values, which the scalar grids do not.

\subsection{Planning overhead and the interpretation of query savings}
To keep computation separate from expenditure, Table~\ref{tab:planning} measures three controls on the same three states with unit prices, budget three and cap one. Cold time constructs whatever continuation information the public policy interface needs to respond to wait, attack $A$ and attack $B$, together. Warm time averages 300 already-cached decisions per repetition, then takes the median over three repetitions. The immutable record-list wrapper is excluded from this timing. The remaining-cost tie rule is used throughout.
\begin{table}[ht]\centering\small
\caption{Planning costs in wall-clock units, reported separately from query expenditure. Cold time covers all three announcements; warm time is per decision.}\label{tab:planning}
\begin{tabular}{llrr}\toprule
Quota & Planner & Cold (ms) & Warm ($\mu$s)\\\midrule''')
for x in planning:
 label={'reactive':'Reactive','one_intervention':'One-intervention','exact':'Exact'}[x['mode']]
 parts.append(f"${tuple(x['q'])}$ & {label} & {1000*x['median_cold_seconds']:.3f} & {1e6*x['median_warm_seconds']:.2f} \\\\")
parts.append(r'''\bottomrule\end{tabular}\end{table}
The exact planner's lower worst-case expected query cost does not imply lower total runtime or monetary operating cost. A deployment would need its own conversion from computation to cost and its own pattern of policy reuse. No such conversion is assumed here. The positive expenditure reductions, construction cost, decision overhead and cases of equality are reported as separate outcomes.
''')
section='\n'.join(parts)
section=section.replace(r'\begin{table}', '\n\n'+r'\begin{table}').replace('\\end{table}\n', '\\end{table}\n\n')
(M/'computational_comparisons.tex').write_text(section)
print('Wrote revised computational section')
