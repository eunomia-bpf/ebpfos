# Native parameter identity without whole-graph replacement, 2026-10-05

The C++ BTF pass adds one stock-verifier admission on the matching-image
1,031-function BusyBox cohort: **784 compiled / 7 accepted**, versus the
recorded 784 / 6 control. The new admission is `is_mergeable_anon_vma`; there
are no losses or compiler-stage regressions. Composed execution is unmeasured.

## Compiler rule and observed loss

The largest resolved rejection cluster is 42 whole-record memory-span
failures. A C struct pointer arrives from the stock tracing context, but an
untagged global parameter is checked as generic memory before the source body
is reached. For `is_mergeable_anon_vma`, this attempts a 136-byte span starting
at `vma_merge_struct.mm` and fails with `cannot access ptr member mm`.

The retained call-type rule required a complete source/native graph. Kernel
source debug descriptions can contain nested forward declarations, omit BTF
pointer tags, or represent a zero-sized flexible array with an unknown count.
Completing the entire graph was tried previously without an admission gain;
that importer also encounters unsupported annotations deep in kernel graphs.

The new rule keeps the existing source prototype. Its unique native FUNC,
parameter index and actual LLVM ABI identify the parameter. It checks every
available source field, offset, qualifier and explicit tag, while allowing
those three missing-description forms. The named outer source record must be
complete, and its native name must be unique, including CO-RE flavors.
Anonymous/void pointees, wrong fields and conflicting annotations are skipped.
Existing argument contracts are preserved. Standalone value facts retain the
strict complete-graph comparison.

LLVM emits the ordinary `arg:untrusted` parameter DECL_TAG. The stock checker
resolves the actual native record and verifies reads and callers. The rule
adds no pointer trust, ownership, allocation bounds or write permission. It
imports no replacement graph and changes no checker, kernel code or limits.

## Paired focused cut and complete cohort

The control is M2's recorded stock load at compiler checkpoint `46662a6d`,
`results/m2-unified-typed-load-20261005/`. Its 73 stock-resolved roots are first
rebuilt with frozen C++ plugins: **all 73 objects are byte-identical to the
recorded objects**. The candidate changes BTF in eleven, with identical
executable sections in all 73. Post-dispatch parameter tags rise from 30 in
23 modules to 41 in 34. Eight terminal diagnostics change. The focused KVM
reload admits seven rather than six, with classes **35/7/24**, versus
**42/5/20** in the recorded control.

All 1,031 captured C++ native-cut source units are then rebuilt with the same
frozen recipe and candidate. Every first compiler stage matches the recorded
full table. All 784 emitted objects are loaded in twenty real KVM batches.
The same seven functions are admitted; no additional admission is inferred
from a build. The 711 BTF-resolution failures remain, including 546 missing
`bpf_ebpfos_component_fault` roots. One incompatible extern diagnostic changes
only its object-local FUNC_PROTO number.

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded full control | 784 | 6 | 42 | 5 | 731 |
| Focused candidate | 73 | 7 | 35 | 7 | 24 |
| Complete candidate | 784 | **7** | **35** | **7** | **735** |

Class (c) includes loader failures; the final verifier-resolved rejection
counts are **35/7/24**. Earlier stops are **205 codegen, 40 entry and two
lowering failures** in both full tables. Among the 79 class (a) rows in the
original `cut-decision-table.tsv`, 71 compile, six stop at entry and two at
codegen; none is admitted. The new gain belongs to the current cut's type-loss
cluster. The historical 892/222 diagnostic and earlier 150/7 captured cut are
separate measurements and are not added to this count.

Accepted: `arch_cpu_idle_exit`, `fault_in_kernel_space`, `irq_fpu_usable`,
`is_mergeable_anon_vma`, `ksoftirqd_should_run`, `rcu_is_cpu_rrupt_from_idle`,
and `vruntime_eligible`.

## Validation and retained evidence

Six host pipeline tests pass, including an emitted parameter tag with a
nested source FWD retained, repeated-pass idempotence, conflicting fields or
tags being skipped, and an unknown outer record being skipped. The existing
native BTF, import and eight source-record graph cases also pass.

The full audit covers **784 objects / 2,893 emitted functions**: zero indirect
callx forms, zero reserved R11 operands and zero invalid terminal forms. The
previous repairs remain at LLVM IR origins; no ELF repair is used. All 857
loads in this run (73 focused plus 784 complete) have a single LOAD_RESULT,
case-end and guest-end evidence. Accepted cases contain actual program FDs.
Two focused guests initially survived shell-group termination because timeout
created another child process group; the harness now cleans up only processes
with that batch's exact initramfs argument after guest completion. No verdict
or incomplete case is inferred from shutdown status.

Compiler: LLVM 18.1.3, frozen R C++ recipe/checkpoint `46662a6d`, frozen Python
orchestration from that commit, plus this C++ BTF rule. Later shared-checkout
changes are excluded. The baseline full objects were removed by their owner
after the 73-object comparison; full executable byte identity is not claimed.
The native cut inputs and ABI dictionary were captured before cleanup.

Kernel: the original canonical `f696333e3` Linux 7.1.8 image, SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`,
with matching canonical BTF and static libbpf `libbpf-current-cc0b.a`.
Four-vCPU q35 KVM, host CPU, 3 GiB RAM; ordinary FENTRY stock loads, no attach
or L1 component flag. The upstream checker and budgets are unchanged.

Raw archive: `results/v-btf-parameter-20261005.tar.xz`. It retains 1,031 captured
source units, the native ABI dictionary, C++ plugins and sources, both focused
object sets, all 784 full objects, compiler logs, all 22 guest wire/decoded
logs, case manifests, classifications, tests and the final audit. The 82
removed Python generators remain absent and were not restored or invoked.
One owned build directory was reused and its disposable outputs removed.
See the [full comparison](btf-parameter-graphs-20261005.tsv).

**End counts: canonical native cut 784 compiled / 7 accepted;
(a)/(b)/(c) 35/7/735. Composed execution unmeasured; V composed gain 0.**
