# Assembly lane

Current stage: [open BusyBox native boundary](../../docs/native-set.md). No new
lifting or KOperations; landed KOperations remain. P registers WK's generated
frontier in bulk from BTF; SC closes indirect targets; WK measures the callers.

[Identical helper aliases/CSVs](native-equivalent-aliases-20261014.md): **15
aliases on 16 BusyBox paths → 2 new bindings on 2 paths**, **1,410 / 1,480
provided**, 70 unavailable. Complete body/global/callee and logical source
comparisons; 11 generic controls and four scoped image-ABI checks pass.
Two affected callers gain one native call each. **Own-body admissions
unmeasured**; same 1,549-ID image, no new guest or native-entry differential.
WK compiler definition: `native-equivalent-aliases-20261014.def`; SC keeps
indirect sets, V keeps pointer/extent contracts.

[Native C ABI entry/CSVs](native-physical-abi-20261014.md): largest native ABI
stop, **22 BusyBox caller roots → 12 newly compile**, admissions for WK.
One generic C entry calls the actual optimized original body; missing values
are never invented. 13 generic controls/4,096 host comparisons, 22 paired
imports and owned KVM registration pass. Image **1,549 IDs, return 0**;
availability **1,410 / 1,480** stays. Six indirect stops go to SC; four other
native prototypes remain P/V work. WK image:
`.build/p-native-physical-abi-20261014/image`, `native-physical-abi-20261014.def`.
No native-entry differential, verifier change or new KOperation.

[Native count ABI bulk/CSVs](native-count-bulk-20261014.md): remaining **35
BusyBox roots / 23 interfaces**, 12 interfaces exported together; **12 of
19 affected roots newly compile** (before 0), admissions for WK. Eleven
interfaces retain refusal reasons. All 1,430 original functions/declarations
in ten modules unchanged; one owned KVM boot registers **1,549 IDs, return 0**.
No new compiler rule or entry differential. WK next image:
`.build/p-native-count-bulk-20261014/image`, `native-count-bulk-20261014.def`.
Seven affected roots retain other ABI stops, including a promoted byte
versus native pointer for V; SC keeps indirect sets. Availability **1,410 / 1,480** stays.

[Retained ABI regression recovery/CSVs](native-unused-formals-20261014.md):
9 interfaces behind20 BusyBox compilation losses processed together;4 native
live-formal exports recover12/12 affected roots from0, admission WK pending.
Five interfaces remain refused on8 roots. Original1086 functions/declarations
stay intact;13 generic controls/4096 host comparisons and owned KVM1549-ID
registration pass. WK image `.build/p-regression-native-20261014/image`,
`native-unused-formals-20261014.def`; prior mutex/count exports kept.
V owns live pointer/layout contracts; SC keeps indirect targets.

[Native-formal regression follow-up/CSVs](native-unused-followup-20261014.md):
2 interfaces on5 BusyBox roots exported together; readonly unused effects and
exact Boolean debug conversion recover5/5 compilations from0. Together with
the preceding step, focused checks recover17/20 losses;3 live stops remain.
397 existing functions/declarations stay intact;18 generic controls and8192
new host Boolean comparisons pass. Owned KVM1549-ID registration succeeds;
**admission WK pending**. Image `.build/p-native-unused-followup-20261014/image`,
`native-unused-followup-20261014.def`; prior exports stay. V keeps live pointer
contracts; SC keeps indirect sets.

[Original-source ABI retention/CSVs](native-body-retention-20261014.md): **25 new
native entries**, **1,408 / 1,480 provided**, **72 unavailable**; 16 original
units cover 39 distinct BusyBox paths. Generic ABI/BTF controls pass, one
owned KVM boot registers 1,549 IDs (return 0). Four interfaces retain >5-argument
call stops. **Own-body admissions unmeasured**, no entry differential.
WK next scoped image: `.build/p-native-body-retention-20261014/image`;
SC keeps indirect sets, V keeps pointer contracts. P regressions 0.

[Boundary reasons/CSV](boundary-reasons-20261014.md): all **97 unavailable**
entries lack exact BTF prototypes; 61 also lack code and 15 also need aliases.
Generic host controls pass; generated definition and image unchanged, **no
new registration or admission claim**. WK's 1,012-function check remains pending.

[Open BusyBox boundary/CSV](busybox-open-20261014.md): **1,480 requested**, **1,383
provided** (1,338 new / 45 existing), **97 unavailable** with reasons. One image
registers 1,524 distinct IDs in bounded, owned KVM. Generic allocation supports
thousands of ordinary kfuncs; prototypes, filters and per-program limits remain.
WK scoped handoff: `.build/p-busybox-open-20261014/image` and
`busybox-open-20261014.def`. **Caller admissions unmeasured**, 1,012-function
check before full adoption. No per-entry differential; 248 bindings paused,
SC keeps indirect target closure.

[BusyBox binding availability/CSV](binding-availability-20261014.md): **841
overlapping BusyBox paths each**, seven scoped callers; **one new body
admission: `x86_pmu_disable`**. Generic native extern import permits complete
scalar reads and pointer-versus-NULL comparisons only, with no callable or
pointee capability. 67 host controls pass; paired KVM uses identical real
compiler-derived write authority and unchanged executable IR. P owns binding
availability across all 248 greedy_80 targets; SC keeps indirect sets. Same
182-entry image, no per-entry differential or new KOperation; WK pending.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
