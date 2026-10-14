# Checked native status through aggregate transport

| Rule/group | Size | Functions newly admitted | Differential |
|---|---:|---|---|
| Follow the defined low status word through aggregate SSA; retain returning stack identity | 2 affected callers in a 6-caller scoped comparison | WK pending; `kernel_clone` newly compiles (201 slots), no losses | One host family: 4,096 return/store/count pairs match; 49 controls +14 read regressions pass |

Raw: `results/p-native-assembly-frontier-20261014/`.
[Summary](native-status-transports-20261014.csv),
[all scoped verdicts](native-status-transports-20261014-callers.csv),
[WK P frontier](native-status-transports-20261014-frontier.csv).

WK `112157Z` ranks `kernel_clone` and `copy_process` at 183 overlapping BusyBox
paths each. The existing checked store boundary gains one import in each.
`copy_process` retains its separate DF/exception-recovery stop; four other
callers retain their recorded stops. Full aggregate escapes, pointer-status
accesses and wider observations still refuse. No flags or bounds are guessed.

Borrowed `125904Z` prepared IR, selected P assembly callers only. Both arms
use the same 1,595-entry image, definition and frozen `093522Z` lowering recipe;
only the status consumer and its retained per-call stack fact differ.
The host differential uses modeled register/C callees, not Linux native bodies
or KVM execution. No new registration, image, KOperation, guest or full run.
The initial RSP/DF proposal duplicated an existing case and failed to build;
it is withdrawn, with its source and diagnostic retained raw.

WK handoff: `.build/p-native-assembly-frontier-20261014/types.so`, current
`.build/p-native-unused-bulk-20261014/image` and `native-unused-bulk-20261014.def`.
P keeps native/extern binding; V keeps live caller types and hardware/context
contracts; SC keeps indirect target sets. WK measures Linux admission next.
