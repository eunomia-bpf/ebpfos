# Native pointer identity in original global bodies, 2026-10-05

The complete matching-image 1,031-function stock KVM cut admits **9/784**,
versus the recorded **7/784**. `__x64_sys_rseq` and `sigaction_compat_abi` are
newly admitted, with no losses or compiler-stage regressions. Composed
execution is unmeasured.

## Observed loss and generic compiler rule

A generated export can already carry a native struct pointer, while its call
to the original global body loses that kind. For example, `avg_vruntime`
receives an `untrusted_ptr_cfs_rq` but the original global parameter is checked
as a generic memory span: `access beyond struct load_weight at off 0 size 256`.
The same loss affects the configured syscall bodies that now verify.

The C++ LLVM BTF pass now applies the existing stock `arg:untrusted` contract
to matching original global definitions in a module with a published stock
fentry admission root. Their actual LLVM symbol and source debug name must
match a unique native BTF FUNC, with matching actual LLVM ABI and parameter
index. Native record names must be unique, including CO-RE flavors. Compiler
adapters with inherited debug names and source-only modules are skipped.

The existing source/native graph checks still apply: available fields,
offsets, qualifiers and explicit tags must agree. The unique native parameter
can anchor the previously retained nested-FWD, omitted-pointer-tag and
flexible-array recovery. The source prototype is preserved. Existing argument
contracts are retained; anonymous, void and incompatible types are skipped.
No instruction, function linkage, kernel code, checker or limit changes.
The contract supplies native pointer kind, with no trust or write permission;
the stock verifier checks callers and field accesses.

## Focused comparison

The 73-function control rebuild is byte-identical to the archived `05c80edb`
objects. The candidate changes metadata in 16 objects and no executable
section. Post-dispatch tags increase from 41 to 60 in the same 34 modules.
The real KVM reload changes the rejection classes from **35/7/24** to
**24/17/23 (a)/(b)/(c)** and adds the two admissions. Most changed rejections
reach readonly-write failures, which remain rejected; `name_to_int` reaches
the existing jump-complexity limit.

In this pinned configuration, native `__x64_sys_rseq` already returns
`-ENOSYS`, and native `sigaction_compat_abi` is empty. Upstream LLVM extraction
of the captured source confirms those bodies; their BPF bodies remain two
instructions and one exit respectively. These admissions remove parameter
checks before the unchanged bodies. Recovered field accesses and composed
execution are not demonstrated by these two gains.

## Complete canonical cut

All 1,031 captured C++ source units are rebuilt. Each first compiler stage
matches the control: **784 compiled, 205 codegen stops, 40 entry stops and two
lowering stops**. All 784 objects are loaded in twenty real KVM guests.

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded full control | 784 | 7 | 35 | 7 | 735 |
| Focused candidate | 73 | 9 | 24 | 17 | 23 |
| Complete candidate | 784 | **9** | **24** | **17** | **734** |

The 711 libbpf BTF-resolution rejections remain. Verifier-resolved rejection
classes are **24/17/23**. The original decision table's 79 class (a) roots
still compile 71, with six entry stops, two codegen stops and zero admissions.
The two gains belong to the current native cut's whole-record type cluster.
Historical diagnostic and differently shaped cut counts are separate.

756 full objects are byte-identical to the archived control; 23 change only
metadata. Five large closures also change executable layout:
`complete_walk`, `serial8250_default_handle_irq`,
`serial8250_handle_irq_locked`, `serial8250_modem_status`, and
`serial8250_start_tx`. Replaying all five with the old BTF rule also changes
their executable layouts relative to both the archive and candidate. This
pre-existing compiler variability prevents a full byte-identity claim. All
five retain the same pre-verifier missing `bpf_ebpfos_component_fault`
diagnostic. The 73 focused candidate objects replay byte-identically in the
complete build.

The full **784-object / 2,893-function** read-only audit finds zero callx,
reserved R11 operands or invalid terminal forms. The old-rule layout replay
also has zero invalid forms across 187 functions. The previous 30 targeted
form repairs remain at LLVM IR origins; no post-codegen repair is used.

Seven host pipeline tests pass. The new regression keeps the original LLVM
definition global and checks actual emitted BTF_FUNC_GLOBAL and parameter
DECL_TAGs on both that definition and its export, pre-publication exclusion,
and repeated-pass idempotence. Native BTF, import and eight source-record
graph cases also pass. The focused 73-object / 218-function audit has zero
callx forms, reserved R11 operands or invalid terminal forms.

Compiler: LLVM 18.1.3, frozen R C++ recipe/checkpoint `46662a6d`, archived
Python orchestration from that commit, plus retained BTF `05c80edb` for the
control and this candidate for the new rule. Later shared-checkout changes
are excluded. Canonical inputs are `/workspaces/canonical/20261004-f696333e3/`.
The Linux 7.1.8 image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the loader links matching `libbpf-current-cc0b.a`. Guests use four-vCPU q35
KVM, host CPU and 3 GiB RAM. These are ordinary FENTRY stock loads with no
attach and no L1 component flag. Admission is not composed BusyBox execution.
The upstream checker and budgets are unchanged. No removed generator was
restored or invoked; Python only orchestrates and reports.

All **857 loads in 22 guests** (73 focused plus 784 complete) have one
LOAD_RESULT per case and case-end/guest-end markers. Every accepted case has
a real positive program FD. The harness reaps only that batch's QEMU process
after guest completion; shutdown status supplies no admission inference.

Raw archive: `results/v-btf-source-globals-20261005.tar.xz`. It retains frozen
C++ sources/plugins, native ABI, focused/control/replay/full objects, compiler
logs, all wire/decoded guest logs, tests, audits and comparisons. The unchanged
1,031 source units and full control objects are reused from
`results/v-btf-parameter-20261005.tar.xz`, with input member names and SHA-256s
in `captured-inputs.json`. Their expanded copies and the reused build output
are removed after compilation; no large image or linked IR is duplicated.
See the [complete table](btf-source-globals-20261005.tsv).

**End counts: canonical native cut 784 compiled / 9 accepted;
(a)/(b)/(c) 24/17/734. Composed execution unmeasured; V composed gain 0.**
