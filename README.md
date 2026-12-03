# Supplementary Code and Data

Paper: Adaptive Query Certification under Budgeted Transient Cost Disruptions
Author: Koffka Khan; release TCJ-FCI-3.2.1, 3 December 2026.

## Reproduction

Clone this repository or extract its ZIP download into an empty directory. It has `research/` and a sibling `manuscript/` output directory. Python 3.12.16 was used. The exact solver, controls, interface and verification use the standard library. Matplotlib 3.10.8 and NumPy 2.3.5 support plots/analysis. No GPU, external dataset, network access or random seeds are required.

Run sequentially from the repository root (timing scripts must not run concurrently):

```bash
python research/run_audit.py
python research/verify_intervals.py
python research/verify_formulas.py
python research/analyze_results.py
python research/submission_benchmarks.py
python research/curve_stress.py
python research/revised_controls.py
python research/verify_policy_execution.py
python research/scaling_study.py --phase scaling
python research/scaling_study.py --phase reuse
python research/stratum_balance_extension.py
python research/planning_overhead.py
python research/verify_revision_details.py
python research/write_revision_tables.py
python research/make_figures.py
```

Scripts overwrite their own outputs. Preserve a copy of the supplied results when comparing runs. The original full audit took about eight minutes; expanded timing and separate memory/instrumentation batches take additional minutes depending on hardware. `write_revision_tables.py` requires all completed outputs and regenerates the current manuscript comparison section. `write_benchmark_tables.py` is the earlier comparison generator, retained for provenance; it is not used to generate the current manuscript.

## Policy use

Run this Python example from the `research/` directory, or add that directory to Python's module search path.

```python
from certification_policy import CertificationPolicy
policy = CertificationPolicy(prices=(1, 1))
session = policy.session(m=4, n=3, K=2, t=0, budget=2, cap=1)
# Before each query receive target=-1 (wait), 0 (A attack), or 1 (B attack).
record = session.query(target=0)
# Obtain the truthful binary label from the record source, then update:
session = session.observe(record, label=0, target=0)
# Continue until session.verdict() is not None; then session.certificate().
```

Record IDs 0..m-1 belong to A, the next n to B. Acceptance means the original subgroup count is at most the original cutoff. An attack spends a token regardless of which record is selected. Initially decided problems return no query. Invalid targets, contradictory observations and repeated post-certificate updates are rejected. The immutable reference wrapper copies identity lists/history; it is not a large-store optimized data structure. Mode choices are `exact`, `reactive`, `one_intervention`; tie rules are `residual` (primary), `A`, `B`.

## Results and provenance

`budget_game.py` is unchanged from the preceding verified solver. Its original source hashes remain valid in `audit_summary.json`; unchanged verifier hashes accompany `interval_certificate_summary.json` and `formula_certificate_summary.json`. The core outputs include all 9,375 curves in `quota_grid.csv`, exact selected curves, commitment equality regions and the complementarity witness. The earlier timing and policy files remain as complete comparison records; they are not substituted for new measurements.

New files:
- `revised_policy_comparison.csv`, `revised_controls.json`: all 2,304 instances under each of six mode/tie combinations, plus aggregate and per-budget results. A-first per-instance values match the earlier outputs exactly.
- `policy_execution.json`: all 1,578 executed-policy root comparisons, including exact breakpoints, independent world optima and certificate/tie counts.
- `scaling_study.json`: 36 cases across three sizes, two quota structures, three budgets and two price pairs. Its `unbalanced` shape denotes quota skew with equal stratum sizes.
- `stratum_balance_extension.json`: 18 additional unequal-stratum cases, preserving population and positive count relative to the symmetric cases. Together these form the 54-case construction study.
- `cap_reuse.json`: 48 workloads, six cases by eight requested-cap counts. Exact scalar and curve values agree on every requested point.
- `planning_overhead.json`: nine mode/state combinations; cold planning and warm decisions kept separate from query expenditure.
- `revision_detail_checks.json`: pre-merge versus normalized constructor counts for one workload, all 213 additional fractional-price/high-budget policy cases, and timing ranges derived from recorded crossover repetitions.

Scaling instrumentation counts distinct visited state-budget entries, retained value pieces, cumulative normalized pieces, the largest normalized curve after adjacent identical pieces are merged, and maximum numerator/denominator bit lengths in stored triples. The historical JSON keys `max_intermediate_pieces` and `constructed_pieces_total` mean maximum and cumulative POST-MERGE normalized curve sizes, respectively; they are retained to preserve the original benchmark records and source hashes. They do not measure raw constructor inputs or all-operation lengths T. `verify_revision_details.py` measures both pre-merge and post-merge sizes for the declared diagnostic. It does not measure every temporary Fraction arithmetic operand. Construction timing includes serialization; policy timing does not include the record-session wrapper. Timing, tracemalloc and metric-instrumentation runs are separate and use fresh caches. Core benchmark and new result files record source hashes. SHA256SUMS.txt covers every delivered supplementary file.

Timing uses wall-clock measurements on a shared virtualized CPU host; frequency and host contention were not controlled. Peak traced allocation is not process resident memory. All data are generated by the included scripts; there are no personal or third-party observational datasets. AI use: None. The author is responsible for the content.

## Public repository

https://github.com/koffka-lab/adaptive-query-certification-supplement

This public supplement contains the code, generated data and figure assets supplied with the manuscript. The scientific code and recorded results are unchanged from release TCJ-FCI-3.2.1. Documentation has been adapted for repository distribution.
