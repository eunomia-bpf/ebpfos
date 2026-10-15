# Assembly lane

Current stage: [open BusyBox native boundary](../../docs/native-set.md). No new
lifting or KOperations; landed KOperations remain. P registers WK's generated
frontier in bulk from BTF; SC closes indirect targets; WK measures the callers.

[Native value ABI bulk/CSVs](native-abi-bulk-20261015.md): 4 interfaces/5 BusyBox
callers, leading 244 overlapping paths. Fixed integer-array records join the existing
record/packet exports; compilation 0→3/no losses, admission WK pending. KVM 5,639
IDs/register 0; all5,635 old FUNC graphs/26,122 old payloads preserved. One generic
8,192-pair family/44 host controls pass; no native-entry tests or new KOperations.
WK image `.build/p-native-binding-bulk-20261014/abi-bulk/image`, SHA 5b663475275d;
`native-abi-bulk-20261015.def`. SC keeps the two exposed native function-address
stops; V keeps pointer contracts. `do_brk_flags` still lacks a source-register map.

[Registered packet markers/CSVs](native-packet-markers-20261015.md):7 registered
interfaces/10 BusyBox callers; leading243 overlapping paths. Reuse the existing
registration-marker classification; compilation0→7/no losses, admission WK pending.
One ABI family matches8,192 KVM result/store pairs including4,096 alias cases;
17 controls retain contract/pointee/ABI refusals. Image/definition unchanged.
SC keeps the exposed indirect stop; P keeps the record/overwide bindings.

[Ignored native pointer results/CSVs](native-ignored-pointer-20261015.md):1
interface/1 BusyBox root,244 overlapping paths. `schedule_tail` newly compiles
0→1 at29 instructions with current type passes; admission remains WK pending.
One ABI family matches8,192 KVM result/store pairs;24 compiler controls pass.
WK needs the new extractor and importer, unchanged native-data image/definition.
SC keeps code values/indirect sets; V keeps caller/pointee contracts.

[Native-boundary applicability/CSVs](native-boundary-screen-20261015.md):63
old ABI roots checked in current prepared source;39 pass native-boundary stage,
24 refuse (no whole-body/admission claim).21 variadic roots/39 calls include9
existing mappings; pointer/width contracts remain. The243-path `path_mount`
pointer-field candidate is withdrawn: full graph reaches `file`168 with
`f_ebpfos_route` at160, but matching image has160. V keeps this layout/caller
obligation; SC keeps code values/indirect sets. No product/image/KVM change.

[Native data descriptions/CSVs](native-data-20261015.md):2 symbols/13 roots;
leading blockers244 overlapping BusyBox paths. Seven new checked `.ksyms`
imports; compilation11→11/no losses, admission WK pending. KVM5,635 IDs,
all prior FUNC graphs/26,122 machine payloads unchanged; generic8,192-pair C
family/19 host controls pass. Loader-only program resolves both readonly VARs;
no original body or BPF execution claim. WK image
`.build/p-native-binding-bulk-20261014/native-data/image`, SHA7141de957149;
existing `native-field-projections-20261015.def`; new caller pass reads image
BTF automatically. SC keeps code-value/indirect bindings; V/U keep array and
caller/storage contracts. No new KOperations or entry tests.

[Promoted integer fields/CSVs](native-field-projections-20261015.md):1 binding/1
caller; `path_openat` blocks243 overlapping BusyBox paths. Its native ABI stop
clears, then SC's indirect-target stop remains:0 newly compiled, admission WK
pending. KVM5,635 IDs/all5,634 previous BTF graphs and26,122 machine payloads
unchanged; one generic16,384-pair family and27 host controls pass. WK image
`.build/p-native-binding-bulk-20261014/promoted-fields/image`,
SHA20bbcdd04882; `native-field-projections-20261015.def`. V keeps caller types;
SC keeps indirect closure. No new KOperations or per-entry tests.

[Erased uncontracted pointer inputs/CSVs](native-erased-pointers-20261015.md):4
bindings/5 BusyBox callers, compilation0→2/no losses; leading lookup blocker243
paths. All five initial ABI stops clear. KVM5,634 IDs/all5,630 previous BTF graphs
unchanged; generic C ABI family8,192 pairs and38 host controls pass. No per-entry
tests; admission WK pending. WK image
`.build/p-native-binding-bulk-20261014/erased-pointers/image`,
`native-erased-pointers-20261015.def`; use concrete-formal compiler or successor.
V keeps caller/pointee typing;SC keeps indirect/target closure.

