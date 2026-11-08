# Failed owner loads preserve an active old call and pending child input

Separate native/eBPF KVM now exercises the compiled loader's failure return
while an actual old owner call is still active. Eight rejected loads per guest
leave the load counter, prepared reference and execution inventory unchanged.
Each valid retry prepares while that old call remains held, then publishes after
it returns. The child retains its pending ticket and complete source state.
The existing C policy handles this boundary; no runtime algorithm change is
needed. All 201 comparisons pass.

## The loading boundary

The target remains the parking owner's implementation above the original Linux
`vm_stat_account` component. Each trial first exercises the preceding rejected
publication contract, candidate discard and old-version re-entry. The old owner
is then closed again with its original caller still held. A fresh candidate is
prepared through the usual ELF/BTF path and its source instructions copied into
the compiled owner's unpublished loading buffer.

Only that diagnostic input buffer is changed. Even trials use opcode `ff`;
odd trials use an ordinary register move that reads the uninitialized `R9`.
The runtime's actual `BPF_PROG_LOAD` call refuses both. The loader returns the
error through its caller's private request, before assigning a descriptor,
incrementing its successful-load handle or marking the reference prepared.
The test compares the entire semantic control prefix before and after failure
and checks that the old program descriptor remains live.

The adapter restores the exact first instruction from the project's emitted
object and submits the normal candidate through the same compiled C loader.
That retry succeeds without releasing the old call first. The child control
prefix, both accepted-input records and full private `mm_struct` remain unchanged
at all three loading observations. The old call then returns with matching
entry/exit version markers, the runtime drains it and publishes the admitted
candidate. Its saved ticket completes the still-pending child prelude through
the new owner. No Linux source operation ran for that unexecuted prelude.

The ordinary programs and C policy are unchanged. C++ arranges the diagnostic
and observes the load boundary; C compiled through the project pipeline performs
load, publication, execution ownership, reopen and close. Python orchestrates
and extracts. The invalid candidate is never published or executed. Restoring
the emitted loading input changes no already admitted code, verifier semantics
or JIT. No new KOperation, kernel change, native runtime bridge or additional
product gate is introduced.

## Distinct refusal stages and actual KVM

| Raw root under `results/` | Separate native/eBPF outcome per guest |
|---|---|
| `rt-owner-load-failure-20261013-01` | Eight early opcode refusals; execution passes, but instruction analysis is not reached by those refusals |
| `rt-owner-load-failure-20261013-02` | Four early opcode refusals and four instruction-analysis refusals; eight valid retries with the old call still active |
| `rt-owner-load-failure-regression-20261013-01` | Previous owner-abort workflow unchanged, without load-fault injection |

All three builds and six guests pass with zero unexpected failures or diagnostic
timeouts. In the final pair, `unknown opcode ff` returns `EINVAL` after zero
processed instructions; `R9 !read_ok` returns `EACCES` after one. Both retain the
1,000,000-instruction limit. Those are deliberately invalid loading inputs,
not regressions in the original Linux compiler output. The first run's early
stop is retained explicitly and is not promoted to an instruction-analysis
result. Every actual negative load has its own retained raw verifier log.

The positive workflow still loads/closes 17 owner programs, publishes nine
times, performs eight contract aborts/re-entries and records 258 whole-call
markers. There are 128 expected publication/lifetime refusals, with the eight
additional negative loads counted in their own verdict. Seventeen distinct
successfully loaded programs retain one shared owner-state map; all their
actual load logs are retained separately.

Each workflow completes 153 inputs through 354 calls to the original Linux
body, including 128 BusyBox-generated requests. Sixteen private tickets remain
correct. Source programs load/close 17 times with 16 publications; management
and parking each load/close/publish nine times. Registration rollback and
storage-reference rotation remain intact. Final fields remain 226/13/17/144
in the complete 1,216-byte private object.

[The extractor](extract_owner_load_failure.py) passes 77 fresh complete
native/eBPF streams, 37 preceding owner-abort streams, 30 unchanged child/source
streams, six unchanged completed ownership streams, fourteen executable-section
controls and 37 complete first/final ownership/source histories. The executable
controls cover both management objects, both parking objects, both owner
objects and the independent runtime owner, across the baseline, regression and
primary run. Both original Linux providers are also byte-identical. Candidate
preparation occurs earlier in the primary: its second prepared-state observation
retains the old executing holder, whereas the regression prepares after its
return. That ordering change is retained in the full control records.

Twenty-four new load-control records and 24 complete child/input/object snapshots
record each refusal and retry. The earlier 72 abort records, 48 object snapshots,
32 child control snapshots and 43 outer control observations remain. All markers
identify one implementation for each whole call. The saved private reply is
preserved through the failed load, retry and successful replacement.

The image is read in place from
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`,
SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The four-CPU, 1-GiB guest reports Linux 7.1.8 #6 SMP PREEMPT with Clang/LLD
18.1.3. The retained compiler and seven lowering stages are unchanged.
Twenty-three adjacent `owner-load-failure-*.csv` extracts retain outcomes,
concise raw failures, complete source/input histories, actual metadata,
contracts, traces and timings; each is below 1 MB. Full verifier output and
selected build artifacts remain compressed under all three raw roots.
Canonical IR, BTF and image are reused in place; no whole-image batch runs.

## Measured costs and scope

| Expanded primary median, us | Native | Compiled |
|---|---:|---:|
| Early opcode refusal | 333.775 | 331.610 |
| Instruction-analysis refusal | 7178.125 | 6917.890 |
| Owner code publication | 24.115 | 33.540 |
| Owner code retirement | 96.730 | 39.970 |
| Reopen old owner | 22.885 | 33.210 |
| Whole ordinary source entry | 85.935 | 205.890 |

Negative-load timings include the actual loader/test-run boundary, level-two
verifier logging and controller transport. Instruction-analysis refusals include
the large static program/liveness dump emitted before the first register read;
processed-instruction count alone does not account for that cost. Publication starts after the old call returns and a fresh drain;
it excludes candidate preparation and the deliberate hold. Candidate preparation
includes the rejected attempt and both successful candidate preparations used
by the abort workflow. Shared-host scheduling and whole-entry timings do not
isolate ordinary source-call cost or a causal performance difference. The
source call paths remain directly bound, with unchanged executable bytes.

The admitted owner entry remains 1,295 bytecode slots, eight function records
and 2,976 processed instructions. Management and parking remain 11,074/1,663,
source roots 371/359, and every retained load uses unchanged verifier limits.
Zero/one processed instructions describe where the invalid candidates stop;
they do not establish their bodies' admission or execution.

This tests one serialized cold loader and supplied private inventories while
hot calls remain active. It establishes no parallel preparation protocol,
kernel-wide object discovery, general resource-leak proof, arbitrary caller/
alias/producer closure or IRQ/NMI/device participation. The outer owner's code
stays fixed. No new layout migration is claimed; the preceding allocator
migration and inverse remain recorded. Live BusyBox entry replacement and
all-eBPF boot remain untested, and this step adds zero original Linux admissions.
Native Linux and compiled bodies run in separate oracle and compiled guests.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --owner-load-failure --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-LOAD-FAILURE
python3 archive/experiments/rt-component-runtime/run_load.py --owner-abort --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-LOAD-FAILURE-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_owner_load_failure.py --run results/RT-OWNER-LOAD-FAILURE --regression results/RT-OWNER-LOAD-FAILURE-REGRESSION
```
