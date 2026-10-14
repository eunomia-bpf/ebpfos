# Switching scheduler placement with retained global settings

The component groups Linux `place_entity`, `avg_vruntime` and
`vruntime_eligible`. Placement writes the same runqueue/entity state that the
other two functions inspect. All three have named admission and complete
closures in WK's completed `20261013T221458Z` result and its newly joined
`wk-busybox-open-scope-20261014` result. The latter was still preparing loads
when RT started; final selection records retain the actual admitted rows.
These are selection receipts, not an admission gain attributable to RT.
One additional BusyBox original gains private runtime coverage, bringing that
inventory to fourteen; live Linux routes replaced remain zero.

## State and code

One component object contains the three complete original Linux functions as
subprograms, plus the checked request entry. Original internal calls remain;
`place_entity` also calls `avg_vruntime`. Both versions are separately compiled,
the second with ordinary LLVM O3. Typed symbol/prototype/layout linking happens
before loading. No lookup or switching counter is inserted into the original
Linux bodies. Native Linux functions are independently selected from canonical
IR and execute in a separate KVM guest, with no BPF fallback.

The fixture owns one 1,216-byte record: a 256-byte runqueue, three 256-byte
entities, a 160-byte observation and marker/padding. Current and tree-root
pointers refer to the supplied private entities. These are constructed inputs,
not live scheduler objects or an execution of Linux's enqueue path. The test
changes virtual time, lag inputs, relative deadlines, initial-placement flags,
weights and custom/default slices. It also changes the original mutable
`sysctl_sched_base_slice` and the low three `sysctl_sched_features` bits; the
original feature bits and 700,000 initial slice come from the selected IR.
The selected 64-bit source uses direct weighted division and leaves the inverse
weight cache untouched. No new KOperation or native import is needed.

The original scalar definitions and initializers remain in the Linux provider.
Weak fixture definitions retain exact scalar type declarations for standalone
BTF; normal linking selects the original strong definitions. Their explicit
sections must match the original sections. They are not substitute source
function bodies or initialized-state providers.

## Counterexample and repair

Raw `results/rt-placement-selection-20261014-01/` inspects four candidates and
retains their selected source/native IR and prior WK rows. `entity_lag` exposes
an optimized four-argument interface projected from its source record argument;
it is outside this three-member group. No projected ABI is guessed or called.

`results/rt-placement-group-20261014-01/` stops before KVM: the weak zero slice
lands in `.bss`, while Linux's original is in `.data`. The ordinary ELF linker
refuses the section mismatch. Using the original section repairs preparation.
A pre-build review also removes an inherited avg-only postcondition:
`place_entity` can move the zero point after the average was computed. Its
initial controller and correction are retained.

`results/rt-placement-group-20261014-02/` runs both guests through all 144
requests. Native passes. Compiled execution reports eight failures: fresh
version objects receive fresh global settings, although the explicitly owned
runqueue map survives. The complete histories contain 127 differing setting
observations. Source verification and retaining one owned record were
insufficient to retain the component's other mutable storage.

The C++ version tool's `--share-data` mode namespaces code while retaining
original data symbol/alias names. The loader reuses every writable data-section
map across compatible versions. Four actual map IDs persist through all nine
loads: owned state, the diagnostic hold and the two original setting sections.
Immutable constant data remains private to each compiled version.

`runtime-contract --storage-section all` adds those sections to the existing
publication layout contract. It uses libbpf's actual ELF DATASEC extents and VAR
offsets, not raw LLVM BTF's zero placeholders; each field contributes its name,
offset, size and complete BTF shape. Thus equal map size cannot conceal a field
reorder or type change. This is storage compatibility at publication, with no
new check on ordinary source calls. The existing compiled C runtime still owns
loading, typed selection, entry admission, draining, both supplied registration
cells, inverse application and old program close. It is unchanged in this step.

## Paired KVM result

Final compressed raw: `results/rt-placement-group-20261014-03/`, four-vCPU,
1-GiB owned KVM, Linux 7.1.8 #6, Clang/LLD 18.1.3. Actual image SHA256 is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`;
actual libbpf SHA256 is
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
The retained compiler record gives the seven actual lowering stages and tool
identities; WK's open-boundary compiler is a separate measurement.

Each guest completes 128 acknowledged BusyBox mount/file requests, eight
requests held after the first average call, and eight requests after switching:
144 total. There are 144 direct average, placement and eligibility calls each,
plus the original nested average calls. Eight switches preserve every whole
request's version; held calls block drain, publication and retirement. Eight
partial-registration failures reverse the first change before retry. Nine
loads/publications/closes, 49 expected refusals and final unregistering pass,
with zero failures.

Seventeen differential checks compare all four complete source/control
histories, 36 map observations per guest, BTF storage contracts and actual WK
admission rows. An independent decoder reconstructs every byte of the normalized
1,216-byte owned record, including inactive fields and padding. Settings are
checked separately against the full cumulative input stream, so a reset cannot
hide behind preserved call counts. Forty reset batches cover 52 zero-point
moves, 72 weighted targets, 36 retained relative deadlines, 72 custom slices,
73 initial-placement flags and both eligibility results. Reporting normalizes
only the three actual runqueue pointers; runtime calls retain typed addresses.

Both source versions load at 3,637 / 3,503 processed instructions under the
unchanged 1,000,000 limit: 915 / 917 slots, thirteen function records. The
compiled manager processes 4,990; all its executable sections equal the preceding
passing scheduler runtime. Compact level-one logs retain the last named success,
not a complete per-helper success list.

| Median | Native | Compiled |
|---|---:|---:|
| Candidate preparation, eight samples | 15.354 ms | 13.402 ms |
| Publication, eight samples | 1.450 us | 6.766 us |
| Closed interval including held-call return and failed publication | 199.346 us | 332.679 us |
| Old program close, eight samples | 79.159 us | 84.258 us |
| Ordinary request, 128 samples | 1.271 us | 2.321 us |

These include invocation, observation and shared-host scheduling; preparation
includes actual source verification. They do not isolate switching overhead
on ordinary calls or establish a speed ranking. The native kernel trace records
3,208 / 3,240 placement calls under the respective workloads. This establishes
path reach without redirecting those live kernel calls.

Host controls retain code/data namespace behavior, byte-identical default
versioning against the prior tool, compatible changed initializers and distinct
contracts for same-size reordered/signedness-changed fields. Missing sections
and repeated options refuse. These are LLVM/BTF/ELF host checks, not new stock
admissions. An initial extractor incorrectly demanded inverse-cache activity;
the selected 64-bit original uses direct division. Its failure and correction
are retained without changing either guest.

Twenty-one adjacent CSVs retain all key data, each at most 450,147 bytes.
Canonical IR/BTF/images are read in place; generated raw is compressed.
No whole-image batch, new KOperation, native-set registration or kernel/verifier
change is introduced. General live layout-user/reference discovery, CPU/task/
interrupt integration, source registration discovery and physical data retirement
remain open. This step retains compatible private storage while loading and
replacing code; it does not migrate this new record's layout or replace the
live BusyBox scheduler path.
