# Reserve generated migration stores before allowing recovery

A held generated copy wrote its target after abort had returned. Both separate
native/eBPF KVM guests reproduce this on `pcpu_block_update`'s owned allocator
metadata. The transaction with token 51 had completed CPU 0; CPU 1's copy
validated its token and index, then held before accessing either layout. Abort
returned `-EIO` and marked the transaction aborted. Releasing the copy still
changed CPU 1's inactive target, then advance returned `-ESTALE`. The complete
aborted cursor and journal remained unchanged: the stale reply did not prevent
the stores. The repaired product C reserves each object copy through its last
store and progress update. Both corrected KVM pairs pass, including actual
runtime-manager replacement.

This is the next step after [abort command ownership](abort-command-analysis.md).
The component is the already selected original allocator accounting body, with
two entries per separately loaded object and four explicitly owned CPU cells.
Their layout changes from 32 to 40 bytes, adding an eight-byte reserved prefix;
the BTF-generated forward and inverse migrations preserve all eight original
integer fields. The source objects and direct calls remain unchanged. The
[active-migrator prototype](../../../experiments/proto/archive/runtime/migration-abort-active-owner/README.md)
exposed the same recovery boundary, and the
[store-ownership prototype](../../../experiments/proto/archive/runtime/migration-store-ownership/README.md)
distinguishes the final store from actual code return. This step integrates
that distinction into the compiled runtime and generated migration path.

`ebpfos_migration_copy_claim` takes the inventory, binding, migration domain,
retained transaction token and object index. It reserves the existing cursor
phase, then checks the token, closed binding, retiring version, writer
generation and next unfinished index. Abort, publication and another copy
return `-EBUSY` while this command owns stores; begin cannot reuse the reserved
writer. The caller then obtains the actual typed source and target objects and
calls the BTF-generated migrator directly. `ebpfos_migration_copy_finish` runs
after its last store, increments progress only on success, and releases command
ownership. A refused migrator releases only the command, retaining the
transaction writer for repair. A repeated completed index refuses before any
store. Both APIs fit the existing BPF argument limit; no new storage fields or
record layouts are introduced.

The winning invocation alone calls finish, once. The old bare advance API
still requires a serialized copy owner; it does not reserve stores. This path
now uses claim/finish, including inverse migration refusal and retry. Stores
being finished does not make running code reclaimable. The independent manager
owner retains the actual held copy call in its execution slot until return,
separately from the migration cursor. General object/reference discovery,
arbitrary continuation transfer and owner-death recovery remain open.

The bounded scheduling hold is diagnostic C in the entry fixture, after copy
ownership and before either object access. It reuses the existing test command
channel; production builds omit it. `--unsafe-copy` selects the historical
unclaimed copy envelope while retaining the fixed abort implementation, solely
to reproduce the counterexample. It is never a product fallback. The earlier
`--unsafe-abort` recipe also retains its historical copy envelope so it continues
to link against that diagnostic's old API; that older counterexample was not
rerun in this step.

All guests use the retained L1 image in place,
`.build/p-native-source-prototypes-20261013/image`, SHA-256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, Linux
7.1.8 #6 SMP PREEMPT, with four CPUs and 1 GiB. Clang/LLD are 18.1.3. Native
Linux runs separately. Compiler stages, input snapshots and actual verifier
logs are retained. There is no compiler, verifier, kernel, KOperation or
native-set change, no whole-image batch, and no canonical IR/BTF/image copy.

| KVM pair | Inputs / original calls per guest | Copy trials per guest | Result |
| --- | ---: | ---: | --- |
| `rt-copy-command-unsafe-20261013-02` | 2 / 4 before diagnosis | 1 | Generated stores occur after completed abort; expected diagnostic exit 12 |
| `rt-copy-command-20261013-01` | 168 / 336 | 8 | All command and replay refusals pass, zero failures |
| `rt-copy-command-runtime-20261013-01` | 160 / 320 | 8 | Same copy checks and actual manager replacement pass |

