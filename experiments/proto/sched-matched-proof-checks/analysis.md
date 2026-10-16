# Matched scheduler admission comparison

Raw `results/proto-sched-matched-proof-checks-20261016-01/` records all 827
source attempts, the two compiler suffixes, source-call audits, real-provider
linking, preparation failures and fresh KVM verifier output. `proof/kvm/` and
`control/kvm/` each contain twelve groups of at most 64 ordinary loader
attempts. No result comes from a reused verifier verdict. Exact compiler pass
outputs may come from WK's existing content-addressed compiler cache.

## What is held constant

The frozen compiler is WK062409Z/`fab7fa73a013e09e6e5a2b7946fb80e998873686`,
not the current mutable checkout. It compiles 778 of the 827 original names.
All 778 final checked source units reproduce WK byte for byte. Both forms
start from the same recorded native-marked inputs and the exact preparation
native definition: 7,019 entries, SHA256
`e13720e08261e2b5aba88bd5bc07a7155777fd86fbb93d657eac80f5c8ec9ffd`.
The old 562-unit cut shares those 562 names and lacks another 216 now compiled
names; 49 remain uncompiled. A cross-compiler subtraction is not a check gain.

Omit only `ebpfos-checked-null-uses` from the types stage and
`ebpfos-checked-loop-backedges` from the later stage. Keep Linux's original
checks, existing source-bound proofs, native-call ABI checks, typed Linux
globals and every other pass. This precisely defined comparison is not a
claim that every other compiler-inserted check has disappeared. The checked
source reports 1,997 NULL guards and 215 guarded back edges in the 778 retained
original bodies. Across all attempts, including refused units, these are
2,201/223; unit totals also count duplicated support bodies. Byte differences are not
instruction counts. [Per-original check counts](source-controls.csv).

Both forms link their real compiled scheduler providers, using the same
members, then generate the same load-only caller and emit BPFv4. No missing
provider is replaced with a stub. The source-call audit excludes every unit
that retains a source definition outside this scheduler cut. It also checks
call operands, except actual native `.ksyms` declarations. The 15
`__sched_setscheduler` component-unit ABI stops are retained in each form;
763 programs per form reach KVM. Those stops receive no admission credit.

## Why the additional control was necessary

The initial extract compared the new compiled-unit proof loads with WK's 271
checks and the prior incremental 283-check census. That yielded an apparent
loss of `sched_getaffinity`. Its final source units are identical, with no
inserted root check. The actual recipes differ: WK extracts source, adds its
caller and reruns lowering; this prototype links already-lowered units and
adds its caller afterward. WK's old load stops before a body check with
`arg#1 fixed memory cannot erase typed write authority`. The compiled-unit
proof load checks the body under its generated memory contract.

Keep that first extract under `initial-extracts-before-preparation-match.tar.gz`
and its scope note. Fresh checked controls use exactly the new linking/caller
recipe; the two `sched_getaffinity` ELFs are byte-identical (SHA256
`4975fce09c8175349b817ad2b51e9ee5aa48930b3c2821ac221b6f7d932a0d9c`).
[Every preparation comparison](preparation-controls.csv) and
[differences from the earlier WK recipe](reference-deltas.csv) keep preparation
changes separate from the check-pass effect. Neither generated contract
establishes that every real typed-kernel caller may use that interface.

## Scope of the answer and handoff

The matched comparison is **150→272/827 own-body admissions, 122 gains and
zero losses**. Both compile 778. Checked mode leaves 351 independently
rejected, 155 unexamined and 49 uncompiled. Gains are 82 logic/init bodies,
39 tracing forwarders and one init wrapper. Their first proof-form refusals
are 115 NULL diagnostics and seven infinite-loop diagnostics. Other checks
can still be required after those first stops; this is not an exclusive
causal partition. [Verdicts](functions.csv), [first stops](first-stops.csv).

Of the 562 previously compiled names, 127/227 admit without/with the passes;
of the 216 newly compiled names, 23/45 admit. The old 118/217 result cannot
supply this matched baseline. All 1,526 loader attempts complete: 1,372 retain
instruction statistics with the unchanged 1,000,000 limit. Complete program
loads are 131/242; independently checked original bodies are 150/272.
133 paired ELFs are byte-identical; 630 differ. The identical sched_getaffinity pair contributes
no check gain.

Only three own-body verdicts differ from WK's older preparation: the admitted
sched_getaffinity, plus cpufreq_default_governor and tl_pkg_mask now checked
and refused for returning a pointer. Thus WK's 271 becomes 272 without any
new original-source change. The previous five-rule 283/827 table retains its
own preparation and incremental evidence; it is neither replaced by nor
causally combined with this two-pass measurement. No combined fresh
five-rule census is claimed.

The 49 compilation exclusions are 23 real-kernel-storage refusals, 22 source-cut
refusals, two unsupported pointer exchanges, one BPF stack refusal and one
native/source ABI mismatch. Do not substitute private maps or raise the stack
limit. Remaining checked-body errors include 43 unsupported pointer prototypes,
32 variable cpumask offsets, 28 untrusted arguments, 26 unwritable pointer
stores and 23 missing trusted/referenced inputs, among other exact diagnostics.
Those counts are first observed own-body stops, not independent populations
of causes. More NULL guards cannot establish those missing facts.

The report also preserves open failures from libbpf when no verifier log
exists. Its local reader recognizes the observed `R2 tried to subtract
pointer from scalar` diagnostic for sched_init_dl_servers, which the shared
vocabulary missed; this changes no verdict or executable.

Each original's verdict is the ordinary verifier's independently named global
check, including a successful earlier function in a load that later fails.
A body never reached remains unexamined. Complete program loads and named
body admissions are distinct; neither is a runtime replacement count. Source
functions are not executed here. The separate checked-mode instruction cost
fixtures and their loaded JIT instructions remain the timing evidence;
[cost-scope.csv](cost-scope.csv) links each measured result without pooling
clock windows across images or guests.

For U/V/P: preserve the exact access and source effects when adding the guard;
constant array addresses must retain the original instruction footprint and
have their original field writes derived before load. The five earlier
prototype rules remain [separately measured](../sched-percpu-array-checks/README.md).
A NULL guard cannot establish opaque callback-data trust or extent. A range
branch cannot repair a type mismatch, lifetime or missing real kernel storage.
The frozen loop pass uses the ordinary may_goto escape, cleans known compiler
iterator references and retains this image's terminal failure. It does not
split/resume the body, save loop state, prove source completion, or establish
that a workload never reaches the escape. Integer error values and Linux
cleanup obligations still need a source-interface policy. No budget is raised.

The KVM image is Linux 7.1.8 #6, four CPUs/4 GiB,
SHA256 `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`;
its vmlinux is `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
This is the retained L1 checker with the approved typed-store/argument checks,
not a pristine-upstream whole-kernel result. Its historical subprogram cap is
2,048; every object here has at most 58 functions, below upstream's 256.
Verifier/JIT semantics and every limit are unchanged by this experiment.
Canonical IR/BTF/images and borrowed build trees stay in place.


After analysis and CSV push `d9327a3c9`, the completed raw tree was retired
(25,499 files; 1,192,960,000 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
