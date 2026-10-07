# Callback field copies

The C++ LLVM analysis now records nominal callback-field copy dependencies
and solves their initializer/store values to a fixed point. In the saved
canonical IR/BTF it records **66 copy edges** across 1,557 discovered fields
(previously 1,541). The additional fields include typed loads used as copy
sources, even when those fields are not themselves called.

It recovers **60 additional stored-target edges** in three fields:

| Source field | Previous known targets | After source-copy analysis |
| --- | ---: | ---: |
| `ftrace_ops.saved_func` | 9 | 12 |
| `perf_buffer.free_aux` | 1 | 2 |
| `pr_cont_work_struct.func` | 40 | 96 |

Targets come from initializers and stores, including values copied from
another nominal field; sharing a function prototype creates no dependency.
Reports identify a field by BTF record/member IDs, since displayed type names
can repeat. Correcting unresolved-index attribution also removes 29 formerly
recorded field-target edges: an uncertain address is retained as an unresolved
memory effect, rather than assigned to field zero. Prototype checks
remain separate from target-set completeness and body availability.

All canonical field sets remain open: erased destinations, memory copies,
opaque code effects and incomplete registrations remain obligations. There
are still 23 closed call sites, 21 lowered calls, 14 encoded private callback
parameters and 3,447 remaining indirect sites. Source-copy discovery supplies
no configured-image admission evidence.

The compiler control includes a cycle between two different source fields,
seeded by two methods and NULL. Both sets close; an externally supplied
callback propagated into another copy cycle keeps both sets open. A partial
load/store control also remains open. An indexed-load control reproduces an
old false closed set: the second field was incorrectly attributed to the
first field and its target. It now remains unresolved. The lowering encodes a copy dependency
group only when every producer and reader uses a supported representation,
and records source-field edges in its typed publication table.

Raw compiler evidence: `results/sc-field-effects-20261007/`:
`discovery-final.json`, `source-summary-final.json`, `target-changes-final.json`,
`controls-final.log`, `indexed-before.json`, `lower-final.log`,
`bindings-final.json` and `static-controls-final.log`.
The [source preservation argument](../../docs/idioms/function-pointer-calls.md)
extends across any finite execution of supported field copies. Unresolved
memory effects continue to prevent canonical field encoding.

M2's existing closure analysis reports **zero additional functions leaving
the indirect-call barrier** in this step. The cumulative result remains
[eight functions leaving it](INDIRECT-MEASUREMENT.md): seven reach an
unavailable body and one awaits admission. Both sides use the same frozen
admission input; its headline remains 73/21,462 (0.3401%). This controlled
comparison does not replace M2's separately advancing shared headline.
Raw incremental measurement: `measurement-final/measurement.json` in the
run above; cumulative measurement: `measurement-total/measurement.json`.

Static-call targets, prototypes and unresolved obligations are unchanged
after correcting indexed field attribution. The corrected static-call
measurement remains [53 functions leaving unavailable bodies](MEASUREMENT.md).

Callback producer discovery now also maps optimized IR arguments back to
their original BTF source parameters. Its constructor control has a removed
object parameter and an inlined helper: the callback's IR argument 0 maps to
source argument 1 and retains both compatible targets. Debug variables from
the inlined helper cannot supply the constructor's source parameter number.
This fixes the previously omitted constructor producer.

In the canonical IR it recovers two additional callback-argument sites
(1,447 to **1,449**), each at IR argument 6 / BTF source argument 7. Existing
callback sites are retained. Stored target sets, call target sets, prototype
compatibility and completeness are unchanged. The report now includes the
source callback prototype and candidate BTF compatibility; it gives no IR
ABI verdict for a producer without an actual callback call. The effect-ledger
completeness flag remains false. Raw:
`producer-scope-discovery.json`, `producer-scope-comparison.json`,
`producer-scope-value-comparison.json`, `producer-scope-controls.log` and
`producer-lower.log` in the compiler run above. This is discovery evidence,
not a new execution or admission result.
