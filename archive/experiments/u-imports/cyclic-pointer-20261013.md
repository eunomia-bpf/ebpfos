# Source-checked loop pointer joins

Calls and stores now share a C++ source-origin analysis that accepts grounded
pointer cycles. Every pointer alternative must be eligible, and every node
must reach a source argument, object, load, ordinary direct-call result or
permitted NULL arm. A loop backedge supplies no non-null fact. The exact
source NULL check or existing checked caller evidence must still establish
non-null at the use. Incoming-edge proof recursion is separately guarded:
two joins cannot justify each other. Integer addresses, poison, undefined
values and unrooted cycles refuse. Linux instructions remain unchanged.

The change also removes a duplicated store-origin restriction that previously
stopped before the shared use-site proof. Checked loads and ordinary call
results can supply nonzero-address candidates, without granting pointee type,
lifetime, writer authority, publication or read permission. An opaque call
still counts as an unknown writer. All initializers and construction, linked
and deleted phases remain obligations under the
[memory model](../../docs/idioms/memory-model.md).

| Check | Result |
|---|---|
| Canonical source argument analysis | 1,213 to 1,223 of 29,820 pointer formals; ten additions, no losses, twelve rounds |
| Source writer candidates | 599 to 1,184 nonzero-address store candidates across 265 changed field rows |
| Effective field nullability | All 2,212 recorded fields remain nullable; zero reader promotions |
| Host proof controls | 119 arguments, 55 fields, 25 normal-return summaries, eight constructor compatibility, 29 assembly scope, thirteen contract emission; all pass |
| Existing buffer contracts | Non-null caller set retains two non-null buffer/count pairs; nullable zero-size caller set retains zero non-null contracts; instructions preserved |
| KVM pointer-contract controls | 33 pass: eleven admit, 22 reject; load only |
| Separate native Linux differential | 2,048/2,048 complete result and input records match |
| Primitive fixture before/after | Both admit: 210 processed instructions, twelve total/peak states; no original admission gain |
| Annotations / new KOperations / kernel changes | +0 (manual total one) / zero / zero |

The source-only queries read the canonical linked IR and BTF in place; they
are not a whole-image compilation or admission batch. The ten new contracts
are `sched_balance_find_dst_cpu:0`, `ftrace_free_pages:0`, `free_htab_elem:1`,
`lruvec_unlock_irq:0`, `drain_pages_zone:1`,
`__do_trace_mm_setup_per_zone_wmarks:0`, `put_arg_page:0`,
`acpi_ps_free_field_list:0`, `reserve_range:1` and
`hidinput_configure_usage:0`. Every recorded caller satisfies source evidence
for those exact arguments. The raw caller table retains the other arguments
that do not satisfy it; no whole-function trust follows. `put_arg_page` occurs
21 times in the canonical BusyBox trace. The completed WK212637 flags admit
none of these ten bodies; two were not compiled. These contracts are not
projected admission gains, and every actual call must pass L1's checks.

The two field queries use the same canonical BTF, so their 2,212 fields are
comparable to each other. Earlier U reports used a different BTF and tracked
1,643 fields; those populations are not treated as a compiler delta.
Scalar write-authority tables and writer-site reports are byte-identical.
Unknown writer sites remain 96,668, source sites 65,590, and unresolved
destinations 40,722. Ring descriptor/info/data fields and the zone CPU fields
retain their exact earlier counts, including NULL initializers. No
construction or publication phase is promoted.

The C fixture retains a pointer PHI and select after ordinary source SSA
construction. An existing source NULL check guards each use; its bounded
source loop either keeps the pointer or selects NULL. The old compiler
infers zero contracts/tags and the new compiler infers one, without inserting
a branch. Its primitive probe-read baseline already admits; the new BTF tag
adds a checked caller obligation. Both actual loads retain the same verifier
work. A separate native guest runs the original C source; candidate execution
uses the compiled eBPF. No original kernel entry or shared field executes.
The final test-helper build emits bit-identical measured contract bitcode.

The field counterexample initially retained an obsolete origin refusal despite
the exact loop NULL check. Sharing the graph fixes it. A subsequent assertion
mistakenly expected the opaque-call field to become closed: its stored value
is checked, but the call itself remains an unknown writer. The final control
requires that refusal. Both failed host outputs remain in raw evidence.
Another diagnostic mistakenly invoked the buffer preparation utility without
its required inputs; the corrected two-input checks above pass. No failed
host invocation is represented as an admission result.

Raw: `results/u-cyclic-pointer-origins-20261013/`, compressed commands,
source tables, field tables, compiler snapshots, host controls, objects,
input records and complete KVM serial/guest/verifier output. The
[CSV](cyclic-pointer-20261013.csv) extracts the affected arguments and fields,
controls and identities. LLVM and Clang are 18.1.3. Candidate L1 image
`537ff7025036` and separate canonical native image `b068d04e3e74` are reused
without copying; full hashes are in the extract. The
[runner](cyclic-pointer-20261013.py) reproduces the focused differential and
load controls.

The active sole WK run froze its compiler before this step. Acceptance in the
next containing run remains pending. `_find_next_bit` and
`pcpu_next_md_free_region` still need typed saved pointer transport and full
runtime completion before their finite steps replace the originals. The
[regression readback](regression-and-loop-screen-20261013.md) remains separate
from this compiler change. Original admissions, BusyBox closure gain and
all-eBPF boot gains remain zero for this step.
