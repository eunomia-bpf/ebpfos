# A retained image pair can be two kernel ABIs behind its loader

A retained guest pair is a frozen kernel plus a loader built from current
source. When the kernel side of a publication ABI changes after the pair was
built, the loader still compiles and still reaches the kernel; the failure
surfaces as a syscall errno on an unchanged test node and looks like a
replacement defect. On 2026-11-05 the documented scoped live control
(`docs/testing.md`, `live-scoped-control.json`, `/workspaces/LIVEAOT-inputs`)
reported `publication_error -22` with `linked_entries 0` on both `runtime-view`
and `aot-view`, and TEST's one-shot reported the same rows failing.

Two kernel commits created the gap. `5e741d1bb` (31 Oct) replaced
`if (attr->link_create.target_fd || …) return -EINVAL` with decoding that fd
as the cgroup scope, so a loader that fills `target_fd` from `--cgroup` now
sends a scope the Oct-30 kernels reject. `66de86a57` (3 Nov) deleted
`BPF_KERNEL_RULE_SCOPED_FUNCTIONS` from `bpf_kernel_rule.h`, so the
`#ifdef BPF_KERNEL_RULE_SCOPED_FUNCTIONS` leg in `runtime/link/image_link.c`
is compiled out; the Oct-30 kernels require that bit whenever
`function_flags` carries no other value. A four-way matrix over exactly those
two variables, each loader built from the same committed source with one or
two edited lines, is decisive: flag and `target_fd=cgroup` (committed source)
gives `-EINVAL`; flag only gives `-EINVAL`; `target_fd=0` only gives
`-EFAULT`; flag plus `target_fd=0` publishes and restores 2 entries and both
views pass. One leg alone is not enough, and neither leg is visible from the
committed source, which now sends neither.

The same trap covers the older loader kept beside a pair: the pair's own
Oct-30 `image-link` publishes and restores 2 entries, but it writes the staged
`functions.tsv` scope suffix unquoted, so `json.loads` on the transaction
receipt fails at column ~1025 with a bare `__pi___startup_64` token. A
receipt that does not parse is not a rejection and not a pass; the
publication it witnessed is real.