Each repaired trial holds CPU 1's actual copy after CPU 0 has finished. Competing
abort, publication and another copy each return `-EBUSY`; restart returns
`-EAGAIN`. Complete transaction bytes, accepted input records and both storage
arrays stay unchanged across all four refusals. The held copy then returns zero,
updates completed objects from one to two, and changes only the selected CPU
cell exactly as the generated layout mapping requires. Replaying index 1
returns `-EINVAL` with all those bytes unchanged. All eight later held-abort
cases, cancellations, inverse refusals/repair, registration rollback and joint
layout publications still pass.

The primary retains eight producer, claim, completion and pending-return races,
plus eight pending-input layout handoffs. The manager regression loads and
closes nine actual manager objects with eight replacements, four held source
calls and four saved successful continuations. Each held copy and held abort
additionally retains the actual manager in slot 1 until return; existing
manager segments use slot 0. Source entries total 26 loads/closes, with eight
expected incomplete second-entry rejections and nine component publications.

Extraction passes 29 primary differential streams: 26 compare complete bytes,
and the three existing producer streams use their documented acceptance-ticket
projection. Complete replies still check each issued ticket against accepted
and completed source operations. All 28 manager-regression streams compare
complete bytes. Extracts retain 224 complete copy-command records, six historical
failure records, 160 abort-command records, 320 pending-layout records and 656
completion records. All 36 retained-state/count comparisons against the previous
primary and manager runs pass. Original source objects are byte-identical;
runtime code changes. The manager's actual admission is 11,278 processed
instructions, replacement variants 12,265/12,266, independent owner 1,404, with
the unchanged 1,000,000-instruction budget. These manager counts include the
bounded diagnostic. [Admission and raw identities](copy-command-verifier.csv).

| Median time, ns | Primary native / compiled | Manager regression native / compiled |
| --- | ---: | ---: |
| Component publication, 8 samples | 1,130.5 / 28,215 | 4,380.5 / 23,360.5 |
| Closed admission to publication, 8 samples | 2,813,274.5 / 3,493,795 | 2,273,949 / 4,779,799.5 |
| Ordinary entry, 128 samples | 210,694 / 336,055 | 259,850 / 804,066.5 |
| Actual manager publication, 8 samples | — | 1,360 / 6,990.5 |

Entry measurements include transport, map reads, observations and validation.
They establish neither bare call cost nor zero ordinary-call overhead. The
primary compiled ordinary-entry maximum is 185,890,160 ns; the median alone
would hide that spread. Full ranges, preparation, copy and retirement timings
remain in [copy-command-measurements.csv](copy-command-measurements.csv).
No performance improvement is attributed to this protocol change.

The first negative attempt stopped before any guest: the legacy diagnostic
saved a cursor without consuming it, and `-Werror` reported an unused variable.
The corrected observer checks that exactly one CPU copy has completed. It is
kept in [copy-command-attempts.csv](copy-command-attempts.csv). Raw outputs remain
compressed and untracked under:

- `results/rt-copy-command-unsafe-20261013-01/`: failed host build, no execution.
- `results/rt-copy-command-unsafe-20261013-02/`: both actual counterexample guests,
  complete target/cursor snapshots and expected controller/workload exits.
- `results/rt-copy-command-20261013-01/`: corrected primary pair.
- `results/rt-copy-command-runtime-20261013-01/`: fresh manager-replacement pair.

Successful runs retain `work.tar.gz`, compiler/input snapshots, serial output,
return codes, complete CSVs and verifier logs. The failed expanded directory is
compressed and verified after this analysis and extracts are pushed; raw output
is retained. Each committed `copy-command-*.csv` is below 1 MB. The
[README commands](README.md) reproduce the runs. The existing
[migration recovery lesson](../../lessons/migration-undo-value-validity.md)
records this product recurrence. Python orchestrates/reports; runtime policy is
compiled C, and C++ prepares loading/linking with libbpf's C API.

Linux BusyBox traces independently observe 5,521 native / 6,767 compiled-guest
Linux calls in the primary, and 7,031 / 9,601 in the manager regression. These
native Linux workload observations are separate from the private compiled
component calls above. BusyBox's actual entry is still unbound to those objects;
live replacement remains zero. WK's last completed BusyBox line remains 53
admitted of 1,012 functions, with its next run pending. Original caller closure,
all-context holder discovery, source registration producers, general alias
migration and live BusyBox binding remain open. This finite differential does
not establish those obligations or a complete switching proof.
