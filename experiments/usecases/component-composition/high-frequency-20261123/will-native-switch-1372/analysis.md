# Native high-frequency scoped selection (RQ4)

Job1372/trial1795528759336894965 and standalone reader1375 return0. The
frozen c642 Native image, prepared A/B two-function pair,6144MiB/four vCPUs,
nginx selected/peer, PostgreSQL,2000 cycles,20ms hold and2s drain remain
unchanged. Both versions load once into disjoint staging scopes; two
preloaded policies make4000 scoped selection updates. These are2000
selection/rollback cycles, not4000 cold component loads or retirements.
Image CC/LD/AR0/0/0, additional component frontends0.

| Observation | Result |
|---|---:|
|A /B actual execution tiers|2 trusted each,0 verified|
|A /B entry publication/restoration|2 /2 each; errors0/0|
|Successful /failed policy updates|4000 /0|
|Complete selected two-function operations|816,749|
|Initial version A /B among complete operations|407,822 /408,927|
|Observed mixed complete operations|0|
|Peer /unknown-scope entry events|0 /0|
|Operations spanning a complete update interval|288|
|Scope-origin deferred completions crossing an update|5807|
|Operation-owned subset of those completions|179|
|Unfinished selected work|96|
|Window-orphan inner /outer-exit records|1 /1|
|Four-CPU loss counter sum /reader return|0 /0|
|nginx /peer /database workers and pg_amcheck|all return0|

Operation rows pair actual task/PID/pipe identity at outer entry, inner
entry and outer return. Version-operations.csv confirms that both labels
appear in the nonempty denominator. Zero observed mixtures is a finite
instrumented result. Static call-surface evidence and the direct-call
attribution/counter limits are recorded with the fixed control; the literal
labels alone are not a per-program hardware witness.

The single orphan pair has a concrete boundary cause in window-prefix.csv.
PID115/taskffff88810469adc0/pipeffff8881002d5600 enters A at
56.266054s, before the strict window begins at56.266696s. The first B
selection completes at56.269876s; the same operation's inner entry and
outer return still record A at56.270213s/56.270215s. Its next operation
records B at56.271245s/56.271247s/56.271250s. Exact CPU1 capture line
numbers are retained. Thus an operation already in flight keeps its old
decision across the observed update, and the next operation takes the new
one. The prefix operation stays outside the strict816,749 denominator;
the checker retains its boundary orphan counts instead of rewriting them.

Selection1/2 syscall medians are232/233 microseconds; their maxima are
17.343/10.560ms. Full per-update rows and overlapping getpid completion
gap distributions are retained. These are concurrent-host policy-control
latencies, not an all-CPU quiescent pause. No isolated performance ratio is
claimed beside the normal-verifier census.

Overall coverage remains open for96 selected work items unfinished when
tracing stops and the boundary-censored operation. Completion after an
update does not observe a callback's composition decision; deferred-version
inheritance and complete retirement remain open. Three generic midrun
client snapshots remain null/absent in the application summary. None is
filled from the successful worker return codes.

The unchanged raw guest archive is retained in transport parts, with all
four CPU streams, probes and final per-CPU stats. Full compressed operation,
work and transition rows, load receipts, application records and the prefix
case accompany this analysis. Serial remains at the persistent source path
recorded in transport.json. AOT fixed/switch outcomes are separate runs.

Configuration provenance: `configuration.json.gz` preserves 2 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
