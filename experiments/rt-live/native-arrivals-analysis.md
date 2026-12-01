# Two scheduler entries join the retained RT cohort, 2026-10-17

**354 functions linked in place together (+2), including 251 in kernel/sched
(+2) and 103 elsewhere. Canonical BusyBox membership stays 134/1,012.**
The two additions are `print_dl_rq` and `print_rt_rq`.

`print_dl_rq` and `print_rt_rq` were independently verified and linked in P's
separate two-entry run (`5b97bd5bf`). This step integrates their exact emitted
bodies with RT's retained cohort; it claims no duplicate source admission.
All retained entry sites and complete graphs are freshly rebound to the same
execution image. New entries use the existing generic C-ABI planner, direct
entry binding and cold transaction journal, with no per-function adapter.
[Integration](../../archive/experiments/rt-live/native-arrivals-data/integration.csv),
[functions](../../archive/experiments/rt-live/native-arrivals-data/functions.csv),
[modules](../../archive/experiments/rt-live/native-arrivals-data/modules.csv).

The original 8,459-entry image lacks the first required typed `seq_vprintf`
import. RT builds the minimal image integration itself rather than waiting
for another workstream: combine the newer native source/registration with RT's exact
L1 entry object, direct native bodies and 48 compiler-reserved entry sites.
The initial aggregate mistakenly retained the old compiled registration
object: its definition described 8,517 entries, but real KVM reported 8,459.
Both arrivals refused at the first new native call, after 20 instructions;
all 352 prior bindings still loaded, switched and restored. Source declarations
and retained BTF alone do not establish live registration.
[Actual mismatch](../../archive/experiments/rt-live/native-arrivals-data/registration-mismatch-arms.csv),
[raw first stops](../../archive/experiments/rt-live/native-arrivals-data/registration-mismatch-loads.csv).

The corrected aggregate uses the matching registration, inline and machine
object set, including its existing probe initializer. The 281 original
ordinary initcall positions stay in source order; the matched initializer is
appended for 282, with two console initializers retained. This refresh uses
existing registered prototypes and checks; it changes no kernel source,
verifier semantics or budget. The native image's task/runqueue layout remains
fixed during each live function switch. The native image is cold-booted,
not hot-swapped into a running kernel. [Image identities](../../archive/experiments/rt-live/native-arrivals-data/images.csv),
[actual runtime inputs](../../archive/experiments/rt-live/native-arrivals-data/runtime-inputs.csv).

Separate four-vCPU, 2-GiB native, compiled and forced-failure KVM guests use
the corrected image, which reports 8,517 registrations with registration and
replacement errors both zero. Normal and failure guests each freshly admit,
bind and restore all 354 functions, with zero load, cold-binding or runtime
errors. Two transaction journals publish 281 then 73 entries; peak together
is 354, not a single 354-entry transaction. The two guests pass 5,226 entry-byte
checks. Native completes two BusyBox blocks, compiled completes 56 (including
two with all 354 active), and forced failure completes 53 before a 320-byte
partial tail. All complete output bodies equal native; the intentional workload
failure triggers rollback and is not recorded as a successful workload.
All 352 old names remain: 328 exact object/IR/field triples are unchanged, while
24 are re-emitted for the new image. This changed image is not a causal
performance comparison. [Arms](../../archive/experiments/rt-live/native-arrivals-data/arms.csv),
[workload](../../archive/experiments/rt-live/native-arrivals-data/workload.csv),
[publication waves](../../archive/experiments/rt-live/native-arrivals-data/progress.csv),
[artifact comparison](../../archive/experiments/rt-live/native-arrivals-data/artifact-rebase.csv).

Publication follows the existing protocol: stock ftrace/native text-poke
synchronization for entry text, followed by stop-machine publication. This is
not a claim that every text write occurs while all CPUs are stopped. Both
loaded generations remain pinned, so no old frame executes reclaimed code;
full old-frame drain/reclamation remains open. No task/runqueue state is
migrated, because the function versions share the guest's unchanged layout.
Rollback restores entry bindings; it does not undo I/O effects.

