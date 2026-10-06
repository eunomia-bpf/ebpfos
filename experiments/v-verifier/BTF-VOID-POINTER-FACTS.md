# Native pointer facts versus void debug aliases, 2026-10-06

C++ LLVM/libbpf fix `430623ad` prevents an erased debug pointee from blocking
an available native BTF field or return type. Paired stock KVM loads remain
**790 built / 22 accepted**, classes (a)/(b)/(c) **65/45/658** in both arms.
**Zero additional functions pass load or run composed.** All 59 target
objects are byte-identical despite the recovered LLVM facts.

## Observed compiler bug and generic fix

The type pass seeds source debug descriptions before propagating native field
and call-result facts. A `void *` alias can describe the same SSA value as a
typed pointer. Its pointee ID of zero used to enter the fact map first,
blocking derivation from a real BTF member or function return. It could also
make a typed debug description of the same value appear ambiguous.

The pass now skips debug pointer descriptions whose pointee ID is zero.
Native arguments, fields, call results and KOperation results retain their
existing checks. Actual conflicting record descriptions remain ambiguous;
genuinely opaque native returns acquire no record type. No container offset,
source tag, pointer provenance, trust or writable authority is inferred from
an empty description.

LLVM API inspection of the retained `pid_delete_dentry` cut demonstrates the
kernel case. Its native `dentry.d_inode` pointer load formerly carries
`ebpfos.btf.pointee` ID **0**, seeded by the inlined `__mptr` void alias.
After the fix it carries native **45590**, the matching `inode` record.
The negative offset −72 still has no enclosing `proc_inode` debug view, so
this fact alone does not type or admit that container access. A separate
`prepend_path` enclosing view becomes available, but its widened read spans
members and remains excluded by the exact-field consumer.

Kernel source, stock verifier semantics/limits and the upstream classifier
are unchanged. Recovery uses LLVM and libbpf APIs, without source/IR text
matching, ELF rewriting or deleted Python generators. The enclosing and
native pointer read consumers remain experimental and opt-in.

## Paired measurement

The protected completed 6531 cut contains **1,006 roots**. Both arms freshly
compile all **35 container / 24 scalar** residual targets from identical
retained cuts; all 65 retained input hashes match the preceding
[duplicate-record replay](BTF-DUPLICATE-CONTAINERS.md). The other **947 build
outcomes / 731 emitted objects** are explicitly reused. All 790 restored
object hashes match the recorded census. Both arms freshly load all 790
objects; this is not a fresh whole-cohort build or IR extraction.

Both arms use the protected `db39f5fc` pipeline and unchanged enclosing/native
pointer read plugins. The control uses the `cdd06953` type analysis before
entry lowering and again later; the candidate uses `430623ad` in both places.
Using the current control type pass before entry, instead of the older frozen
pre-entry plugin, changes **zero bytes in all 59 control objects** against
the recorded objects. Thus the common placement change does not account for
a paired executable or verdict difference.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 65/45/658 | 65/45/658 |
| Container / scalar first failures | 35 / 24 | 35 / 24 |
| Container reads typed / target roots with reads | 13 / 7 | 13 / 7 |
| Container views | 20 | 21 |
| Native pointer reads typed | 186 | 186 |
| Target functions accepted | 0 / 59 | 0 / 59 |

No paired object, executable, terminal diagnostic or admission changes.
The [complete table](btf-void-pointer-facts-6531-20261006.tsv) retains all
builds, verdicts, classes, clusters and raw messages. The existing consumers
already derive the native pointer-field read types separately, and the newly
available enclosing view produces no eligible additional read this round.

Real composition binds the unchanged 22 admitted objects and exercises **20
clean providers**, with **1,882 compiled calls / zero fallbacks**, successful
native-equal BusyBox output and no divergence. `kernfs_active` and
`tracefs_d_revalidate` are unexercised. The preceding run exercised 21;
the admitted objects are unchanged reused objects, and this run's observed
execution count is reported without treating it as a compiler coverage gain.

Both instruction-form audits cover **790 objects / 2,639 functions / 790
published exits / 50 KOperation sidecars**, with no indirect calls,
reserved-register operands or invalid terminals. The native fatal-bug
no-return terminal retains its BTF flag. The original 30 invalid-form fixes
at their IR origins remain in force.

The new host fixture demonstrates two native origins (field load and call
return) masked by void aliases: zero typed container reads for the control,
two for the candidate. LLVM API checks confirm the native child facts and
exclude an opaque native return; 2,000 native differential inputs pass.
Existing container, nine definition-parameter and eight pointer-consumer
regressions pass, including guards, layout/tag exclusions and idempotence.
Host checks are diagnostics; execution counts above come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
The initial control driver failed during initramfs construction; its wrapper
trace and observed error are retained, with the cause undiagnosed. The retry
and subsequent candidate/composition guests hold the shared KVM lock, use
four vCPUs / 2 GiB, reach `F_GUEST_END`, exit zero and require no console
recovery. Four compile workers maximum; no kernel build or LTO link occurs.

## Raw evidence and disk

`results/v-void-pointer-facts-6531-20261006.tar.gz` contains effective recipes,
118 freshly emitted objects, compiler artifacts/sources and logs, host tests,
LLVM/BTF origin diagnostics, three completed guest transcripts, the initial
preparation failure, form audits and the complete table. Earlier V archives
supply the reused objects, protected compiler and exact source cuts; hashes
are retained instead of duplicating IR. Archive: **5,463 files / 35,496,890
bytes**; SHA-256:
`31e9bc01b2f18907ac8c98eb90117d019e0a611ce7edded718a8dd8c15ccd2a2`.
Every file is content-hash checked after packing and `gzip -t` passes.
Completed owned variants and expanded results are removed; one active build
root (156 MiB) and 65 retained source cuts remain.

**End counts: 22 accepted; classes 65/45/658; 20 clean composed; new admissions 0.**