[Scalar-record/packet composition/CSVs](native-record-packets-20261014.md):2 bindings/3
BusyBox callers, compilation0→1/no losses; leading vmalloc blocker243 paths.
KVM5,630 IDs register/all5,628 old BTF graphs unchanged; one generic C ABI
family8,192 pairs,44 host controls. Admission WK pending; no entry tests.
WK image `.build/p-native-binding-bulk-20261014/record-packets/image`,
`native-record-packets-20261014.def`; compiler unchanged from concrete formals.
V keeps caller/pointee typing;SC keeps code-value/indirect closure.

[Retained scalar-formal bulk/CSVs](native-live-inputs-20261014.md):3 exports/3 BusyBox
callers, compilation0→2/no losses; leading blocker244 paths. KVM5,628 IDs
register, all5,625 prior BTF graphs/native payloads unchanged. No per-entry
differentials;29 generic host controls. Admission WK pending. WK image
`.build/p-native-binding-bulk-20261014/live-inputs/image`,
`native-live-inputs-20261014.def`; use queued concrete-formal compiler.
V keeps caller/pointee typing;SC keeps code-value/indirect closure.

[Constant native formals/CSVs](native-constant-formals-20261014.md):13 complete source
interfaces/17 BusyBox callers, compilation0→7/no losses; leading crng path244.
One generic ABI family24,576 KVM pairs/24 host controls pass; admission WK pending.
Concrete integers/NULL/global addresses survive normalization and extraction;
missing/poison/callback/special-ABI/type mismatches refuse. Image/native bodies
unchanged: WK new compiler, existing5,625-ID `scalar-loads/image` SHA4ea1f49743d1,
`native-projected-loads-20261014.def`; regenerate prepared source.
V keeps pointee/caller types;SC keeps indirect/code-value closure.

[Native scalar-load projection/CSVs](native-projected-loads-20261014.md):5 interfaces,
3 exports cover4 callers, compilation0→4/no losses; admission WK pending.
Leading `free_to_partial_list` blocks245 overlapping BusyBox paths.
KVM5,625 IDs/all registration0; one generic family16,384 pairs/11 host controls.
342 originals/26,113 allocated payloads/all5,622 previous BTF graphs unchanged.
WK image `.build/p-native-binding-bulk-20261014/scalar-loads/image`,
SHA4ea1f49743d1; `native-projected-loads-20261014.def`.
V keeps caller typing;SC keeps indirect/code-value closure. P owns ABI/bindings.

[Ignored scalar return ABI/CSVs](discarded-native-result-20261014.md):5 interfaces/
6 BusyBox callers; leading dependencies243 overlapping paths. All six ABI
stops clear, compilation0→1 (`perf_event_exec`),0 losses; admission WK pending.
Generic native/rewritten ABI8,192 KVM pairs match,16 host controls pass; six
source bodies unchanged. Same5,622-ID image/definition, no new entry/KOperation
or verifier change. WK use this compiler with `native-record-abi-20261014.def`;
SC keeps the five later native-address/indirect-call barriers. P retains ABI.

[Build retirement/CSVs](build-retirement-20261014.md):19→2 P build trees.
Ten queued image inputs retain four files each through WK-owned filesystem
links; old paths and queued hashes remain valid. No canonical data copies,
raw deletion, compiler/KVM run or admission change.

[Remaining original native bindings/CSVs](native-binding-bulk-20261014.md):
27 missing original functions register in bulk,44 affected roots; leading
worklist dependency370 overlapping BusyBox paths. KVM5,622 IDs (5,594+1+27),
all return0/all5,622 complete BTF graphs match. New source marking caused21
compilation losses and is withheld; old definition restores44 verdicts,32→32.
No per-entry tests. Complete167-root census distinguishes60 already registered,
44 new-registration roots and63 other cases; resolution/admission WK pending.
WK `.build/p-native-binding-bulk-20261014/image` SHA3d0f16bc679a,
unchanged `native-record-abi-20261014.def`, capture separate. P keeps bindings/ABI;
SC keeps native code values/indirect sets. The split-record rule +2 compilation
gain awaits WK. Completed5,526 run:0 new admissions/0 admission losses,
93 own/78 closures of1,012. Former167:88 unresolved/74 earlier native-address
stops/5 verifier rejections;63 ABI stops remain.