The classification that resolves it: run the same committed client against a
kernel at or after the ABI commits. On the Nov-4
`plt-inputs/timing/current` pair, the committed loader with
`function_flags 0` and `--cgroup` reaches `publication_error 0` on `aot-view`
(linked 2, restored 2) while `runtime-view` returns `-EOPNOTSUPP`, so the
rule-link errno belongs to the retained pair. Publication is not replacement:
that pair's native image rejects `hex_to_bin` (`R1 invalid mem access
'mem_or_null'`), leaves it trusted, and `during.bin` equals `before.bin`, so
the pair proves the ABI classification and nothing about live replacement.
Compare the kernel build string in `kernel.log` and the `vermagic` of both
fixtures before trusting either side: the Nov-4 pair's own fixture carries no
`/proc/entry_link_source`, and the Oct-30 fixture runs on both with the same
`7.1.8+ SMP preempt mod_unload` vermagic.

Evidence: `results/live-scope/current-rungs/retained-control-causes-20261105/`
(matrix legs `guest-matrix-*`, old loader `guest-documented-oct30loader`,
retained cohort `guest-refreshed`), analysis in
[the current-rung report](../../../experiments/aot/liveaot/current-rungs/analysis.md#retained-live-control-failures-after-the-2026-11-05-one-shot).

Rule: when a retained-input function check fails with a publication errno,
identify the pair's kernel date and diff the loader's ABI-dependent lines
against the kernel changes in that interval before treating it as a
replacement or test defect. Rebuilding the pair is the fix; a locally patched
loader only identifies the cause.

The current-client replay on retained Native50 also exposes a metadata gap,
independent of the old scoped-link ABI. Job 183 builds the observer with the
image SDK and pahole 1.31 and builds the loader from current main. It boots,
loads the compiled programs, then fails before publication because the native
BTF has no FUNC for `__pi_startup_64_load_idt`. The native ELF still has that
text symbol. The same name is absent from both retained Native50 BTF files
(`native.vmlinux` and `native-global-vars.vmlinux`), while the old LIVEAOT
native BTF contains it. This is not an unresolved ELF symbol or a verifier
failure.

The retained full rung-6 producer's `prepared/entries.json` also declares that
target with `text_target: true`, so using the complete producer would not
repair this binding. Its `source_sections` names resident text; absence of a
BTF FUNC does not establish that the body was retired. Do not drop the entry,
mark it table-only, invent a target ID, or accept a transaction that never
published it. The image producer must preserve the source function contracts
for the native entries it publishes. REPRO owns that image-generation path;
the function workstream retains this failure until a matching image can execute it.

Evidence: `results/function-runtime-20261106/native50-current-loader` and its
generated Runtime path receipt in `docs/function-status.md`. The native oracle
is a separate existing control; passing it does not pass runtime publication.


The current shared-loader per-scope replay (job 191) reaches the same ABI
boundary on the retained Oct-31 AOTDEMO image. Its receipt is valid JSON:
program loading succeeds and `publication_attempted` is true, but publication
returns `-EFAULT`. The owning recipe records kernel
`69d81c4f186ef361df0bd9c1e1663b56e9d6c0e0`. That kernel's UAPI requires
`BPF_KERNEL_RULE_SCOPED_FUNCTIONS` to interpret `function_btf_ids` as function
records; without it, the receiver expects separate ID and program-FD arrays.
Current UAPI instead always uses function records, reserves the flag field as
zero, and leaves `function_prog_fds` zero. Sending that current packet to the
old receiver explains the bad user address. The valid receipt and real guest
failure are under `results/function-runtime-20261106/per-scope-shared-loader`.
Do not repair the historical receipt or use the old loader to claim that
current-main scoped publication passed.


The native call-boundary replay reaches the same retained-kernel boundary.
Job 205 runs current-main compiler and driver on accepted Native50. Entry
publication and native/component calls execute, then the caller of an empty
record argument fails with 'malformed void argument'. The caller IR still
contains the original zero-sized record in its debug prototype; it is not a
lost C type. Native50's btf_distill_native_func_proto machine code returns
EINVAL when the argument size is zero. Current main already contains kernel
commit de76c6c4e, which represents NO_CLASS arguments without a tracing
argument slot. Its variadic layout handling also postdates this image.
Another compiler or verifier change cannot update a retained running kernel.

The full AOT image used by jobs 204 and 280 instead returns EOPNOTSUPP
at entry publication. Job 280 confirms that the current pinned-source module
loads successfully after the generic module-BTF repair; the generated row
now records the subsequent driver failure rather than module load failure. Native50's successful publication separates
that AOT failure from the current client and module preparation, but does not
identify the AOT cause. Preserve both failures. The native boundary row stays
failed until the complete check executes on the accepted current-rung image;
do not omit empty-record or variadic cases to qualify the older image.

Evidence: results/function-runtime-20261106/native-boundary-native50-control
and results/function-runtime-20261106/native-boundary-source-btf, including
the guest results, caller verifier logs and generated function receipts.


The matching ftrace SDK replay also separates preparation from kernel
publication. Job 241 loads the rebuilt module, but its retained operations
sidecar still names the old local allocation offset. a723c39d1f refreshes
those coordinates from the rebuilt provider ELF. Job 244 then reaches the
actual rule-link syscall and the retained November-4 kernel faults in
bpf_entry_code_get with a 0xcccccccccccccccc pointer.

This follows the non-syscall task-view bug already fixed by kernel e98264657
on November 5. The old task_view_slot returns NR_syscalls for an address
absent from the syscall table; task_view_prepare treats that positive value
as a real slot and writes beyond the table before retaining the program
graph. Current main returns -ENOENT and keeps such bindings on the text-view
path. Do not add another pointer check or omit the function binding to make
the old image pass. The full publication check needs an image containing
that existing fix. Its raw panic is retained in
results/function-runtime-20261106/btf-publication-current-coordinates/image/run-serial.log.gz.


The pinned-source native ABI replay (job 259, d53b732d61) reaches the same
retained-image fault after module preparation succeeds. Its native/component
and callx cases execute before the sleepable-context control publishes a
syscall root together with a module callback. The callback is not in the
syscall table, so the November-4 image takes the old out-of-range slot and
faults in bpf_entry_code_get with the same 0xcccccccccccccccc pointer. This is
not a remaining module BTF failure. Current main already contains e98264657;
changing the compiler, removing the callback control, or rerunning the same
image cannot validate that kernel fix. Retain the complete failed check until
a matching accepted image can execute it.

Evidence: results/function-runtime-20261106/native-boundary-pinned-sdk-source/
native_abi/native-entry-stack, especially kernel.log.gz, results.csv.gz and
module.rc.gz. The receipt-generated Native call boundary row remains failed.


Job 278 reproduces the runtime target failure on clean current main
3b503619c7. The Native50 ELF has the resident local symbol
__pi_startup_64_load_idt, while its DWARF subprogram at that exact address
still names startup_64_load_idt. Kbuild's startup objcopy rule prefixes ELF
symbols without rewriting DWARF names. Neither spelling has a FUNC in the
retained image BTF. This narrows the metadata loss to renamed native
function descriptions rather than missing machine code or a loader errno.

Main already has the generic unique-address fallback in pahole patch
4a937d47ce. Re-encoding detached BTF from this retained ELF with the current
shared encoder can distinguish that existing producer repair from another
encoder defect; it cannot change the running guest's BTF or qualify runtime
publication. The failed current-main receipt is retained under
results/function-runtime-20261106/runtime-current-main-3b5036.


Job 284 identifies the AOT entry-path failure before any tracing can start.
The boot log reports 'ftrace: No functions to be traced?'; tracefs reports
FUNCTION TRACING IS CORRUPTED and rejects function-graph setup with ENODEV.
The linked image has equal __start_mcount_loc and __stop_mcount_loc symbols.
The AOT linker correctly removes records for replaced native instructions;
keeping those obsolete addresses would describe different machine code.

The kernel must accept an empty built-in ftrace record set and initialize its
record list when the first instrumented module arrives. Module unload and
init-text reclamation must also handle deleting that first list node, without
assuming a permanent core page precedes every module. This is a generic
empty-image/module lifecycle case. The kernel fix removes the empty-table
failure and the first-page refusal; KVM confirmation needs the fixed kernel.
Raw evidence is retained in
results/function-runtime-20261106/native-boundary-entry-trace/native_abi/
native-entry-stack (kernel.log.gz, entry-trace-setup.gz and entry-trace.gz).


The zero-core-ftrace current-kernel replay (job 293) passes module loading and
executes the C native/component/callx cases, then faults in the legacy
load-only controls. Symbolization places the write at the named incoming
stack initialization in do_check_common: an ABI prefix larger than the
declared physical incoming area underflows its stack-slot index. Initialize
the intersection of those two regions; this changes no admission rule or
physical frame layout. Raw evidence remains in
results/function-ftrace-empty-core/kvm-core-callers.

Those synthetic invalid-contract and context-refusal controls still demand
the checks removed by the maintainer on November 4. They are disconnected
from the active native ABI function checks. The ordinary C execution,
publication, rollback and scoped syscall result comparisons remain; the
syscall observer now also records its actual return value. A function pass
does not establish the deferred contract checks.
