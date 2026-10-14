# Remaining native bindings in bulk

| Group / rule | Size | Newly registered | Newly admitted eBPF | Check |
|---|---:|---:|---|---|
| Original keyed/retained C prototypes | 2 | 2 | WK pending | KVM1,780 IDs/register0;1,778 old prototype graphs unchanged |
| Direct caller imports | 18 | 0 | WK pending | 32 new native calls; compile16→16, no losses |
| Unavailable /deferred bindings | 31 /7 | 0 | 0 measured | Missing BTF FUNC /zero current BusyBox paths |

[Complete40-entry list/reasons](remaining-bindings-bulk-20261014.csv),
[paired callers](remaining-bindings-bulk-20261014-callers.csv),
[counts/identities](remaining-bindings-bulk-20261014-summary.csv).
Both APIs affect173 overlapping WK125904Z paths. None of their18 direct callers
is an executed root.210/248 historical bindings have registry mappings;38 remain.
SC keeps targets/stored values; V keeps caller/SHA buffer contracts.

The NULL idle key uses its owning unit's original `__typeof__` prototype record;
SHA uses its original keyed FUNC.21 generic controls pass. No entry differential,
new KOperation, verifier change or program execution.

WK: `.build/p-remaining-bindings-bulk-20261014/image` SHAfd75117ab8d1,
[compiler definition](remaining-bindings-bulk-20261014.def), separate
[capture definition](remaining-bindings-bulk-20261014-capture.def), prior verified
`.build/p-trace-bindings-bulk-20261014/compiler/types.so`.

Raw: `results/p-remaining-bindings-bulk-20261014/` (compressed source retention,
selection, controls, failed/resumed same-image links, owned registry-only KVM,
final comparison). A negative control overwrote the initial definition; that
preliminary comparison is withheld. The restored1,780-entry list adds32 imports.
A literal IR audit differs on generated anonymous type numbers and adds no
body-equivalence claim. Original C sources receive no body rewrite. Canonical
assets are borrowed; raw remains until analysis and three CSVs are pushed.
