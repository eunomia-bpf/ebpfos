# Switching inode classification and process deletion policy

Linux `d_flags_for_inode` and `pid_delete_dentry` now run as one replaceable
component under the BusyBox workload. Final separate native/eBPF KVM guests
match 144 requests, eight calls held between the two functions, eight switches
and eight partial-publication rollbacks, with zero failures. This adds two
private BusyBox originals, bringing that inventory to sixteen. Live Linux
routes replaced remain zero; WK's admission metric is unchanged.

Both functions admit with complete closures in WK's open-boundary table.
Classification owns live `inode.i_opflags` cache state. The process-directory
`d_delete` implementation inspects the same dentry/inode graph and its process
list head. They have real Linux callers in dcache and procfs. The
[selection](dentry-group-selection.csv) preserves the named admission rows.
The selection raw also inspected `d_op_flags` and `inode_just_drop`; neither
belongs to the selected pair or receives new runtime coverage.

The important counterexample was functional, despite successful verification.
In `results/rt-dentry-group-20261014-10/`, both versions admit and all requests
finish, but compiled execution reports 68 incorrect deletion decisions for
live processes. Every other observed source field matches. A separately lowered
callee expects a pointer to a packet containing the source address; the caller
passes its direct dentry pointer. Both use an LLVM pointer register and retain
the same logical source prototype, so the previous import check accepted them.
The callee reads the wrong address word and reports the process absent.
[All 68 differences](dentry-group-packet-counterexample.csv) remain recorded.

The generic source-type comparison now includes the compiler's scalar-tail ABI
marker. The exact observed late import refuses at `v1_pid_delete_dentry` before
publication. The component build checks its source declarations and definitions
first, then composes their IR before ABI lowering. Existing C++ passes therefore
transform every caller and callee together. Both full original functions remain
independently verified global subprograms inside the one component object;
calls within the group are direct. There is no handwritten adapter, substituted
Linux body, native fallback, new KOperation or verifier change.

Two additional preparation repairs retain exact source types and ordinary ELF
linking. Libbpf's `mode(byte)` enum declaration changes an unsigned packed enum
into signed storage. BTF-driven C++ header emission now gives named enums their
actual width and signedness through fixed underlying types. Enum constants
can have signed integer metadata even when their enum storage is unsigned;
the source comparator checks the storage type and compares each constant's
mathematical value with an extra sign bit. Signed minus one stays distinct from
unsigned all-ones. Anonymous enum spelling remains unchanged and still faces
normal source/BTF compatibility checks.

New generated helpers can lack `nounwind`, causing native `.eh_frame` records
even after `uwtable` is removed. BPF ELF preparation now applies BPF's
no-exception-unwind target contract and refuses actual personality/EH paths.
The observed provider and entry executable sections, 720 and 2,240 bytes, remain
identical across this repair. Host controls reproduce the ordinary link failure,
verify unchanged code, link successfully afterward, and refuse real exception
control flow. No bytecode is patched or hidden from the verifier.

The new group uses WK's actual captured open-boundary compiler binaries and
seven-stage recipe. The original runtime C is built independently with its
preceding verified recipe. Applying the newer recipe to that runtime loses a
ledger cursor bound and rejects at 2,254 processed instructions: `math between
mem pointer and register with unbounded min value is not allowed`. That scoped
compiler regression remains available to U; no causal pass has been isolated.
Keeping the already admitted eBPF runtime independent lets this component step
proceed. Both compiler records and actual tools are retained. The final manager
has the same executable sections as the preceding passing placement manager.

The fixture owns 1,280 bytes: a `proc_inode` with embedded inode, an empty
operations record, a dentry, a PID prefix, one list-node marker, a 48-byte
observation and padding. Four pointer cells refer to supplied objects. Reporting
checks their expected relationships; for compiled records it derives an address
base from the contained inode anchor, and for native records uses the native
allocation directly. Only reporting converts these addresses to selectors;
source execution retains actual addresses. This is constructed private state,
not execution of Linux's inode/PID constructors or complete process lifetime.
All callback fields are NULL. The test covers seven classification values and
both deletion decisions, but not non-NULL lookup/get-link callback branches.

The existing compiled C runtime loads each candidate, checks symbol/BTF/layout
contracts, closes and drains two supplied entries, records both registration
cells with their inverses, publishes the group, and closes old programs after
actual call return. A held request has completed classification but not deletion;
it blocks drain, publication, new admission and retirement. A stale second
registration forces reversal after the first was applied. Retry preserves the
current inode cache and graph. No switching lookup or accounting is inserted
into the original Linux bodies. The request transport explicitly supplies its
entry records; general source registration/user discovery remains open.