[Split scalar record ABI/CSVs](native-record-abi-20261014.md):1 interface/10 roots,
841 historical overlapping BusyBox paths. Compile3→5 (+2), no losses;
189 original functions/all5,594 prior complete BTF graphs unchanged.
KVM5,595 IDs (5,594+1), both register0; generic16,384 scalar-family pairs
agree.24 host controls; no native entry tests. Admission among1,012 WK pending.
WK `.build/p-native-record-abi-20261014/image-machine` SHA039a293b1d2f,
`native-record-abi-20261014.def`; capture separate. P owns bindings/ABI;
SC keeps indirect sets. Shared cleanup recovery uses the prior complete machine
object in place and unchanged registration implementation; no kernel change.

[Native ABI export composition/CSVs](native-adapter-compose-20261014.md):
17 interfaces (15 packets/2 results),10 current members/993 original functions
unchanged. Leading entries125 overlapping WK181433Z BusyBox paths;
36 affected roots compile1→8 (+7), no losses; admissions WK pending.
KVM5,594 IDs/register0/script0; all5,577 prior and17 contributed graphs match.
Existing V differential families reused; no entry tests or new KOperation.
WK `.build/p-native-adapter-compose-20261014/image` SHAa7dcea679b9c,
`native-adapter-compose-20261014.def`; capture preserves previous registrations.
P owns167 unresolved bindings/63 ABI stops; SC keeps indirect targets.

[Unused formals in retained providers/CSVs](native-live-retain-20261014.md):
complete11-entry group on124 overlapping WK181433Z BusyBox paths;
3 usable interfaces,8 ABI barriers. Four callers compile4→4, gain/loss0,
with4 new checked native calls. Existing rule,18 generic controls/12,288 host
comparisons; no native entry tests. KVM5,577 IDs/register0/script0;
all5,574 previous graphs unchanged. Admission/closure WK pending.
WK `.build/p-native-live-retain-20261014/image` SHA0d117f37078a,
`native-live-retain-20261014.def`; includes the preceding37-provider image.
SC keeps code values/indirect sets; V/P keep the eight remaining ABI barriers.

[Original C retention bulk/CSVs](native-retain-frontier-20261014.md):62 candidates,
37 new native providers;26 ABI-ready aliases,11 self-only/ABI barriers,25 refusals.
Leading group124 overlapping paths. Owned KVM5,574 IDs/register0/script0;
all5,537 prior graphs unchanged,37 new word ABIs unchanged;13 generic controls.
30 affected callers compile25→25, all20 initial losses recover; admission WK pending.
WK `.build/p-native-retain-frontier-20261014/image-usable` SHA177602bd52b6,
`native-retain-frontier-20261014.def`; capture separate. SC keeps code values/
indirect sets; V/P keep source ABI/extent work. No per-entry test or new KOperation.

[Retained-member provider bulk/CSVs](native-retained-aliases-20261014.md):
complete9-name/5-unit group on124 overlapping WK163005Z BusyBox paths;
3 complete original providers register,6 refusals stay. Owned KVM5,537 IDs/
registration0/script0; all5,534 prior graphs unchanged,3 new word ABIs unchanged.
No direct callers in borrowed WK181433Z IR, no root compilation/admission claim.
WK next `.build/p-native-retained-aliases-20261014/image`
SHAd86933ba9d51, `native-retained-aliases-20261014.def`;
capture separate. SC keeps callable values/targets, V caller contracts.

[Native operations-table diagnostic/CSV](native-ops-census-20261014.md): six
selected callers/41 table instances, physical storage matches but complete
type graphs do not. Broad escaping import withheld; new admissions0, no guest.
Latest WK rank183 overlapping paths for three roots; SC keeps indirect targets,
V caller types. Non-emitted witness extraction is a separate in-progress change.

[Remaining native source frontier/CSVs](native-source-frontier-20261014.md):
all70 unavailable entries examined (129 overlapping BusyBox memberships).
14 original C providers across11 units add10 usable bindings; availability
1420/1480,60 remain.15 caller checks preserve8 compilations, gain/loss0;
admission WK pending. Owned KVM registers1563 IDs;1549 old BTF graphs identical.
WK image `.build/p-native-source-frontier-20261014/image-final`,
`native-source-frontier-20261014.def`. Four live-specialized aliases remain
unavailable. V keeps caller ABI/type work; SC keeps indirect target closure.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.
