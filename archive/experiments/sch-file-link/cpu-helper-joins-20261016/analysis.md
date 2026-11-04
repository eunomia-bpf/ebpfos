# Preserve generated implementations during provider linking

**Scheduler linked count remains237/827:** core91/331, fair27/87,
rt5/42, deadline17/76. No file is complete. [All23 files](files.csv).
Two KVM arms preserve and restore all279 existing bindings, with4194 matching
entry-byte observations, zero cold/controller errors and ten refused offers.
The ordinary workload succeeds; the injected failure fails as intended while
restoration completes. [Arms](arms.csv), [observations](entry-bytes.csv).

The C++ checked provider join now uses the shared compiler-function role from
U's common-linker work. Both explicit unit-local functions and retained CPU/storage
forwarders identified by their existing synthetic debug unit keep distinct
implementation symbols. Bodies, calling conventions, global LLVM/BTF linkage,
argument annotations and source checks stay intact. Public imports and escaped
addresses keep their identities. Duplicate private identities that cannot be
separated refuse before LLVM's only-needed join can select a different body.
No helper is made static, erased, replaced or exempted from verification.

This repairs a demonstrated compiler merge: the previous tool accepts two
strong generated helpers with equal physical interfaces, then uses one body
for both inputs. LLVM verification and the existing call-ABI audit accept the
result, but the host return/store control disagrees. Separate implementations
pass12291 bounded pairs across retained, marked and address-preserving cases.
The common role/namespace controls, existing reader/C/constant/packet suites
also pass: **86 controls and29964 host pairs**. This is host compiler evidence,
not execution of Linux scheduler bodies. [Controls](controls.csv),
[counts](control-counts.csv). Initial wrong-baseline and omitted-argument control
launches are retained and corrected, with no execution credit.
[Diagnostics](diagnostics.csv).

The selection freezes WK134827's22 unlinked CPU-helper collision names, in
scheduler file order, plus newly own-admitted replenish_dl_new_period. Twenty
have retained original runtime inputs. __schedule, sched_cpu_wait_empty and
sched_init_smp do not; they are not silently replaced with another compiler's
products. U's common linker handles their newer compiled-unit cohort separately.
[All23 selections and actual outcomes](arrivals.csv).

The runtime recipe emits **10/20 both before and after** this change. These
actual graphs contain no CPU/storage implementation collision; no repair of
WK's22 closures is inferred from them. Every final emitted ELF and field table
is byte-identical to the before object/table actually offered in KVM. Every
preparation status also matches. There is no second final-tool execution claim.
[Exact guest comparison](final-comparison.csv).

All ten fresh offers refuse. Two hit attachment restrictions; two hit native
pointee contracts; the others hit trusted-pointer, scalar-load, typed-store,
sleepable-context or variable-offset obligations. [Named verifier stops and
owners](runtime-stops.csv). Four preparation refusals have no native trace
site; two image relocations retain unmatched source types; three roots retain
compiled-body/dispatch obligations; sugov_init retains a native-boundary
refusal. No pointer capability, entry context or source layout is fabricated.

WK151203 arrived during this check: its latest809 compiled/307 own-admitted/81
closed counts belong to a different compiler/image/boundary. Twenty older CPU
collision rows now stop at dependencies, __schedule stops earlier at missing
live storage, and force_compatible_cpus_allowed_ptr reaches a storage-helper
duplicate. Those earlier stops do not repair the old collisions. WK's later
DATASEC/ELF-coordinate diagnosis belongs to U/P/SC; its coordinate guard stays
intact. These census values are not a sequential funnel into this switch.

Raw: `results/sch-cpu-helper-joins-20261016-04/`, including all20 source inputs,
before/after/final preparations, controls, build commands and
`kvm-before/{compiled,failure}` logs. The unchanged execution image is
`results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
LLVM18.1.3/BPFv4,7369 registered originals, vmlinux SHA256
`20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
Its historical2048 subprogram cap differs from upstream256. No verifier,
kernel, budget or KOperation changes, whole-image batch or timing study.
Individual hits, current Linux state/return equivalence and costs are unmeasured.

[Archives](archives.csv) retain compiler/source/header, inputs/intermediates and
frozen runtime recipes after full readback. Stable279 verified-entry triples and
40 separate unverified providers remain outside the build. After feature commit `55c8c07c7` was pushed, all three archives passed a
second full readback and the owned build was removed. All957 stable artifact
paths remain:837 for279 verified entries and120 for40 unverified providers.
Zero SCH build trees remain. Borrowed and raw evidence remain.
[Retirement](retirement.csv).