Final raw: `results/rt-dentry-group-20261014-11/`, two owned four-vCPU, 1-GiB
KVM guests on Linux 7.1.8 #6, Clang/LLD 18.1.3. Image SHA256:
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`;
libbpf SHA256:
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
Native original functions execute only in the separate oracle guest. The selected
bodies need no registered native import; existing stock helpers/substrate remain.

Each guest completes 128 FIFO-acknowledged BusyBox mount/file requests, eight
held requests and eight requests after switching: 144 calls to each original,
288 total. Forty reset batches cover eight mode patterns, NULL classification,
automount changes, process present/absent states and ten real source cache
updates. Nine loads/publications/closes, 49 expected refusals and final entry
removal pass. Old and new code reuse one owned map ID.

Twenty-six differential checks compare four complete native/eBPF histories,
all source returns, current cache state, map identity and publication contracts.
An independent decoder reconstructs every normalized owned byte, including
inactive fields and padding, from actual emitted BTF offsets. Two inode BTF IDs
are accepted only after all layout versions, fields, sizes and canonical types
are identical; the initial unique-ID extraction refusal is retained. Both source
entries receive named independent verifier success on every load. Source
programs process 735 / 708 instructions, with 411 / 412 slots and ten function
records. The runtime processes 4,990. The limit remains 1,000,000.

| Observed operation | Native median | Compiled median |
|---|---:|---:|
| Preparation, including real verification | 23.756 ms | 27.771 ms |
| Publication | 1.461 us | 6.910 us |
| Old program close | 74.065 us | 94.557 us |
| Closed interval, including held-call release and rollback | 218.113 us | 316.017 us |
| Ordinary request transport, 128 samples | 1.270 us | 2.530 us |

These are shared-host transport observations, not bounds or an isolated
switchability overhead measurement. Ordinary timing includes the request entry,
source calls and observations. Preparation varies up to 524.181 ms in the
compiled guest. Native kernel tracing records 3,063 / 3,304 actual classification
events during the respective BusyBox workloads; these establish workload reach,
not compiled routing of live Linux calls.

The [attempt table](dentry-group-attempts.csv) cites every raw root. Selection
and attempts `01`–`03`, `06`–`08` stop before KVM: enum/prototype mismatch,
a declaration-query setup crash, host C/C++ typedef/const-copy problems,
a compiler bundle mistakenly populated from command logs, and native unwind
metadata. The final bundle uses actual WK ELF binaries matching its recorded
identity; the mistaken bundle and its invalid-ELF failure remain in attempt
`06`. Attempts `04`/`05` each boot one guest but the older typing recipe rejects
an operations-pointer load before any source call; changing linkage alone does
not repair it. Attempt `04` also retains its host build correction and recorded
resume. Attempt `09` passes native execution but rejects the newly compiled
runtime. Attempt `10` retains the 68-result ABI counterexample. Final `11` passes
both guests. Early host-test and extraction failures remain compressed too.

`results/rt-dentry-placement-regression-20261014-01/` retains two additional
passing KVM guests for the preceding placement group. All four histories and
five executable outputs equal its prior passing result. Re-emission under the
corrected ELF preparation leaves all five entire ELF objects byte-identical.
Fifteen enum/ABI host controls and five unwind/link controls pass. These host
checks are diagnostics, separate from actual KVM execution.

[Results](dentry-group-results.csv), [checks](dentry-group-differential.csv),
[timings](dentry-group-timings.csv), [layout](dentry-group-layout.csv) and the
other adjacent CSVs preserve the extracts. Twenty-four CSVs are each at most
402,921 bytes. Raw outputs, selected inputs, compiler tools and source/include
trees stay compressed and untracked; canonical IR/BTF and images are read in
place. No whole-image batch ran. The actual runner and the final reproducer
with automatic host/report collection are both retained.

Live kernel binding, complete alias/layout-user discovery, source callback
registration discovery, layout migration for this new group, independent
scheduler/runtime replacement and storage reclamation remain open under the
frozen switching obligations. This finite private differential establishes its
stated executions, not a general replacement proof or an eBPF BusyBox boot.

```sh
python3 archive/experiments/rt-component-runtime/run_dentry.py --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/run_placement.py --out results/NEW-PLACEMENT-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_dentry.py \
  --run results/NEW-RUN --regression results/NEW-PLACEMENT-REGRESSION
```
