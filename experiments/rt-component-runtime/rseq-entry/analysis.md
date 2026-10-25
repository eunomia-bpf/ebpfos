# Unsupported-rseq loading and attachment, October14

The final differential is `results/rt-busybox-rseq-entry-20261014-06/`.
It executes original `__x64_sys_rseq` through a compiled entry on actual
BusyBox process startup, rather than sending a copied file object to a private
request fixture. RSEQ is disabled in the configured Linux kernel, making this
an intentionally small, stateless first entry. The installed window has
**129 exits and 129 direct compiled source calls**, with zero bad source or
observed returns. Native Linux runs separately: the same window has129 exits
and no compiled calls. Each includes64 explicit syscall inputs and65 BusyBox
startup entries. All192 explicit results across before/installed/removed
windows and all16 BusyBox copy/compare outputs match; both guests report zero
failures. [Extracted counts](phases.csv), [cases](cases.csv), [verdict](verdict.csv).

The product change to `runtime/link/compiled/load.c` supplies stock PROG_LOAD's
expected attachment type, BTF target ID and target descriptor without changing
the old descriptor structure or its callers. A separate cold registration API
creates the stock tracing link; closing that link is its inverse. In the
compiled guest, the C manager and these operations themselves pass through the
project's retained compiler pipeline and the L1 verifier. The manager processes
174 instructions; the component processes12 with the original independently
checked, two function records and94 JIT bytes. The one-million-instruction
limit is unchanged. Libbpf prepares ELF/BTF and retains maps; the test controller
passes prepared buffers to the compiled manager and reads results. Native mode
uses the same runtime C compiled natively for cold-operation comparison, while
actual original syscalls remain native. [Program](program.csv),
[operations and transport timings](operations.csv).

Both guests reproduce the old API's missing-attachment failure (-22) and a
wrong-BTF-kind refusal (-22). The correct matching-image target is BTF ID27489.
The compiled registration remains active after its program FD is closed: the
kernel link retains that program. Once the compiled runtime closes the link,
the next64 calls have zero compiled executions and native Linux still returns
ENOSYS. This is explicit removal, not a runtime fallback path. Its one measured
load transport is249000ns, attach2293513ns and removal2218519ns. These are
single controller/test-run intervals, not a switch-latency distribution,
ordinary-call overhead or an isolated native/eBPF speed comparison.

Separate compilation found a real linker refusal: the unchanged provider's
unused register-frame pointer had already become an integer physical argument,
while the caller retained its pointer argument. The previous importer refused
with `physical=0 ... source=1`. The C++ importer now permits this one ABI case
only with identical complete logical source types, matching register contracts,
a provider definition that never observes the argument, and direct calls with
no escaping callable, musttail or operand bundles. It supplies scalar zero,
never converts a kernel pointer to an integer. It retains argument-producing
instructions, source metadata, the original body and result. A provider that
returns the argument, an escaping import and a changed source layout all
refuse. The five controls include the old valid refusal and repaired direct
call. Five additional host controls check nonzero signed-32-bit returns versus
zero, wider and variable results. [Checks](checks.csv); raw host JSON and
lowered-bound IR are retained in the final run.

The component has12 BPF slots: the entry calls the two-instruction original
subprogram directly. Whole-module optimization in the earlier diagnostic
folded that call into a constant return even with the original marked noinline.
Compiling provider and caller separately, checking their logical and physical
imports, then linking without another whole-module optimization retains the
actual call. No bytecode rewriting or source-body rewrite was used.

The mechanism has a narrow semantic condition. Stock `fmod_ret` skips the
native implementation only on a nonzero return; the selected original's whole
return domain is exactly -38, and the loaded source checker verifies that same
constant. The observed129 calls and129 matching exits support execution of
that direct source call. Native-body suppression is an inference from this
checked domain and the kernel's trampoline implementation, not a measured
instruction counter. This interface cannot faithfully replace general bodies
that return zero, void or out-of-range values, and is not used for the private
file-reference component. A syscall entry attachment also does not establish
ordinary source-call overhead or a complete scheduling/IRQ/continuation drain.

Execution identity: Linux7.1.8 #6, Clang/LLD18.1.3, four vCPUs/1024MiB,
KVM enabled; image `.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Descriptor BTF is that build's `vmlinux`, not canonical BTF IDs. The image has
previous generic typed-store/global-argument checks and is not claimed to be
an unmodified upstream kernel. Component compiler is the frozen RT dentry
selection toolset; runtime compiler is the retained registered-direct toolset.
Their exact tool hashes, stages and libbpf identity are in compressed
`context.json`, compiler records, source snapshots and command logs. The
unchanged original is selected from the WK prepared module and compared with
canonical Linux's actual native implementation in its separate guest. WK's
recorded input hash is
`a08918184982b1370a071c3c17eb5e1ca2eaf5e38a8bf15dfd01081026637dce`.

Earlier raw attempts are kept with their actual scopes:

- `results/rt-busybox-rseq-entry-20261014-01/`: canonical selected original and
  WK row inspection only; no KVM execution.
- `...-02/`: native guest's independent kprobe could not register (ENOENT);
  stopped before workload. The linked call had also been folded to a constant.
- `...-03/`: mounting tracefs did not fix the same kprobe failure. Inspection
  established this image has KPROBES disabled; no source execution result.
- `...-04/`: separate compilation exposed the physical pointer/scalar import
  mismatch. Host refusal before any KVM guest.
- `...-05/`: repaired link retained its direct source call, but a kernel
  execution breakpoint refused EINVAL before workload. The x86 implementation
  also requires KPROBES for kernel execution breakpoints (and its execution
  length contract is sizeof(long), not the attempted1). No breakpoint result
  or native-body count is inferred from that failure.

All these paths use the common prefix
`results/rt-busybox-rseq-entry-20261014`. Each failure is distinct from final
execution. Raw compiler tools/build outputs are compressed; no canonical image
or BTF was copied. The final extractor passes27 comparisons; all seven extracted
CSVs are under1MB.

The next real step is publishing a second admitted entry and measuring its
in-flight return/quiescence and registration lifetime. This result contributes
one exercised original entry in this scoped workload, not a new WK admission
or a general 1/1012 replacement census; stateful groups and the 80% target
remain open.

Fresh stateful regression `results/rt-rseq-fileref-regression-20261014-01/`
runs separate native/compiled KVM after the loader/importer changes:144
requests/432 original calls/eight held switches/eight registration rollbacks/49
expected refusals/zero failures per guest. All five complete histories in each
guest match the preceding `results/rt-fileref-group-20261014-03/` run, and both
source component executable objects remain identical. The manager executable
object changes with the new APIs, while its verifier work remains4990
processed instructions. That comparison is explicit in [regression.csv](regression.csv); this
private stateful regression does not establish live file-object routing.
