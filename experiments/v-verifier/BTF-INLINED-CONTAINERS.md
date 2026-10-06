# Inlined parameter container views, 2026-10-06

C++ LLVM/libbpf rule `e0b6ed10` recovers enclosing read views retained only
in an inlined callee's source parameters. Paired stock KVM loads remain
**790 built / 22 accepted**: **zero additional functions pass load or run
composed**. Candidate first-failure classes (a)/(b)/(c) are **69/45/654**,
versus **71/45/652** for the control. Two first container failures clear;
their next failures remain visible and are not admission gains.

## Generic rule and observed origin

The enclosing-read pass previously excluded every source parameter from
its debug-value analysis. After LLVM inlining, a callee's parameter is a
local view in the containing definition. Optimization can preserve the
container conversion only in that parameter's constant debug expression.
Excluding it loses source type information that still exists in LLVM and BTF.

LLVM API inspection of `mnt_put_write_access` shows its own parameter as
`arg=1, inlined=0`, and the enclosing `mount` view as `arg=1, inlined=1`,
with `DW_OP_constu 32, DW_OP_minus, DW_OP_stack_value`. The read at child
offset 56 is at parent offset 88 after the −32 container conversion.
An initial TBAA investigation found no alias metadata on the inspected kernel
loads; no TBAA recovery rule was added.

The pass now considers a parameter view only when LLVM records an inlined
location and its source subprogram differs from the current definition's.
The definition's own parameter descriptions remain excluded. All existing
conditions remain: a complete uniquely matched enclosing BTF record, exact
available source layout/qualifiers/tags, a known native member origin,
constant offset, an actual embedded-record relation and an exact accessible
field. Ambiguous views, unsupported expressions, scalar roots, narrowing,
variable offsets, atomics and invalid embedding remain excluded.

This is still the **experimental opt-in** read consumer. It types only the
dereference address through stock `bpf_rdonly_cast`, preserving raw guards,
stores and returned values. It supplies untrusted read authority, not
per-CPU provenance, trusted references or writable ownership. Kernel code,
verifier semantics/limits and the upstream classifier are unchanged. No
source/IR text matching, ELF rewriting or deleted Python generator is used.

## Paired measurement

The protected completed 6531 cut contains **1,006 roots**, rather than the
earlier container/scalar snapshot. Both arms freshly compile all **41**
residual container roots from identical retained source cuts. All selected
input hashes match the preceding [parameter replay](BTF-DEFINITION-PARAMETERS.md).
The other **965 build outcomes / 749 emitted objects** are explicitly reused;
all restored hashes match the recorded census. Both arms freshly load all
790 objects. This is not a fresh whole-cohort build or a new extraction.

Both recipes retain the protected `db39f5fc` pipeline, `7895b485` late type
analysis and the existing native pointer read consumer. Only the pre-entry
enclosing-read plugin changes, from the recorded `4273e859` implementation
to the inlined-parameter rule. The default recipe is unchanged.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 71/45/652 | 69/45/654 |
| Container / scalar first failures | 41 / 24 | 39 / 24 |
| Container reads typed / target roots with reads | 12 / 4 | 16 / 7 |
| Container views | 16 | 22 |
| Target functions accepted | 0 / 41 | 0 / 41 |

Four additional reads change executable sections in three objects. Their
raw stock failures are:

- `mnt_put_write_access` and `path_get`: the original `vfsmount` offset 56
  rejection is replaced by `R1 type=untrusted_ptr_ expected=percpu_ptr_,
  percpu_rcu_ptr_, percpu_trusted_ptr_`. The recovered enclosing read does
  not establish the next helper's per-CPU provenance/authority requirements.
  The unchanged classifier places this message in class c,
  `other_verifier_or_interleaved`.
- `tlb_remove_table_rcu`: two reads are typed; its `callback_head` offset 16
  rejection becomes a later offset 24 rejection in the same container class.

There are no paired admission changes or other terminal diagnostic changes.
The [complete table](btf-inline-containers-6531-20261006.tsv) retains every
build, verdict, class, cluster and raw message. Of 39 remaining container
first failures, **17** are variable offsets; the earlier rough count of 19
was incorrect. Other residual cases need further source/field recovery or
pointer permissions; this rule does not resolve them.

Real composition binds the unchanged 22 admitted objects, exercises **21
clean providers**, executes **4,234 compiled calls / zero fallbacks**, and
finishes with successful native-equal BusyBox output. `tracefs_d_revalidate`
is not exercised. None of the 41 changed targets runs; composed gain is zero.

Both read-only instruction audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with zero indirect calls,
reserved-register operands or invalid terminals. The legitimate native
fatal-bug no-return terminal remains identified by its native BTF flag.
The previous IR-origin fixes for the original 30 invalid forms remain in force.

The extended host fixture recovers both new inlined parameter reads and the
five existing positive reads. It checks exact load addresses, raw null guards,
store/atomic/volatile preservation, idempotence, mismatched entry parameter
exclusion, missing/wrong/tagged helper rejection, ambiguous/changed native
layouts, and 2,000 native differential inputs. These are diagnostics; the
execution counts above come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. At most four
compile workers are used; no kernel build, LTO link or whole-IR extraction
occurs.

## Raw evidence and disk

`results/v-inline-containers-6531-20261006.tar.gz` contains both effective
recipes, 82 newly emitted objects, pass artifacts/sources, compiler logs,
host tests and LLVM origin diagnostics, all three guest transcripts, form
audits and the complete table. Earlier container/enclosing/join/per-CPU/
definition archives supply the reused objects, protected compiler and exact
source cuts; this archive retains their hashes instead of duplicating IR.

Archive: 4,102 files / 24,854,964 bytes; SHA-256:
`ac1b89edc87eaa4fc4a36cd561b0d7aa0a21f46a4457301bcfb417b9ee01d23f`. Every file is content-hash checked after packing and
`gzip -t` passes. Completed owned build variants and expanded results are
removed after verification. The single active V build root and retained
65 source cuts remain. **End counts: 22 accepted; classes 69/45/654;
21 clean composed; gain 0.**
