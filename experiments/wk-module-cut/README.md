# Complete module cuts

One scoped experiment measures 8250 (129 original functions), tracefs (52) and
pidfs (33), with the latest committed compiler frozen at launch. Every module
member is retained as real eBPF; original functions outside that module must
use registered native kfuncs. A missing outside binding is a boundary failure,
never permission to compile that outside body or insert a placeholder.

[members.csv](members.csv) retains the complete source-unit selections from
[the readiness census](../../docs/history/wk-runs/wk-module-readiness-20261015/analysis.md).
[outside-apis.csv](outside-apis.csv) selects direct outside APIs missing from
the current compiler definition for the existing BTF/ELF bulk registrar.
Original prototypes, native bodies, flags, trust/lifetime obligations and KVM
configuration/limits remain. The measured compiler still refuses unresolved indirect targets; the next mechanism is checked open-boundary dispatch, with actual BTF and native C ABI checks.

Default target is 8250. Compiler/own-body counts and normalized failure classes
will decide whether its remaining work is clearly larger than tracefs. No
module replacement or execution is claimed by load-only admission.
