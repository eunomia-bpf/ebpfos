# Registration source pairs

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair tracepoint/probe reads through their native descriptor and callback object, including erased pointer slots; retain stores and unknown residuals | Unmeasured; expected immediate gain 0 while source writers remain unresolved. WK acceptance pending | Eleven existing compiler-control variants pass; KVM not run |

The C++ query materializes only `trace_event_reg` and `tracepoint_add_func`
from the canonical linked IR, read in place with its BTF. At each of four
registration/unregistration calls, the unpartitioned probe domain has 206
functions. Source projection retains 289 initialized descriptor/tracepoint
pairs with one probe each, plus an unresolved residual. This is partial
source-flow evidence, not a whole-image binding discovery or closure count.
Public inputs stay open even when known descriptors are immutable. Copies,
partial/atomic writes and unknown stores retain conservative candidate domains.
Erased slots supply values, never a callable prototype or pointer authority.

Final static-call controls include erased-slot stores and their writer
origins. The indirect suite passes on retry, and three final-plugin discovery
controls are unchanged. The first Clang attempt reported malformed libbpf
header bytes and crashed; the subsequent header matched the pinned commit,
with no header edit. Its cause remains unresolved.

WK `132432` remains 2,904 own-body / 2,696 closure-complete, with 2,168
indirect-call and 134 binding barriers. No SC regression is reported there.
Saved priorities remain clock read (1,491 core / 14,389 image roots) and APIC
read (1,485 / 14,368); both sets remain open. No SC image round was launched.

[CSV](registration-pairs-20261010.csv). Raw:
`results/sc-registration-pairs-20261010.tar.gz` (source queries, intermediate
refusal counterexample, compiler-control trees/logs, tested inputs/tools,
commands and extraction script). No admission or execution gain is claimed.
