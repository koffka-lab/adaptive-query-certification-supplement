from pathlib import Path
import json
r=Path(__file__).resolve().parent;s=json.loads((r/'results'/'submission_benchmarks.json').read_text());stress=json.loads((r/'results'/'curve_stress.json').read_text())
lines=[r'''\section{Computational comparisons}\label{sec:comparisons}
The structural checks above verify the implementation on the declared finite domain. We separately evaluate three computational questions: the cost of replacing labelled posteriors by quota states, the cost of constructing a full parameter curve, and the query-cost consequences of limited planning. These measurements use Python 3.12.16 on a Linux x86-64 shared host reporting an AMD EPYC 9V74 processor, with the same exact-arithmetic implementation and specified finite model. CPU frequency and host contention were not controlled. They are not comparisons with all available stochastic-game software.

\subsection{Posterior representation and parameter evaluation}
Table~\ref{tab:representations} compares quota-state evaluation with the independent labelled-world solver for the same two-token, unit-cap, unit-price task. The states are $(2,k,2,k)$ for $k=2,3,4$. Both implementations return exactly the same value. Timings are medians of three sequential runs with memoization caches cleared before each run; no other benchmark runs concurrently. A separate instrumented run records peak Python allocations with \texttt{tracemalloc}. These figures exclude interpreter and native-library memory and are not process resident-set measurements. The world solver includes the cost of enumerating its initial bit vectors.

\begin{table}[ht]\centering
\caption{Identical scalar tasks with two posterior representations. Milliseconds are medians of three runs; KiB denotes 1024 bytes of peak traced Python allocation.}\label{tab:representations}
\begin{tabular}{rrrrr}\toprule
$N$ & Quota (ms) & Worlds (ms) & Quota (KiB) & Worlds (KiB)\\\midrule''']
for x in s['representation_benchmarks']:
 a=x['quota'];b=x['labelled_worlds'];lines.append(f"{x['N']} & {1000*a['median_seconds']:.3f} & {1000*b['median_seconds']:.3f} & {a['peak_python_bytes']/1024:.1f} & {b['peak_python_bytes']/1024:.1f} \\\\")
lines.append(r'''\bottomrule\end{tabular}\end{table}
The quota representation reduces both time and traced allocation on these instances. This supports the benefit of posterior compression within the implementation; the small population range does not establish large-scale throughput.

Table~\ref{tab:curvework} compares full curve construction, followed by 31 evaluations, with 31 independent scalar dynamic programs. The first four instances use $q=(2,k,3,k+1)$, $k=2,4,6,8$, budget two, unit prices and caps $i/15$ for $i=0,\ldots,30$. Two additional stress cases were selected after examining the earlier verification grid: the unit-price case with 34 pieces and the overall 35-piece case. Their cap grids are $i Bc_{\max}/30$. Selection was based on curve complexity before timing, not on measured speed. All paired scalar values agree exactly. The two methods return different amounts of information: the curve additionally certifies every cap between and beyond the requested points.

\begin{table}[ht]\centering\small
\caption{Complete curves versus 31 independent scalar solves. Times are medians of three runs in seconds.}\label{tab:curvework}
\begin{tabular}{lrrrrr}\toprule
Quota & Prices & Budget & Pieces & Curve (s) & Grid (s)\\\midrule''')
for x in s['curve_benchmarks']:
 lines.append(f"${tuple(x['q'])}$ & $(1,1)$ & 2 & {x['segments']} & {x['full_curve']['median_seconds']:.4f} & {x['scalar_grid']['median_seconds']:.4f} \\\\")
for x in stress['cases']:
 lines.append(f"${tuple(x['q'])}$ & $({','.join(x['prices'])})$ & 4 & {x['segments']} & {x['median_seconds']['curve']:.4f} & {x['median_seconds']['grid']:.4f} \\\\")
lines.append(r'''\bottomrule\end{tabular}\end{table}
Full curves cost less on the four two-piece instances. On the 34- and 35-piece stress instances, complete curve construction costs more than 31 scalar solves. The benefit is therefore complete parameter coverage and reuse, with a workload-dependent construction cost; universal speed superiority is not claimed. The examples also explain why the complexity statement in Section~\ref{sec:algorithm} retains the number of intermediate affine pieces.

\subsection{Query cost against adaptive planning controls}
We compare the exact minimax policy against two adaptive controls and the closed commitment benchmark. The \emph{reactive baseline} selects, after each announcement, an action minimizing its current charged price plus the expected fixed-price optimal continuation $V$. It ignores future interventions but observes every current target and label. The \emph{receding one-intervention} control plans with at most one remaining intervention, then replans after the next label using the actual remaining budget. After a current attack its planning continuation is $V$; after a wait it uses $W_{1,\Delta}$ when a token remains. At zero remaining tokens both controls use $V$. All minimizing ties select $A$.

Each control is evaluated against its own optimal adaptive adversary, retaining the actual budget and the same public information. Thus the comparison is between worst-case expected costs in one game, not costs under separately sampled attack sequences. The exact policy must weakly dominate these restricted response rules; the empirical question is how often the inequality is strict and by how much.

The declared comparison set contains every $q\in\{1,2,3,4\}^4$, budgets one through three, caps $1/2,1,2$, and unit prices: 2,304 instances. The one-intervention control matches the exact policy at budget one, as an additional implementation check. Table~\ref{tab:policies} retains every instance, including ties. Cost reduction is $(C_{\mathrm{control}}-W)/C_{\mathrm{control}}$; the mean is an unweighted descriptive mean over this grid, not an estimate for an application population.

\begin{table}[ht]\centering\small
\caption{Worst-case query cost relative to three controls, over all 2,304 declared instances. Every remaining instance is a tie; there are no cases where the exact value is larger.}\label{tab:policies}
\begin{tabular}{lrrrr}\toprule
Control & Strict improvements & Ties & Mean reduction (\%) & Maximum (\%)\\\midrule''')
for key,name in [('reactive_baseline','Reactive baseline'),('receding_one_token','Receding one-intervention'),('commitment','Initial-responsive commitment')]:
 x=s['policy_summary'][key];lines.append(f"{name} & {x['strict_improvement_cases']} & {x['ties']} & {x['mean_cost_reduction_percent']:.3f} & {x['maximum_cost_reduction_percent']:.3f} \\\\")
lines.append(r'''\bottomrule\end{tabular}\end{table}
The median reduction is zero for every control because more than half of the instances tie. Positive reductions identify cases where retaining the full budget in the planning state changes policy quality. It also does not establish universal practical benefit: exact planning incurs computation, while the simpler controls can be sufficient on many states. The full per-instance rational costs, timing repetitions and source hashes are included in Supplementary Code and Data.
''')
(r.parent/'manuscript'/'computational_comparisons.tex').write_text('\n'.join(lines))