The two new debug functions' execution is unmeasured. Both ordinary debug
interfaces were unavailable: the native debugfs trial failed creating its
missing mountpoint, and the native SysRq trial found no `/proc/sysrq-trigger`.
The image configuration disables both facilities. Neither trial activated any
replacement. Native machine code contains the original calls from
`print_rt_stats`/`print_dl_stats`, but those static edges do not establish
workload hits. The final test uses the standard BusyBox workload.
[Diagnostic outcomes](../../archive/experiments/rt-live/native-arrivals-data/diagnostics.csv).
The runner now accepts an explicit workload path, preserving the existing
workload by default; the same generic option drove these scoped attempts.

The KVM JIT dumps and native machine-code readback cover both complete
libraries, native boundaries, original callees and three original caller
edges. `print_rt_rq` has 62 JIT instructions / 231 bytes against native
36 / 142; `print_dl_rq` has 110 / 432 against 58 / 274. These are static
root differences (+26 and +52 instructions), not executed-path counts.
The common compiled 64-bit reader adds 20 instructions / 65 bytes.
Visible additions include JIT landing/alignment and frame setup, callee-saved
register saves and argument moves, pointer null guards, kernel probe/range
checks, separate checked loads and preparation for typed native boundary
calls. Source formatting branches and native printk locking are original
logic, not framework overhead. The retained 8,240-row instruction catalog
includes duplicate native/execution-image readbacks and unselected sibling
bodies; summing it would overstate per-call work.
[Root sizes](../../archive/experiments/rt-live/native-arrivals-data/new-code-counts.csv),
[calls](../../archive/experiments/rt-live/native-arrivals-data/new-calls.csv),
[original caller edges](../../archive/experiments/rt-live/native-arrivals-data/new-native-callers.csv),
[instructions, part 1 of 5](../../archive/experiments/rt-live/native-arrivals-data/new-instructions-01.csv).

The existing generic native-direct pass finds 247 retained forwarders already
direct and inlines the one remaining GUP packet forwarder in the rebuilt
native image. It reserves the same 48 entry sites without changing their
original bodies. Neither this cold-image simplification nor the remaining
JIT instruction differences establish a measured speedup. The guards and
probe loads remain; this step does not claim they have all been removed.
[Forwarders](../../archive/experiments/rt-live/native-arrivals-data/native-forwarders.csv),
[reservations](../../archive/experiments/rt-live/native-arrivals-data/native-reservations.csv).

There are zero timing samples. Per-function hit counts and differentials
remain unmeasured; median/tail cost cells stay empty. The hot binding is the
existing cold-resolved direct jump, with no added version lookup, lock,
atomic or `bpf_prog_run` on the call path. This is not a zero-cost or general
semantic-equivalence claim. LLVM/Clang 18.1.3 emits BPF v4; Linux 7.1.8 build 6
retains prior L1/verifier extensions and its inherited 2,048-subprogram ceiling,
rather than upstream's 256. Scoped re-emission covers the 354 selected graphs;
there is no new whole-image eBPF batch or KOperation.

Raw execution, commands and failed attempts:
`results/rt-native-arrivals-20261017-01/`. Final native/compiled/forced-failure
outputs are in `kvm/`; the registration mismatch is in
`registration-mismatch-kvm/`, and the two unavailable-interface diagnostics
are in `debugfs-disabled/` and `sysrq-disabled/`.
`arrival-inputs.zip` preserves the exact arrival/source image and native IR;
`registered-image-inputs.zip` preserves the matching machine and registration
objects; `rt-driver-inputs.zip` preserves the actual controller/manager/workload
and driver source. The final ELF/bzImage and current function triples remain
canonical at `execution-image/` and `artifacts/`. Earlier retained canonical
source archives are listed in the input recipes. Raw output retires only after
this analysis and its small extracts are pushed.

After evidence commit `c52ff7f42` was pushed, RT removed its
`native-arrivals` build leaf and the published guest/code/diagnostic outputs: 41
paths, 28086 regular files, 3058769920 unique allocated file bytes.
These deep raw citations now name retired outputs; the committed CSVs retain
their observations. All 1064 current artifact/image references stay hash-identical;
all 4 exact source/input archives pass CRC checks, and native IR/aggregates
pass gzip integrity checks. Canonical images, manifests, function triples and
archives remain. Two reusable RT build roots remain.
[Removal inventory](../../archive/experiments/rt-live/native-arrivals-data/retirement.csv).
