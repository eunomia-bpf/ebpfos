# Assembly lane

Current stage: [open BusyBox native boundary](../../docs/native-set.md). No new
lifting or KOperations; landed KOperations remain. P registers WK's generated
frontier in bulk from BTF; SC closes indirect targets; WK measures the callers.

[Bulk unused native formals/CSVs](native-unused-bulk-20261014.md): 56 native
interfaces on79 BusyBox roots examined;2 exports affect3 roots, compilation0→1,
no losses. Linux admission WK pending; no per-entry tests or new rule.
KVM1,595 IDs/register0, existing load controls pass. WK next
`.build/p-native-unused-bulk-20261014/image`, `native-unused-bulk-20261014.def`.
P takes native addresses in fair_sched_class; V keeps perf_event_stop/live ABI;
SC keeps indirect target sets. All54 export refusals and later stops are listed.

[Fixed-prefix formatted calls/CSVs](formatted-prefix-20261014.md): 11 BusyBox
roots censused,3 affected;7 new native bindings, compilation1→1/losses0,
admission WK pending. Generic8,192 host pairs match; KVM1,595 IDs/register0,
existing load controls0/−13 and0/−22. WK next
`.build/p-formatted-prefix-20261014/image-final`, `formatted-prefix-20261014.def`.
V keeps nullable string prefixes and ps2pp_cmd/trackpoint_sync ABI; SC indirects.

[Unified P/V native bindings/CSVs](unified-native-20261014.md): 37 affected
BusyBox callers;11 scalar-record exports and25 format bindings in one image.
Paired compilation13→28, gain15/loss0; Linux admission WK pending. KVM1,588
IDs/register0, string loads0/−13, typed-store loads0/−22; no entry executes.
WK next `.build/p-unified-native-20261014/image`, `unified-native-20261014.def`,
checker215e4ffe8. SC keeps indirect targets; V keeps caller type/provenance.

[Formatted native bindings/CSVs](formatted-bindings-20261014.md): 40 BusyBox
roots /58 calls;25 new call bindings on21 roots. Guarded literal formats and
stock `__str`; 4096 host pairs match. Owned KVM1588 IDs; string load0/−13.
40-root compilation23→23, no losses; admission WK pending. Next image
`.build/p-formatted-bindings-20261014/image`, `formatted-bindings-20261014.def`.
SC retains callbacks/indirect targets; V caller types and pointer profiles.

[Current-checker frontier/CSV](native-strict-frontier-20261014.md):
owned KVM registers **1,563 IDs**, all prototype graphs unchanged; existing
load-only controls **0 / -22**. WK next image
`.build/p-native-strict-frontier-20261014/image` with
`native-source-frontier-20261014.def`, checker `215e4ffe8`.
Availability1420/1480 stays; caller admission pending. V owns caller types,
SC indirect targets. Earlier image below has the historical checker.

[Remaining native source frontier/CSVs](native-source-frontier-20261014.md):
all70 unavailable entries examined (129 overlapping BusyBox memberships).
14 original C providers across11 units add10 usable bindings; availability
1420/1480,60 remain.15 caller checks preserve8 compilations, gain/loss0;
admission WK pending. Owned KVM registers1563 IDs;1549 old BTF graphs identical.
WK image `.build/p-native-source-frontier-20261014/image-final`,
`native-source-frontier-20261014.def`. Four live-specialized aliases remain
unavailable. V keeps caller ABI/type work; SC keeps indirect target closure.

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

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
