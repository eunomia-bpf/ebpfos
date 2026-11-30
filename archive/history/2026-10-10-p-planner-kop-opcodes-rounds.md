# p-planner-kop-opcodes — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="status"></a>

## Original report: `archive/experiments/p-planner/kop-opcodes/STATUS.md`

<a id="status-opcode-koperation-batches"></a>
# Opcode KOperation batches

The generated `PAUSE` bytes and digest match the pinned live descriptor in
`kernel/kernel/ebpfos/koperation_compiler_barrier.generated.h`. The existing
descriptor loaded and executed in a real four-vCPU KVM guest with one native
emission and return value zero: `results/p-kop-opcodes/kvm/guest.log`. Image
SHA256: `e31bb1fdc4fbbd761f17782f729066b65870c7e711b7fb6621259aa164dd96f3`.
This is execution evidence for the existing PAUSE KOperation, not a new
BusyBox admission or composed takeover.

Kernel `8e4cccd9c` and parent `9a0b2e08` add the descriptor-bound typed proof
facility and `RDTSC` KOperation. LLVM MC 18.1.3 generated its nine native
bytes. Image SHA256:
`ac7479655d3384f768e660f4773c35b48681bfece3ab27c7849b82d004c1e7fe`.
The four-vCPU KVM guest admitted the proof with BTF ID 61486, found the native
sequence once in a 104-byte JIT program, and passed 16 bounded TSC comparisons
on each CPU. Raw verifier log, boot log, image hash, compiler identity, and
the shared checkout's dirty paths are in `results/p-kop-opcodes/rdtsc-kvm/`.
This bounded test does not establish a formal semantic proof, whole-tree
admission, or composed BusyBox execution. Arena compat isolation is not
verification.

The next batch adds `RDTSCP`, including the ECX TSC_AUX output. The four-vCPU
KVM image SHA256 is
`9e90ed6b7666c48c3cc8f0573eabd03e01b95c8033c6ff526e59e7695137a570`.
The guest's stock verifier admitted both TSC opcodes; each JIT image contained
one bound native sequence, and 16 TSC comparisons passed on each of four CPUs.
For `RDTSCP`, the guest also compared TSC_AUX with surrounding userspace reads
on the pinned CPU. Raw success and the earlier rejected probe with an
unreachable branch target are in `results/p-kop-opcodes/rdtsc-kvm/`. This is a
bounded same-CPU differential check, not a proof of all time-source behavior.

The `CPUID` batch uses a typed proof with a verifier checked eight-byte output.
Image SHA256 is
`27691871e16d0c3e5e6317a46b93929468dd9c78c726af807e8d406a0287a2ae`.
The stock verifier accepted all 16 probes (leaves 0, 1, 7:0, 7:1 on each of
four vCPUs); every JIT image contained one generated native sequence, and all
four output registers matched a same-CPU userspace CPUID call. The same guest
also passed the prior RDTSC/RDTSCP probes. Raw boot and verifier output is in
`results/p-kop-opcodes/cpuid-kvm/guest.log`; earlier probe failures caused by
reusing `bpf_prog_info` output fields are retained beside it.

The exact 999-function canonical set was rerun with the pinned matching image
and IR and the published baseline compiler flags at parent revision `9a0b2e08`.
Raw output: `results/q-kop-rdtsc-canonical-20261003/comparable-fixed/` and
`results/p-kop-opcodes/canonical-comparable-fixed.log`. Three four-vCPU KVM
batches completed: 258 BPF codegen passes and 94 ordinary stock-verifier
admissions. The published baseline was 257 and 94; the extra codegen pass was
`___task_rq_lock`, which failed guest load with `unresolved_external_btf`.
The same earlier rerun without a stable copy of `bound-pairs.tsv` had 81
`cannot read generated import bindings` failures and is excluded. The pinned
image predates RDTSC/RDTSCP/CPUID descriptors, and P does not yet emit them
from those asm forms, so this rerun measures cohort stability rather than a
new opcode admission. The canonical six dead-entry retries were not rerun;
their published combined total is 100.

The `CLFLUSH` batch uses a verifier checked byte pointer and the bound
`clflush (%rdi); xor %eax,%eax` sequence. Image SHA256 is
`1a78c6d91cfce237edab70926dc11a18300a3cd0d6ff5a45e9409d4546c3899f`.
The stock verifier admitted the probe, its JIT image contained one sequence,
and 16 executions on each of four vCPUs returned zero without changing the
map value. Raw evidence is in `results/p-kop-opcodes/clflush-kvm/guest.log`;
the first probe's rejected unreachable branch is retained as
`guest-unreachable-failure.log`. The value check does not directly observe
cache residency; the emitted instruction bytes and successful execution are
the bounded evidence for this effect.

The `CLFLUSHOPT` and `CLWB` batch uses the same verifier checked byte-pointer
contract with separate MC encodings and CPU feature gates. Image SHA256 is
`f278f0a25a3e241e1640365653bba653af3c32d2baffc6cf9c70195adb4dfb24`.
The stock verifier admitted both programs. Each JIT image contained one bound
native sequence; each ran 16 times on each of four vCPUs with zero return and
unchanged map data. Raw output is in
`results/p-kop-opcodes/cache-variants-kvm/guest.log`. As with `CLFLUSH`, this
is bounded execution evidence, not a direct observation of cache residency.

After the cache batches, the pinned 999-function cohort was rerun with parent
revision `74a0f8c9` and the same matching image, IR, form table, BTF IDs,
bindings, and baseline flags. Raw output:
`results/q-kop-post-clflush-20261003/` and
`results/p-kop-opcodes/canonical-post-clflush.log`. Three four-vCPU KVM batches
again produced 258 BPF codegen passes and 94 ordinary verifier admissions.
Four function-level codegen results changed in opposite directions, leaving
the totals unchanged; none added a verified function. The later cache-variant
commits through `e99d7b22` changed only the kernel gitlink, opcode generator,
probe, docs, and runner wrapper, not the committed compiler passes or pinned
test inputs. Thus this pinned-image measurement also applies to that batch.
It still does not measure composed BusyBox execution or an opcode lowering
gain: the pinned image lacks these new descriptors.

`INVLPG` is rank 68 in the residue and reaches 491 executed functions, with
zero sole-form functions. The new typed pointer proof and bound
`invlpg (%rdi); xor %eax,%eax` sequence passed the stock verifier in a real
four-vCPU KVM guest. The JIT contained that sequence once; 16 runs on each
vCPU returned zero and preserved map data. Image SHA256:
`cdac923fc6cc1b94521334c93f4d0acbc076b8773fc0fa83b91bb82d5a462316`.
Raw output is `results/p-kop-opcodes/invlpg-kvm/guest.log`. The test establishes
bounded execution, not a direct measurement of TLB residency. The source asm
passes an integer address, so P still needs a verifier-visible pointer path
before this descriptor can affect BusyBox admission.

The generator now places each typed-effect call instruction in its opcode
spec. L1 binds the registered service BTF ID into that generated proof and
submits it to the stock verifier. The four-vCPU regression image SHA256 is
`eb405b8931a1759af4a6c99b17a0b08b70b7eea415665ea46eecaffa83b16c6f`.
All seven typed opcodes again passed their verifier, one-sequence JIT, and
four-vCPU bounded execution checks; raw output is
`results/p-kop-opcodes/generated-proof-kvm/guest.log`. This refactor does not
change any native opcode bytes or admit a new BusyBox function by itself.

The post-INVLPG canonical rerun pinned parent revision `49efde9a`, the same
matching image and IR, and the baseline flags. Raw output is
`results/q-kop-post-invlpg-20261003/` and
`results/p-kop-opcodes/canonical-post-invlpg.log`. Three four-vCPU KVM batches
finished: 262/999 BPF codegen passes and 94 ordinary verifier admissions.
The prior pinned round had 258 and 94. The four net additional codegen passes
did not load in the guest; no verified BusyBox function was added. That revision
also includes changes to the P lifter, machine imports, and function routing.
The canonical image predates INVLPG, so none of its changes can be attributed
to the new descriptor. Composed BusyBox execution remains unmeasured here.

The descriptor generator now emits the live descriptor rows for all reviewed
typed opcodes instead of keeping individual handwritten descriptor bodies.
Kernel `d80458d54` passed the stock verifier and four-vCPU bounded execution
for all seven typed opcodes. Image SHA256:
`a653686d3eb7e983fad2a8ef1eadea82dc110235f1b653e66e655378a6cf2bdb`.
Raw output is `results/p-kop-opcodes/generated-descriptors-kvm/guest.log`.
The encoded instructions and proof services did not change in this refactor.
The exact 999-function rerun at parent `02c6bcc7` used the same pinned image,
IR, BTF IDs, form table, bindings, and flags as the prior round. Three
four-vCPU KVM guest batches completed with 260 BPF codegen passes and 95
ordinary stock-verifier admissions. Raw output is
`results/q-kop-post-descriptors-20261003/` and
`results/p-kop-opcodes/canonical-post-descriptors.log`. The prior pinned round
had 262 and 94. Concurrent compiler changes occurred between revisions, and
the pinned image predates the generated descriptor change, so none of these
admission changes can be attributed to this refactor. The six dead-entry
retries and composed BusyBox execution were not rerun.

The `PUSHF64` batch adds a typed RFLAGS read using the MC `pushfq` byte and a
bound `popq %rax` suffix, leaving the physical JIT stack balanced. Kernel
`6be7520d1` built image SHA256
`2fe74a8475adcdc14aafb257b01602cc3d2a3e81e55b65e69f6fb0eedf868a27`.
The stock verifier admitted the proof; the JIT contained `9c58` once, and 16
checks on each of four vCPUs found the fixed RFLAGS bit set and the interrupt
flag equal to the surrounding native read. Raw output is
`results/p-kop-opcodes/pushf64-kvm/guest.log`. This is a bounded check of
those flag bits, not a proof of every RFLAGS bit. P must model the virtual
stack write before lowering the source `pushf` instruction.
The exact 999-function rerun at parent `5b3bdc36` used the same pinned
matching image, IR, bindings, and baseline flags. Three four-vCPU guest
batches completed with 260 BPF codegen passes and 95 ordinary verifier
admissions, unchanged from the descriptor-only rerun. Raw output is
`results/q-kop-post-pushf64-20261003/` and
`results/p-kop-opcodes/canonical-post-pushf64.log`. The pinned image lacks
`PUSHF64` and P does not yet lower the source stack sequence to this typed
operation, so attributable verified-function gain is zero. Composed BusyBox
execution was not measured in this round.

The bound `MOV64rc` CR3 read has a typed proof service and the exact MC
`mov %cr3,%rax` bytes (`0f20d8`). Kernel `5e8b63ac0` built image SHA256
`cba9dda95ca475ddfd27ab5266eb23e0a254fb98036694f78f1b47ad02ab2e97`.
The stock verifier admitted a program that calls the KOperation and its read
service. The JIT contained the bound native sequence once, and both results
matched for 16 runs on each of four vCPUs. Raw output is
`results/p-kop-opcodes/read-cr3-kvm/guest.log`. The recipe binds CR3 and RAX
specifically; writes and other control registers remain unhandled.
The exact 999-function rerun at parent `46f410b0`, including the concrete
encoding check, used the same pinned matching image, IR, bindings, and flags.
Three four-vCPU KVM guest batches completed with 260 BPF codegen passes and
95 ordinary stock-verifier admissions, unchanged from `5b3bdc36`. Raw
output is `results/q-kop-post-cr3-20261003/` and
`results/p-kop-opcodes/canonical-post-cr3.log`. That pinned image predates
the CR3 KOperation, and P does not yet lower the source CR3 read to it, so
the attributable verified-function gain is zero. The six dead-entry retries
and composed BusyBox execution were not rerun.

`PREFETCHT0` occurs in the rank-11 alternative-instruction form, which reaches
748 executed BusyBox functions but is not a sole-form stop. Its typed `u8 *`
proof service lets the stock verifier check the addressed byte; the bound
native sequence is MC `prefetcht0 (%rdi); xor %eax,%eax`. Kernel `4b251da22`
built image SHA256
`3fdaac61fc315538bc7af1d9bd1b36543e93893591f70aa54e780211105fb14e`.
The verifier admitted the probe, the JIT contained the sequence once, and 16
executions on each of four vCPUs returned zero without changing the map
value. Raw output, including the shared checkout's dirty-path list, is in
`results/p-kop-opcodes/prefetcht0-kvm/`. This bounds execution and return
behavior; it does not directly measure cache residency. Lane P must select
the active alternative before binding its memory operand.
The exact 999-function rerun at parent `34af019b` used the pinned matching
image, IR, bindings, and baseline flags. Its first report said 260 BPF
codegen passes and 94 verifier admissions across three four-vCPU guests:
`results/q-kop-post-prefetcht0-20261003/` and
`results/p-kop-opcodes/canonical-post-prefetcht0.log`. The verifier actually
accepted `__hrtimer_setup` in guest batch 1, but an asynchronous clocksource
message split its `F_CASE_RC` marker, so the report classified it as failed.
The generated object is byte identical to the prior CR3 round. Repeating that
100-case batch with the same image and initramfs produced one additional
clean `F_CASE_RC ... 0` for `__hrtimer_setup` and no other admission changes:
`results/p-kop-opcodes/prefetcht0-canonical-guest1-recheck/guest.log`.
The reconciled cohort result is **260 BPF, 95 stock-verifier admissions**,
unchanged from the prior round. The pinned image lacks `PREFETCHT0`, and P has
not yet lowered the source alternative to this KOperation; attributable
verified-function gain is zero. The six dead-entry retries and composed
BusyBox execution were not rerun.

<a id="status-busybox-order-of-work"></a>
## BusyBox order of work

The figures below are the largest `affected_executed` value for a matching
form in `archive/experiments/p-planner/busybox-unmapped-ranked.tsv`. Rows overlap, so
they cannot be added. `archive/history/retired-experiments/a-asm/form-coverage.tsv` supplies the
independent source mnemonic inventory.

| Machine effect | Largest matching BusyBox form | Source inventory |
|---|---:|---:|
| LLVM `read_register` / `write_register` (`rsp`) | 795 each | outside inline asm |
| cache hint `prefetcht0` | 748 | embedded alternative form |
| `cli` / `sti` | 701 each | 3 sites each |
| `pushf` / `popf` | 691 | 5 / 2 sites |
| `rdtsc` / `rdtscp` alternatives | 644 / 521 | `rdtsc`: 1 site |
| `wrmsr` / `rdmsr` | 509 / 492 | 6 / 5 sites |
| `stac` / `clac` alternatives | 496 | `clac`: 1 site |
| CR moves | 491 | `mov` spans 162 source sites, including ordinary moves |
| `invlpg` / `invpcid` | 491 each | 1 site each |
| XSAVE / XRSTOR family | 56 | `fxsave`: 2 sites |
| cache flush | 8 | `clflush`: 2 sites |
| `inb` / `outb` | 1 each | 2 / 9 sites |

`cpuid`, `hlt`, `mwait`, and `pause` have source inventory rows but no matching
unmapped BusyBox form in this table. `cpuid` and `pause` have ready descriptors.
The RDTSC/RDTSCP alternative at rank 37 has three `sole_form_executed`
functions, making it the first ready opcode form here with an immediate route
to the primary metric once P binds the alternative's outputs and the matching
guest image contains the descriptors. The higher ranked interrupt and MSR rows
have zero `sole_form_executed` functions; they still block composed call graphs.

<a id="status-cr0-cr2-and-cr4-read-batch"></a>
## CR0, CR2, and CR4 read batch

LLVM MC assigns all three reads and the existing CR3 read to `MOV64rc`, with
distinct `0f20c0`, `0f20d0`, `0f20d8`, and `0f20e0` encodings. The generator
now keys each reviewed recipe by its bound encoding and a distinct recipe ID.
Kernel `1a909ae1c` exposes separate typed read services and one KOperation
per concrete read. It does not admit CR writes. The four-vCPU image SHA256 is
`c1815258da36fe6d06e3be474ac176a41bda0223b40742d42ca02546b043c175`.
Raw `results/p-kop-opcodes/read-control-registers-kvm/guest.log` contains the
stock verifier's successful loads, one native sequence in each JIT image, and
16 KOperation/service comparisons on each of four vCPUs for CR0, CR2, CR3,
and CR4. The host build log and compiler identity are beside that guest log.
These bounded comparisons do not establish arbitrary control-register state
transitions, and this probe does not compose a BusyBox component.

The BusyBox residue ranks `mov %cr0,$0`, `mov %cr2,$0`, and `mov %cr4,$0` at
102–104; each reaches 485 executed functions and has zero sole-form functions.
`MOV64cr` writes remain `semantic_proof_needed` in the candidate table.

The canonical 999-function cohort was rerun at parent `ddf17dc8` with the
published matching image, IR, CPU feature snapshot, bound pairs, and lowering
table. Three four-vCPU KVM batches produced 260 BPF objects and 95 ordinary
stock-verifier admissions. The published 81-function dead-entry retry was
also rerun in four-vCPU KVM: 81 BPF objects and six admissions. Thus the full
canonical total remains **260/999 BPF and 101/999 stock-verifier admitted**,
the same as the `ad788e7a` round. All codegen and admission results match
function by function; only `update_rq_clock` changed failure label from
`libbpf_load_failed` to `verifier_pointer_type`. Raw output is under
`results/q-kop-post-cr-reads-current-20261003/`,
`results/q-kop-post-cr-reads-retry-20261003/`, and the corresponding
`results/p-kop-opcodes/canonical-post-cr-reads-{current,retry}.log` files.
The first diagnostic rerun with the older section-off table is preserved in
`results/q-kop-post-cr-reads-20261003/`; its ordinary 260/95 result is not
the comparison used here. The pinned guest image lacks the new CR descriptors,
and P has not lowered these source forms to them; the attributable gain in
verified or composed BusyBox functions is zero. Arena compat isolation is not
verification, and no new composed BusyBox takeover was measured.

<a id="status-prefetchw-alternative-batch"></a>
## PREFETCHW alternative batch

The rank-11 cache-hint alternative reaches 748 executed BusyBox functions.
The generator now emits the `PREFETCHW` instruction's `0f0d0f` encoding with
a typed `u8 *` proof service and a host guard matching the kernel's
`X86_FEATURE_3DNOWPREFETCH` alternative selection. The native sequence ends
with a zero return. Kernel `c92d3fc5f` built a four-vCPU image with SHA256
`615659f4efb2e2444fe94c606562d231c5a3e7eb0b033163dfe1d58efbb27f67`.
The stock verifier admitted the probe; its JIT contained one bound native
sequence, and 16 executions per vCPU returned zero without changing the map
value. Raw boot, verifier, JIT, and execution output is in
`results/p-kop-opcodes/prefetchw-kvm/guest.log`. The shared build also saw
another lane's uncommitted `kernel/ebpfos/services.c` edit, recorded beside
the log. The test does not directly observe cache ownership. Intel's
[SDM Volume 2B](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf)
describes PREFETCHW as a hint without functional program effect.

The matching-image 999-function cohort was rerun at parent `48632743` with
the published CPU feature snapshot and lowering table. Three four-vCPU KVM
batches produced 260 BPF objects and 95 ordinary stock-verifier admissions.
The published 81-function dead-entry retry ran in a fourth four-vCPU KVM guest:
81 BPF objects and six admissions. Thus the full canonical result remains
**260/999 BPF and 101/999 admitted**, with no codegen, guest-load, admission,
or first-failure differences from the prior comparable Q round. Raw output is
under `results/q-kop-post-prefetchw-20261003/`,
`results/q-kop-post-prefetchw-retry-20261003/`, and the corresponding
`results/p-kop-opcodes/canonical-post-prefetchw*.log` files. The pinned
matching guest image predates this descriptor, so no verified BusyBox
function can be attributed to it. No new composed BusyBox takeover was
measured. Arena compat isolation is not verification.

<a id="status-paired-irq-flag-opcodes"></a>
## Paired IRQ flag opcodes

Kernel `f0143d6a5` adds separate encoding-bound `CLI` and `POPF64`
KOperations. Their proof calls the kernel's existing `bpf_local_irq_save`
and `bpf_local_irq_restore` kfuncs with the same BPF stack token. The
verifier tracks the token and rejects a program that exits before restore.
The native `CLI` sequence saves RFLAGS then disables interrupts; the
`POPF64` sequence restores those saved flags. This contract applies only
to a matched save/disable and restore region, not bare `cli`, arbitrary
`popf`, or `sti`.

The real four-vCPU KVM image SHA256 is
`ba05523d4c0ff528a9ae5e3a2e8624b3ab49c6f3b8452cc07454db121c51917c`.
The stock verifier admitted the matched TC program, its JIT contained
each bound native sequence once, and 16 executions per vCPU preserved the
interrupt flag observed before and after the pair. An unmatched save was
rejected with `BPF_EXIT instruction in main prog cannot be used inside
bpf_local_irq_save-ed region`. Raw boot, verifier, JIT, and execution
output is in `results/p-kop-opcodes/irq-pair-kvm/guest.log`; the build log
is beside it. This is bounded execution evidence, not a composed BusyBox
takeover.

Kernel `b809cfaaf` additionally registers the same paired descriptors for
sleepable syscall programs, the canonical entry program type. Image SHA256
is `730acecaa2d0c3a3175fe3bf8157d85d1a22aa18a40ef46b2c861a4ca8195812`.
The stock verifier admitted both the TC and syscall probes in the real
four-vCPU guest; each JIT contained one `CLI` and one `POPF64` native sequence,
and each probe ran 16 times per vCPU with the saved IF restored. Each
unmatched-save negative probe was rejected. Raw output is in
`results/p-kop-opcodes/irq-pair-syscall-kvm/guest.log`.

The parent `f740245e` matching-image canonical rerun produced 260/999 BPF
objects and 94/999 ordinary coverage-parser admissions; the 81-function
dead-entry retry added six. The raw `choose_idle_cpu` guest case in the
ordinary run actually loaded and exited successfully, but an RCU stall
interleaved serial text with the verifier PASS line, so the parser marked
it `verifier_pointer_type`. An isolated four-vCPU replay of that same
function at the same revision passed BPF codegen and the stock verifier,
making the corrected total **260/999 BPF and 101/999 admitted**. The raw
ordinary run, retry, replay, and their logs are in
`results/q-kop-post-irq-pair-20261003/`,
`results/q-kop-post-irq-pair-retry-20261003/`, and
`results/q-kop-post-irq-pair-choose-idle-20261003/`.
`results/p-kop-opcodes/irq-pair-function-delta.tsv` records the one parser
classification difference from the previous comparable Q round. The
pinned matching guest image has no new IRQ descriptors and P has not emitted
this pair for the source forms, so this batch added zero verified or composed
BusyBox functions. Arena compat isolation is not verification.

The landed parent `5efc7423` also completed the pinned 999-function ordinary
cohort in three four-vCPU KVM guests: **260/999 BPF objects** and **94/999
coverage-parser admissions**. The only changed row versus the prior comparable
Q round was `find_submount`. Its raw guest case contains `PROGRAM
f_probe_entry PASS` and `LOAD_RESULT 0`, but a watchdog message split the
`F_CASE_RC ... 0` serial line, so the parser marked it failed. On the raw
verifier/load evidence, the ordinary count is **95/999 admitted**, unchanged
from the prior Q round. The raw output is in
`results/q-kop-post-irq-syscall-20261003/` and
`results/p-kop-opcodes/canonical-post-irq-syscall.log`.

The matching IR and image at `/tmp/p-atomicxor8-20261003/` were removed from
the shared machine before the 81-function retry could complete. Its first
attempt stopped at a host splitter-build timeout; the restart stopped because
both pinned inputs were missing. Raw failures are in
`results/p-kop-opcodes/canonical-post-irq-syscall-retry{,-2}.log`. The six
dead-entry admissions at parent `f740245e` remain the last completed retry,
so **101/999 is the last completed combined measurement**; the combined
result at `5efc7423` was not rerun. The attributable gain from this opcode
batch is zero BPF, zero verifier-admitted, and zero composed BusyBox
functions in the pinned ordinary cohort. Its guest image predates the new
descriptors and the lowering did not emit this pair.

The pinned image bytes were later found at
`.build/m3-slice-runtime/original-bzImage` and
`.build/m2-busybox-canonical/image.bzImage`; both have the canonical image
SHA256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The matching linked IR is still missing. A rebuild from kernel gitlink
`515e6c58c`, Clang 18.1.3, and the recorded full-LTO config produced IR
SHA256 `9293eb77c7054a2a29ef5ba6124c707648bbfb421684adb77a8a663345559c94`
and image SHA256 `355e6f2554ae28c810b6139453d66f2ce5aa1e071982c230355d92cddef9c8d0`.
These differ from the pinned IR and image, so the rebuild cannot be used for
the canonical matching-image retry. Its build inputs and hashes are in
`results/p-kop-opcodes/q-canonical-restore-inputs.txt`; raw build output is
`results/p-kop-opcodes/q-canonical-restore-build.log`. The earlier four-vCPU
ordinary result and the last completed combined result above stand unchanged.

<a id="status-closure-hub-triage-2026-10-04"></a>
## Closure hub triage (2026-10-04)

The full-featured canonical preflight in
`results/m2-canonical-fullfeatures-20261003/` attributes the first
`unmapped_x86_operation` stop to `switch_mm_irqs_off` for **112** executed
roots (one is the hub itself), `flush_tlb_kernel_range` for **33** (none is
the hub), and `flush_tlb_mm_range` for **29** (one is the hub). The two flush
sets are disjoint, giving **62** roots, and the three hub groups total **174**
distinct roots. `handle_mm_fault` accounts for **9** more roots (one self);
`arch_set_user_pkey_access` accounts for **5** (none self). These are first
reason counts, not guaranteed admission gains if one opcode is fixed.

Decoding `whole-forms.tsv` for the hub bodies shows `mov $0,%cr3` in
`switch_mm_irqs_off` (LLVM MC `MOV64cr`, concrete CR3 encoding `0f22d8`).
The flush bodies contain the raw bytes `0f01fe` and `0f01ff`, which LLVM MC
identifies as `INVLPGB64` and `TLBSYNC`; they also have per-CPU asm, `rsp`
intrinsics, and alternatives. `handle_mm_fault` contains `RDPKRUr` in its
own body, while `arch_set_user_pkey_access` contains `RDPKRUr` and `WRPKRUr`.
The candidate table now records these concrete encodings,
CR4 write, and `INVPCID64` as unready. The generated live descriptor header
is byte-identical to the preceding one. **This landing unblocks zero roots.**

The stock verifier currently has no proof that an arbitrary scalar is a
valid CR3/CR4 value or that a BPF program may persistently switch address
spaces. A typed scalar kfunc alone would not establish that property.
`INVLPGB`, `TLBSYNC`, `INVPCID`, and PKRU instructions also lack host CPU
feature flags in `/proc/cpuinfo`, so this four-vCPU KVM host cannot execute
those native instructions. No descriptor was promoted without a checked
proof and native four-vCPU execution. The earlier `INVLPG` descriptor used
a verifier-visible pointer operand; it does not model the encoded `INVLPGB`
operation. Its scalar-address ABI revision is recorded below.

<a id="status-matched-clisti-in-the-tlb-flush-closure"></a>
## Matched CLI/STI in the TLB flush closure

`flush_tlb_mm_range` contains a local IRQ disable/enable region. The new
MC-bound `STI` recipe is restricted to a matched `CLI`/`STI` region where
source control flow establishes IF was initially enabled. Its proof uses
the stock verifier's `bpf_local_irq_restore` token; its generated native
sequence is `fb b8 00 00 00 00` (`sti; movl $0,%eax`). The entry condition
is required because the proof service restores the saved IF, whereas `sti`
enables it unconditionally.

The real four-vCPU KVM image SHA256 was
`8eb2e6259615808d3ae8c0f9b5f738a5bbce3e3a0eb8e62713dd90293b71af90`.
Both TC and sleepable syscall probes loaded under the stock verifier; each
JIT contained one bound `CLI` and one bound `STI` sequence. Sixteen paired
executions on each of four vCPUs preserved the observed IF. The verifier
rejected both an unmatched save (`BPF_EXIT instruction ... inside
bpf_local_irq_save-ed region`) and a restore without a token (`expected an
initialized irq flag as arg#0`). Raw guest and verifier output is in
`results/p-kop-opcodes/sti-kvm/guest.log`, with build logs and image hash
beside it. This is bounded execution evidence, not a general proof about
all IRQ contexts.

This descriptor alone unblocks **0** of the 29 roots whose first reason is
`flush_tlb_mm_range`: P has not yet bound the source pair, and the same
closure contains other asm and intrinsic stops. The exact canonical linked
IR at the path pinned by `canonical.json` is still missing; the matching
image remains cached. The attempted canonical preflight stopped with
`canonical input unavailable` in
`results/p-kop-opcodes/sti-kvm/canonical-preflight.log`; the 999-function
rerun could not execute for this batch. The last completed 260/101
BPF/admission result remains the comparison point. No composed BusyBox gain
was measured; composed execution was not rerun.

<a id="status-invlpg-scalar-address-abi-in-the-tlb-flush-closure"></a>
## INVLPG scalar-address ABI in the TLB flush closure

The source `INVLPG` form takes an `i64` linear address. Its MC-bound opcode
recipe now takes `u64(u64)` rather than a byte pointer; the instruction
invalidates an address without loading the addressed byte. The generated
native bytes remain `0f 01 3f 31 c0` (`invlpg (%rdi); xor %eax,%eax`). The
stock verifier accepted a map-loaded scalar as the KOperation argument and
the JIT contained exactly one bound sequence. In real four-vCPU KVM, the
probe ran 16 times for each of three addresses on every vCPU, including a
noncanonical address; all 192 calls returned successfully. The image SHA256
was `8635d109391693028eb782a5b6060acb84a96b1c049f73004c4d4b3b3f3d58e4`.
Raw verifier output, guest output, and build logs are under
`results/p-kop-opcodes/invlpg-address-kvm/`. This bounded probe does not
observe TLB residency or prove behavior for every address.

The ABI change alone unblocks **0** roots in the current compiler pipeline:
Lane P has not bound the scalar source form to this recipe, and the
`switch_mm_irqs_off` / TLB-flush hub bodies still contain other unready
machine instructions. The 112 and 62 previous-cohort root counts are
upper bounds for those hubs, not gains from this batch.

The new 1,031-function canonical matching-image set was rerun at
`fff43dcd` with the standard feature snapshot and lowering table. Three
four-vCPU KVM batches admitted 95 ordinary programs; the defined 84-case
BTF retry admitted six more. **265/1,031 compiled and 101/1,031 passed the
stock verifier**, unchanged from the `b691a797` baseline, with zero
function-level codegen, admission, or first-failure changes. Target-hub
preflight membership also stayed identical: `switch_mm_irqs_off` 1,
`flush_tlb_kernel_range` 39, `flush_tlb_mm_range` 47,
`handle_mm_fault` 13, and `arch_set_user_pkey_access` 10 roots (membership
counts can overlap). Raw output is under
`results/q-invlpg-scalar-canonical-20261004/standard/`, with the exact
function comparison in
`results/p-kop-opcodes/invlpg-address-kvm/canonical-compare.txt`.
This matching image predates the new INVLPG ABI and does not exercise the
new descriptor. No new composed BusyBox function was measured.

<a id="status-current-cohort-hub-priority-after-the-native-callee-cut"></a>
## Current-cohort hub priority after the native-callee cut

The old 112/33/29 closure-hub ranking is historical. On the 1,031-function
matching-image cohort, the standard closure preflight includes the named
hub functions in 1/39/47 roots respectively. With U's per-function
native-callee cut (`results/u-closure-20261004/canonical-cut/`), only
`switch_mm_irqs_off` and `flush_tlb_mm_range` remain as one executed root
each; `flush_tlb_kernel_range` is not itself an executed root. Likewise,
`handle_mm_fault` remains one executed root and
`arch_set_user_pkey_access` zero. The exact comparison is in
`results/p-kop-opcodes/hub-cut-audit-20261004/summary.tsv`. These are
preflight memberships, not verifier admissions or composed execution.

The current-image body audit finds two CR3 writes in
`switch_mm_irqs_off`; two `INVLPGB` and two `TLBSYNC` sites in
`flush_tlb_kernel_range`; three `INVLPGB` and two `TLBSYNC` sites in
`flush_tlb_mm_range`; and one `RDPKRU` plus two selected-alternative
`STAC`/`CLAC` sites each in `handle_mm_fault`. PKRU read/write sites also
occur in `arch_set_user_pkey_access`. The MC candidate manifest binds each
encoding but keeps these descriptors unready. CR3 write needs a
verifier-checkable valid address-space value; `STAC`/`CLAC` need a proof
that AC is restored on every exit. A typed scalar effect alone proves
neither property. This host lacks INVLPGB, INVPCID, PKU and OSPKE support,
so its four-vCPU KVM cannot execute the remaining TLB and PKRU opcodes.
Raw body counts and host feature audit are beside `summary.tsv`.

No new native recipe landed in this audit. **The measured result remains
265/1,031 BPF and 101/1,031 stock-verifier admitted, with zero newly
unblocked roots and no newly composed BusyBox function.**

<a id="status-source-byte-mc-decoding-for-the-tlb-hub-forms"></a>
## Source-byte MC decoding for the TLB hub forms

The generator now decodes the literal source bytes `0f01fe` and `0f01ff`
through LLVM MC as `INVLPGB64` and `TLBSYNC`, and requires their bytes and
identity to match the bound ABI assembly. It rejects an encoding with extra
instructions. The generated live descriptor header is byte-identical to the
previous one; both candidates remain `semantic_proof_needed`. The nine
generator tests pass. The generated manifest and candidate rows are in
`results/p-kop-opcodes/source-byte-mc-20261004/`.

The unchanged ready-opcode suite was rerun in real four-vCPU KVM using the
previously built image from kernel `f132971fa` (SHA256
`8635d109391693028eb782a5b6060acb84a96b1c049f73004c4d4b3b3f3d58e4`).
The stock verifier admitted the scalar-address INVLPG probe, its JIT
contained one bound native sequence, and all 192 executions passed; the
other ready-opcode checks in the suite also passed. Raw output is under
`results/p-kop-opcodes/source-byte-mc-kvm-20261004/`. The runner's
`kernel-head.txt` records the checkout at run time; `image-build-commit.txt`
identifies the tested image. Neither unready TLB opcode executed in this
run. No new canonical rerun is due until one of them becomes an executable
recipe. **This generator landing unblocks zero roots; the last measured
canonical result stays 265/1,031 compiled and 101/1,031 admitted, with no
new composed BusyBox function.**

<a id="status-literal-source-byte-binding-check"></a>
## Literal source-byte binding check

The generator now parses literal `.byte` directives and requires their bytes
to equal the declared source encoding before binding an MC instruction. A
mislabeled TLB source form fails generation. Nine generator tests pass; the
candidate table and generated live header are byte-identical to the prior
source-byte round. Raw output is in
`results/p-kop-opcodes/literal-byte-check-20261004/`.

A proposed standalone `CLAC` descriptor was withdrawn before landing:
the stock verifier has no AC-state scope and cannot establish that the
caller’s AC state is preserved. `STAC` and `CLAC` remain unready. No kernel
descriptor or compiler lowering changed, so no new opcode batch or canonical
execution was run. **This binding check unblocks zero roots; the last measured
canonical result remains 265/1,031 compiled, 101/1,031 stock-verifier
admitted, and zero newly composed functions.**

<a id="status-mc-binding-manifest-for-the-instruction-lifter"></a>
## MC binding manifest for the instruction lifter

`opcode-manifest.tsv` now carries each ready recipe's source requirement and
reviewed host guard alongside its MC opcode, ABI encoding and kfunc signature.
Lane P can require a matched IRQ region for `CLI`, an initial-IF proof for
`STI`, and a preserved scalar address for `INVLPG` when it binds MC operands.
The nine generator tests pass. The generated live header and candidate table
are byte-identical to the preceding round; the additive manifest is under
`results/p-kop-opcodes/manifest-binding-20261004/`.

This changes binding metadata only. No executable recipe, kernel image, or
compiler lowering landed, so no new KVM opcode batch or canonical rerun was
performed. **The measured movement is zero roots unblocked and zero newly
composed functions; the last canonical result remains 265/1,031 BPF compiled
and 101/1,031 stock-verifier admitted.**

<a id="status-feature-selected-tlb-preflight-diagnostic"></a>
## Feature-selected TLB preflight diagnostic

The pinned four-vCPU guest feature vector has `X86_FEATURE_INVLPGB` bit 419
clear. In the matching linked IR, `flush_tlb_kernel_range` reaches its
`INVLPGB64` and `TLBSYNC` sites only through a `cpu_feature_enabled()`
alternative. U's existing section pass plus `simplifycfg,adce` removes those
sites on the pinned feature vector. P inventory now preserves the
`u.original.asm` lookup key after selection, matching P lower's existing
behavior; a focused inventory test passes.

Paired host preflights used the same 20,895-function graph and machine
lowering table. Feature selection reduced directly unmapped functions from
1,130 to 1,103 and blocked closures from 12,590 to 12,578. Among the 1,031
canonical roots, blocked roots changed from 737 to 736: `choose_new_asid` was
the only newly clear root, with none newly blocked. The first-reason TLB hub
counts changed from `flush_tlb_kernel_range` 1 to 0 and
`flush_tlb_mm_range` 18 to 19 as other blockers became first. This is a
preflight diagnostic, not a compiler result. Raw forms, paired preflights and
root delta are in `results/p-kop-opcodes/feature-selected-preflight-20261004/`.

The normal one-function compiler run with preflight disabled then stopped
`choose_new_asid` at `unmapped_inline_asm` (`percpu_access:
typed_pointer_proof_needed`); it produced no BPF object and did not reach
the verifier or KVM execution. Raw output is in
`results/p-kop-opcodes/feature-selected-single-20261004/`. No KOperation
descriptor landed, and the standard driver still preflights the unselected
whole IR. **Measured BPF/admission/composed gain from this change is zero.**
The comparable standard-closure result remains 265/1,031 compiled and
101/1,031 stock-verifier admitted; the separately recorded selected-provider
cut is 867/1,031 compiled and 166/1,031 admitted.

<a id="status-selected-hub-opcode-audit"></a>
## Selected hub opcode audit

Using the pinned four-vCPU guest feature vector, the section pass followed by
`simplifycfg,adce` removes all four `INVLPGB64`/`TLBSYNC` calls from
`flush_tlb_kernel_range` and all five from `flush_tlb_mm_range`. It also
removes the one `RDPKRUr` call from `handle_mm_fault` and all three PKRU calls
from `arch_set_user_pkey_access`. The two CR3 writes in
`switch_mm_irqs_off` and the two `STAC` plus two `CLAC` calls in
`handle_mm_fault` remain. Raw selected IR and before/after counts are in
`results/p-kop-opcodes/selected-hub-opcodes-20261004/`; the kernel-range
selected IR is in the earlier feature-selected preflight result.

The selected `flush_tlb_mm_range` body still has eight asm sites, including
per-CPU access, `LOCK XADD`, and `RSP` continuation forms. Its 19 current
first-reason roots therefore do not represent live `INVLPGB`/`TLBSYNC`
opportunities on this guest. The current per-function native-callee cut
contains one executed `switch_mm_irqs_off` root, no executed kernel-range
root, one executed mm-range root, and one executed `handle_mm_fault` root.
The remaining CR3 write needs a verifier-checkable address-space authority;
the AC-state pair needs a verifier-checkable balanced scope. Neither has a
reviewed proof, so no new executable recipe or KVM opcode batch landed.
**Measured movement this run: zero newly BPF compiled, stock-verifier
admitted, or composed BusyBox functions.** The last comparable standard
closure remains 265/1,031 compiled and 101/1,031 admitted; the separate
selected-provider cut remains 867/1,031 compiled and 166/1,031 admitted.

<a id="status-ac-scope-proof-feasibility-2026-10-04"></a>
## AC-scope proof feasibility (2026-10-04)

A prototype represented `STAC` as an opaque `KF_ACQUIRE` reference and `CLAC`
as its `KF_RELEASE`, with separate LLVM MC-bound native bytes. The generator
checks, probe build, and kernel build passed. The real four-vCPU KVM guest
rejected the positive non-sleepable syscall BPF probe before checking the
KOperation proof: `Syscall programs can only be sleepable`. The raw guest log
and checkout status are in `results/p-kop-opcodes/ac-scope-kvm-20261004/`.
Stock reference tracking requires release on all paths, but does not itself
exclude sleep within the AC scope. Since the canonical compiler emits syscall
programs, this prototype cannot establish the required execution-context
property for `handle_mm_fault`. Its generator and kernel edits were reverted;
no `STAC`/`CLAC` descriptor landed, and no native AC instruction was executed
in that guest. No canonical rerun was warranted. **Measured movement: zero
roots unblocked, zero additional BPF compilations, verifier admissions, or
composed BusyBox functions.** The standard closure remains 265/1,031 compiled
and 101/1,031 admitted; the independently updated selected-provider cut is
867/1,031 compiled and 167/1,031 admitted.

<a id="status-ac-scope-with-stock-preemption-tracking-2026-10-04"></a>
## AC scope with stock preemption tracking (2026-10-04)

The stock verifier tracks `bpf_preempt_disable` / `bpf_preempt_enable` calls
and rejects sleep in that region, but that balance is independent of AC. A
proposed `STAC` proof that calls `bpf_preempt_disable` can be balanced by an
ordinary `bpf_preempt_enable` call before the matching `CLAC` opcode. The
verifier would then regard the program as preemptible while AC is set. Adding
an opaque `KF_ACQUIRE` token only checks a separate release and does not
couple it to the preemption state. This follows directly from the two
independent state updates in the pinned stock verifier's
`kernel/kernel/bpf/verifier.c`; no descriptor was registered or native AC
instruction executed for this diagnostic. The interface note now makes this
failure mode explicit for P. `STAC` and `CLAC` remain unready.

The latest completed matching-image measurement in
`experiments/m2-busybox-set/STATUS.md` is 265/1,031 BPF compiled and
101/1,031 stock-verifier admitted for the standard closure, or 868/1,031
compiled and 196/1,031 admitted for the separate combined cut selection.
The latest composed run observed 25 substituted providers, 21 exercised.
**Movement attributable to this lane step: zero roots unblocked, zero new
compiled, admitted, or composed BusyBox functions.** No executable opcode
batch landed, so there was no new four-vCPU KVM or canonical rerun.

<a id="status-mc-bound-scalar-invlpg-lowering-2026-10-04"></a>
## MC-bound scalar INVLPG lowering (2026-10-04)

Compiler commit `e0d36628` binds a single LLVM MC `INVLPG` instruction
whose memory operand is exactly the source `i64` base address to the reviewed
scalar-address KOperation. It rejects displacement, segment, index and other
opcode forms. Image ID discovery now checks that both the descriptor and its
stock-verifier proof service have the `u64(u64)` BTF signature. The pinned
canonical image has the older pointer proof ABI, so its generated ID table
omits `invlpg`; the current development image supplies ID 61504. Raw ID
tables, positive/negative MC fixtures, and emitted BPF object are in
`results/p-kop-opcodes/invlpg-binding-20261004/`.

On the current image (SHA256
`ede72757d21621a5537a2f1d833591ce9ff628a6dab70b1b4a712fccb8a64a8f`),
the source-lifted program passed the stock verifier in a real four-vCPU KVM
guest. Its JIT contained one bound `0f013f31c0` INVLPG sequence, and 16
executions on each vCPU returned zero. Raw log:
`results/p-kop-opcodes/invlpg-binding-20261004/kvm-current/guest.log`.
The initial attempt with the pinned canonical image was rejected with
`R1 type=scalar expected=fp`; its raw log is beside the successful run. This
observed ABI mismatch motivated the image-signature guard. Neither run
measures TLB residency.

The 1,031-function canonical matching-image set was rerun at `e0d36628`;
raw output is `results/q-kop-invlpg-canonical-20261004/`. Its generated
canonical-image ID table omits INVLPG, and `flush_tlb_one_user` remains an
`unmapped_x86_operation` stop. This rerun produced 114 BPF objects and 43
stock-verifier admissions in two four-vCPU guests. Its generated lowering
table SHA256 is `9e3f19b459d370648d65713d8eeb86032c77a4f16182a141bccae9988309b153`,
versus `4562619ed20f99f7343d414f82cae975b808cfe8306bf6483db115781b77c23f`
for the published standard closure; the pass revision and driver flags also
differ. Thus 114/43 is a fresh full-cohort diagnostic, not a paired regression
against 265/101. **Attributable movement from this opcode landing is zero
canonical roots unblocked, zero new BPF compilations or verifier admissions,
and zero new composed BusyBox functions.**

<a id="status-selected-tlb-root-versus-source-preflight-2026-10-04"></a>
## Selected TLB root versus source preflight (2026-10-04)

The current development image has the scalar-address INVLPG ABI (SHA256
`ede72757d21621a5537a2f1d833591ce9ff628a6dab70b1b4a712fccb8a64a8f`)
and reports `X86_FEATURE_INVPCID=0` in a four-vCPU KVM guest. On that image,
the source-level preflight stops `flush_tlb_one_user` at
`unmapped_x86_operation` before section selection: 0/1 BPF compiled.
Its source inventory includes INVLPG, an alternative section, two per-CPU
reads, and INVPCID. Raw inputs and outputs are under
`results/p-kop-opcodes/invlpg-current-root-20261004/`.

With the same pinned IR, image, features, ID table, source table, and compiler
revision `e0d36628`, omitting source preflight yields 1/1 BPF compiled.
The selected body calls the MC-bound INVLPG KOperation. The first four-vCPU
guest stops at libbpf open because dead closure data retains the unresolved
`init_top_pgt` external BTF symbol; its raw log is in `no-preflight/guests/0/`.
The existing `--entry-inline-target --prune-dead-entry` retry removes that
unused data. Its four-vCPU guest then admits 1/1 on the stock verifier, with
`call bpf_ebpfos_x86_invlpg#61525` in the verifier log and `PROGRAM
f_probe_entry PASS`. Raw output is in `pruned/guests/0/guest.log`. This is
load admission for a synthetic entry, not source-root execution or composed
BusyBox substitution; the separate source-lifted INVLPG fixture above is the
four-vCPU native-execution evidence.

The source preflight must classify selected IR after section conventions, or
it will keep reporting this root as blocked even when the active body compiles.
The pinned canonical image still has the older INVLPG proof ABI, so this
development-image trial changes **zero canonical roots**, adds **zero**
canonical BPF compilations, verifier admissions, or composed functions. In
the one-root development-image diagnostic, removing the premature preflight
and applying existing dead-entry cleanup changes 0/1 to 1/1 compiled and
admitted; no new opcode descriptor landed in this step.

<a id="status-balanced-pushf64pop64r-source-binding-2026-10-04"></a>
## Balanced PUSHF64/POP64r source binding (2026-10-04)

Compiler commit `a501c028` recognizes an exactly balanced LLVM MC
`PUSHF64` then `POP64r` sequence into the bound output register and emits
the existing nullary RFLAGS-read KOperation. It accepts the hub's
`# __raw_save_flags; pushf; pop $0` source form by opcode and operands, not
by template text. A third `nop` instruction and an image without the
descriptor ID remain unmapped in the focused test. Image ID discovery checks
that both the descriptor and its proof service have the `u64()` BTF
signature; the pinned canonical image supplies ID 29738 and the development
image supplies ID 61509. The standalone `pushf` stack effect remains unready.

The source-lifted three-instruction BPF program passed the stock verifier in
the development image's real four-vCPU KVM guest (image SHA256
`ede72757d21621a5537a2f1d833591ce9ff628a6dab70b1b4a712fccb8a64a8f`).
The JIT contained one bound `pushfq; popq %rax` sequence, and 16 return-value
checks passed on each of four vCPUs. Raw verifier, JIT and execution output:
`results/p-kop-opcodes/pushf-binding-20261004/kvm-current/guest.log`.
The pinned canonical image admitted the same image-bound program and emitted
one native sequence, but `BPF_PROG_TEST_RUN` for its syscall program returned
`ENOTSUPP` (errno 524); its raw failed execution probe is retained in
`kvm-canonical/guest.log`. Native execution is claimed only for the
development-image guest.

The complete ordinary 1,031-root canonical matching-image rerun at
`a501c028` produced **265 BPF objects and 95 stock-verifier admissions**
in three four-vCPU KVM batches, equal to the published ordinary standard
phase. Raw output: `results/q-kop-pushf-canonical-20261004/standard/`.
Source preflight still runs before MC lowering and marks 737 roots blocked;
this ordinary run therefore cannot observe the new balanced-pair binding
for those roots. The previous six dead-entry retries were not repeated, so
the published completed standard total of 101 admissions is not a fresh
result from this rerun.

For a focused per-function native-callee cut without premature preflight,
38 canonical roots whose own bodies contain that balanced pair were compiled
under the same pinned IR, image and features. Five emitted BPF objects and
four passed stock-verifier load in one four-vCPU guest. The immediate parent
`8db4ee88` failed to compile `kernel_fpu_end`; `a501c028` compiled it and
its object contains the canonical PUSHF64 ID. The newly compiled root then
failed verifier load at `R0 cannot write into rdonly_mem` on a per-CPU bool
store, independent of the flags read. The other four passing objects were
already codegen passes at an older pre-binding revision. Raw paired output:
`results/p-kop-opcodes/pushf-binding-20261004/cut-parent-one/`,
`cut-new/` and its `guests/0/guest.log`.

`switch_mm_irqs_off` still fails codegen on other inline assembly, including
per-CPU forms and a CR3 write with no verifier-checked page-table authority.
The selected INVLPGB/TLBSYNC and PKRU operations remain absent on this CPU;
STAC/CLAC remain unready for lack of a stock-verifier AC scope. **Measured
movement attributable to this landing: one additional BPF-compiled root in
the focused canonical cut, zero additional stock-verifier admissions, zero
additional composed BusyBox functions, and zero first-reason hub roots
unblocked in the ordinary standard closure.**

<a id="status-image-bound-opcode-preflight-2026-10-04"></a>
## Image-bound opcode preflight (2026-10-04)

The compiler's inventory and lowering now share the same LLVM MC predicate
for balanced `PUSHF64`/`POP64r` and scalar-address `INVLPG`. Inventory writes
an indexed ready sidecar only when the matching image supplies the descriptor
BTF ID. Preflight skips that individual callsite, leaving any duplicate
unbound form blocked. The fixture checks the positive forms, extra-instruction
rejection, missing IDs, and duplicate-row isolation. The opcode bytes and L1
descriptors did not change. This code landed in parent commit `d3a743d9`.

On the pinned canonical image (SHA256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`),
387 balanced flag-read callsites have an image-bound ready record. The image
lacks the current scalar-address INVLPG descriptor, so none of its sites is
marked ready. With the identical graph, machine table, and 1,031 executed
roots, direct unmapped functions fell from 1,112 to 999 and blocked closures
from 12,586 to 12,583. Canonical roots blocked at preflight remained 737;
the first-reason `switch_mm_irqs_off` and TLB hub counts did not move.

The complete matching-image standard-closure rerun at `d3a743d9` compiled
265/1,031 BPF objects and admitted 95 in three real four-vCPU KVM guest
batches. The 84-case dead-entry BTF retry compiled 84 and admitted six more,
giving 101/1,031 stock-verifier admissions after merging. These equal the
previous standard-closure totals. Raw compiler, verifier, boot, input hashes,
ready sidecar, and coverage output are in
`results/q-kop-ready-canonical-20261004/standard/`; the console summary is
`results/q-kop-ready-canonical-20261004/run.log`. The rerun did not measure
composed BusyBox execution. **Measured movement: zero newly compiled roots,
zero newly verifier-admitted roots, and zero newly unblocked canonical roots.
No new composed execution was demonstrated.**

<a id="status-rdseed64-value-and-carry-flag-batch-2026-10-04"></a>
## RDSEED64 value and carry-flag batch (2026-10-04)

The older full-features preflight ranked `extract_entropy` at 17 first-reason
roots. Its source has one `rdseed $1` call returning `{ i8, i64 }`. The new
`RDSEED64` recipe binds LLVM MC `RDSEED64r` (`480fc7f8`) and `SETCCm`
(`0f9207`) to a typed `u64(u8 *success)` proof call. The stock verifier checks
that the success byte is writable; the native instruction returns its value
in RAX and stores CF through the same pointer. P matches the decoded opcode
and RAX destination, reconstructs the source pair, and leaves an extra `nop`
form unmapped. `X86_FEATURE_RDSEED` guards native emission. Kernel commit
`1d059800e` and parent commit `eaeef4d0` contain the descriptor and binder;
`fad45aed` makes the binding fixture's BPF entry scalar.

Image SHA256 is
`168e7243bcf68f7aac4be060c4f3f0a7f2c24416e947aedbb9b40d6d9b6c8cdf`.
Its real four-vCPU KVM guest admitted the positive program through the stock
verifier, found the bound native sequence once in the JIT, and completed 16
runs on each CPU (64 successful RDSEED outcomes observed). A byte output at
offset 16 of a 16-byte map value was rejected as `invalid access to map
value, value_size=16 off=16 size=1`. Raw positive and negative verifier logs,
guest boot, image, hashes, compiler and shared-checkout status are under
`results/p-kop-opcodes/rdseed64-kvm-20261004/committed/` and its parent
directory. The source-lifted positive fixture also compiled to a BPF object
with the image's descriptor ID 61513; that object was not separately loaded
in KVM. These checks bound observed execution and pointer safety, not the
distribution of random output values.

The complete pinned matching-image 1,031-root standard-closure rerun at
`eaeef4d0` produced 267 BPF objects and 95 ordinary stock-verifier
admissions in three four-vCPU guest batches. The 84-case dead-entry retry
admitted six more, giving 101/1,031 total. The prior comparable run had
265/101. The two additional codegen passes were `free_to_pcs` and
`alloc_from_pcs`, both previously stopped at per-CPU asm; neither uses
RDSEED or gained verifier admission. The pinned canonical image lacks the
RDSEED descriptor ID. Preflight still blocks 737 roots, including the same
first-reason `switch_mm_irqs_off` and TLB counts; its current
`extract_entropy` first-reason count is one, and other forms keep that root
blocked even in a counterfactual inventory with the new ID. Raw coverage,
preflight, guest logs and input hashes are in
`results/q-kop-rdseed-canonical-20261004/standard/` with the console summary
in `results/q-kop-rdseed-canonical-20261004/run.log`. Composed BusyBox
execution was not rerun. **Attributable movement from RDSEED: zero canonical
roots unblocked, zero additional BPF objects or verifier admissions, and no
new composed execution demonstrated.**

<a id="status-current-hub-priority-refresh-2026-10-04"></a>
## Current hub priority refresh (2026-10-04)

The latest complete pinned standard-closure preflight and its 1,031-root
coverage have first-reason counts of `switch_mm_irqs_off` **1**,
`flush_tlb_kernel_range` **1**, `flush_tlb_mm_range` **18**,
`handle_mm_fault` **3**, and `arch_set_user_pkey_access` **3**. Only the
switch, mm-range and fault hubs are themselves executed roots. The exact
counted rows are in
`results/p-kop-opcodes/hub-priority-refresh-20261004/first-reasons.tsv`;
the earlier 112/33/29 ranking belongs to the older whole-closure cohort.

After guest-feature selection, both flush bodies have no live INVLPGB or
TLBSYNC instruction, and the pkey function is `ret i32 -22` with no live
PKRU instruction. The switch body still computes two CR3 values from
`mm->pgd` and writes them. A scalar-argument proof would admit arbitrary
page-table values, so it cannot authorize that native write. The fault body
still has two STAC/CLAC pairs; the stock verifier does not couple AC state
to its IRQ, preemption, or reference tracking. No new descriptor was
registered or machine instruction executed in this audit. The unchanged
generator passes all nine tests. **Movement attributable to this audit:
zero roots unblocked, zero additional BPF compilations, verifier admissions,
or composed BusyBox functions.** The last comparable standard-closure run
remains 267/1,031 compiled and 101/1,031 admitted; no new KVM batch or
canonical rerun was due because no executable recipe landed.

<a id="status-pinned-image-invlpg-service-abi-check-2026-10-04"></a>
## Pinned-image INVLPG service ABI check (2026-10-04)

The pinned matching image contains both the INVLPG descriptor (BTF ID
29733) and its direct effect service (BTF ID 29754), but **both** have
`u64(u8 *)` BTF signatures. The source `flush_tlb_one_user` instruction
has an `i64` linear-address operand. The image's service therefore cannot
serve as a scalar-address compatibility path; a scalar-to-pointer cast
would not supply verifier-checked pointer provenance. The image-bound
`u64(u64)` descriptor check remains correct. Raw queries are in
`results/p-kop-opcodes/invlpg-service-compat-20261004/btf-abi.txt`.
No recipe or lowering changed, so there was no new four-vCPU opcode batch
or canonical rerun. **Movement: zero roots unblocked, zero additional BPF
compilations, verifier admissions, or composed BusyBox functions.**

<a id="status-hub-ordering-under-the-per-function-cut-2026-10-04"></a>
## Hub ordering under the per-function cut (2026-10-04)

The pinned-image cut diagnostic in
`results/p-asm-lifter-20261004/xchg/canonical-cut/coverage.tsv` uses
`cut_native_callees=true` and records its base driver revision as
`b691a797`. It reports `switch_mm_irqs_off`, `flush_tlb_one_user`, and
`flush_tlb_mm_range` as `unmapped_inline_asm`, each with
`percpu_access:typed_pointer_proof_needed` among the remaining forms.
`handle_mm_fault` first reports `backend_select`, with atomic and per-CPU
forms still present. This is a cut-mode diagnostic from P's run, not a new
Q compilation or verifier result. A new CR3, TLB or AC descriptor by itself
would clear none of these four first failures in that run. The old
112/33/29 whole-closure counts are therefore upper bounds, not expected
gains from the next system-opcode landing. **Movement attributable to this
lane run: zero roots unblocked, zero additional BPF compilations, verifier
admissions, or composed BusyBox functions.**

<a id="status-selected-opcode-root-upper-bound-2026-10-04"></a>
## Selected-opcode root upper bound (2026-10-04)

`rank_selected.py` joins the pinned 1,031-root coverage and ordinary
preflight to the guest-feature-selected MC opcode census. It counts each
root once per first-reason function, so multiple opcodes in one body do not
inflate the aggregate. This initial census included CR3 writes in
`switch_mm_irqs_off` and STAC/CLAC in `handle_mm_fault`, but omitted the
selected CLI/STI pair in `flush_tlb_mm_range` and the PUSHF/POP flags save
in `switch_mm_irqs_off`. Its four-root bound is superseded by the expanded
census below. The initial ranked table is
`results/p-kop-opcodes/selected-hub-opcodes-20261004/ranked-current.tsv`.
This is a reproducible ranking, not a new compilation or admission. No
executable recipe landed and no KVM batch was run. **Measured movement from
this change: zero roots unblocked, zero additional BPF compilations,
verifier admissions, or composed BusyBox functions.**

<a id="status-hub-audit-after-the-cr3-reload-landing-2026-10-04"></a>
## Hub audit after the CR3 reload landing (2026-10-04)

Rejoining the pinned matching-image 1,031-root rerun at
`results/q-kop-reload-cr3-canonical-fullfeatures-20261004/` with the
initial guest-selected opcode census gave four first-reason roots from
STAC/CLAC in `handle_mm_fault` and CR3 writes in `switch_mm_irqs_off`.
That incomplete result is superseded below. The selected INVLPGB, TLBSYNC
and PKRU site counts remain zero, even though ordinary preflight still
names the TLB and pkey functions. The initial refreshed table is
`results/p-kop-opcodes/selected-hub-opcodes-20261004/ranked-after-cr3.tsv`.

The two selected CR3 operands in `switch_mm_irqs_off` are physical addresses
computed from `mm->pgd`, with the CR3 no-flush bit added on one path. They
are neither the current CR3 nor values whose page-table authority the stock
verifier can prove from an unrestricted scalar. The two `mov $0,%cr4` sites in
`native_write_cr4` use the function's input and a modified value, respectively;
neither is a read of current CR4 followed by an unchanged write. The existing
nullary CR3 reload proof therefore cannot be extended to these writes. The
extracted CR4 body is at
`results/p-kop-opcodes/selected-hub-opcodes-20261004/native-write-cr4-body.ll`.
STAC/CLAC sites still lack verifier-coupled AC lifetime tracking. In the
per-function-cut diagnostic, these named roots also have independent per-CPU
or backend-select blockers, so a single system-opcode recipe would not yet
produce a compiled root.

No executable recipe was added in this audit. The last complete pinned
standard-closure run remains **269/1,031 compiled and 95/1,031 admitted**;
its preceding comparable run was 268/94, with neither difference attributable
to the CR3 reload recipe. There is no new four-vCPU opcode batch or canonical
rerun in this audit, and no new composed execution claim. **Movement
attributable to this audit: zero roots unblocked, zero additional BPF
compilations or verifier admissions, and zero additional composed functions.**

<a id="status-expanded-guest-selected-system-opcode-census-2026-10-04"></a>
## Expanded guest-selected system-opcode census (2026-10-04)

The previous census missed three live sites. The pinned source IR and
guest-selected IR each contain one `PUSHF64` followed by `POP64r` in
`switch_mm_irqs_off`, and one `CLI` and one `STI` around the
`flush_tlb_func` call in `flush_tlb_mm_range`. The corrected input and
rankings are in
`results/p-kop-opcodes/selected-hub-opcodes-20261004/selected-opcodes-expanded.tsv`,
`ranked-expanded-closure.tsv`, and `ranked-expanded-cut.tsv`. In the latest
complete pinned standard-closure preflight, these live opcodes occur in
three first-reason functions covering **22 distinct roots**: 18 through
`flush_tlb_mm_range`, three through `handle_mm_fault`, and one through
`switch_mm_irqs_off`. Under the per-function cut they account for three
executed roots. These are opportunity bounds; each function has other
unmapped forms.

The existing PUSHF recipe has a source binder and four-vCPU KVM evidence.
The pinned image's descriptor availability is audited in the next section.
The CLI/STI source region has no verifier-visible proof that IF was enabled
at entry. Its unconditional STI differs from restoring an IRQ-save token
if IF was initially clear. The current CLI/STI KOperation pair therefore
cannot be bound to that source region without changing its semantics. No
executable recipe landed, so there was no new opcode KVM batch or canonical rerun.
**Measured movement from this correction: zero roots unblocked, zero
additional BPF compilations or stock-verifier admissions, and zero
additional composed functions.**

<a id="status-pinned-pushf-id-audit-and-focused-cut-rerun-2026-10-04"></a>
## Pinned PUSHF ID audit and focused cut rerun (2026-10-04)

The 1,031-function pinned image **does** contain a typed PUSHF descriptor
(BTF ID 29738) and its `u64()` proof service (ID 29757). The old static
`koperation-ids.tsv` saved with the image omits these optional IDs, but the
image-derived table used by the Q whole-closure rerun includes them. That
rerun already marked the balanced PUSHF/POP source in
`switch_mm_irqs_off` ready. The pinned BTF query results are in
`results/p-kop-opcodes/selected-hub-opcodes-20261004/pinned-descriptor-audit.tsv`.

A focused matching-image cut rerun used the committed `1e4cc0c1` driver and
compiler, the same linked IR, image, provider inputs and 33 executed roots
whose preceding cut first reported `opcode:pushf`. The only intended input
change was regenerating KOperation IDs from that image. Ready sidecar rows
rose from 0 to 419. Among these 33 roots, 17 had PUSHF as their first
unready source form before the refresh; afterward 16 first reach CLI and
one reaches LEA. All 33 still stop at `unmapped_x86_operation`, with
**0 BPF objects and 0 admissions before and after**. The raw inputs,
coverage, ready rows and per-root first-form comparison are at
`results/q-pushf-pinned-cut-20261004/`. No new BPF object was produced, so
there was no new guest opcode batch or composed BusyBox run. The earlier
four-vCPU PUSHF fixture remains the execution evidence for the recipe.
**Measured movement among the 33 targeted canonical roots: zero unblocked,
zero additional BPF compilations or stock-verifier admissions, and zero
additional composed functions.** The full 1,031-root cut was not rerun.

<a id="status-irq-descriptor-availability-and-next-cut-frontier-2026-10-04"></a>
## IRQ descriptor availability and next cut frontier (2026-10-04)

Image-ID discovery now checks the exact `void(unsigned long *)` BTF ABI for
the stock `bpf_local_irq_save`/`restore` token operations and for each
opcode descriptor. On the pinned matching image it reports `cli_save` 29727
and `popf64_restore` 29735, but no `sti_restore`. This changes only the ID
table generator; it does not bind a source instruction or install a new
descriptor. The script's pinned-image output is reproducible with
`tools/componentizer/plan/koperation_image_ids.sh`.

The preceding 33-root focused cut rerun advanced 16 roots from PUSHF to CLI.
Their source-body inventory is in
`results/q-pushf-pinned-cut-20261004/cli-followup.tsv`: none has POPF in
the same body, 14 have STI, and two have no same-body STI. The stock-verifier
IRQ token can therefore not be paired with the pinned image's POPF
descriptor for these 16 roots. The missing STI descriptor also prevents a
matching-image executable batch, and each CLI/STI source region still needs
a verifier-visible entry-IF proof before its restore semantics match.
No source operation was newly bound, no BPF object was produced, and no new
KVM run or canonical rerun was warranted for this availability change.
**Measured movement from this step: zero additional roots unblocked, BPF
compilations, stock-verifier admissions, or composed BusyBox functions.**

<a id="status-saved-if-guard-audit-for-the-next-cli-roots-2026-10-04"></a>
## Saved-IF guard audit for the next CLI roots (2026-10-04)

The pinned linked IR was extracted for all 16 next-CLI functions. Fourteen
have a `PUSHF64` result, a CLI, a mask of saved RFLAGS bit 9, and a later
STI. The two others have no same-body STI. The extracted IR and syntactic
counts are in `results/q-pushf-pinned-cut-20261004/irq-next-16.ll` and
`irq-guard-inventory.tsv`. `flush_tlb_mm_range`, the 18-root closure hub,
has CLI and unconditional STI but no saved-IF mask in its body. The mask
inventory identifies candidates; it does not establish CFG dominance or
the required relation between a mask and each STI.

For a guarded region, binding STI on the IF-set path alone would leave the
stock verifier's IRQ-save token live on the IF-clear path. A generic lowering
must provide a semantically valid token discharge on every exit and prove
the saved-IF guard before using STI. The pinned image also lacks the STI
descriptor. No opcode or compiler lowering landed from this audit, and no
new KVM or canonical batch ran. **Measured movement: zero additional roots
unblocked, BPF compilations, stock-verifier admissions, or composed
functions.**

<a id="status-conditional-irq-token-kvm-probe-2026-10-04"></a>
## Conditional IRQ-token KVM probe (2026-10-04)

The opcode probe now branches on a saved RFLAGS IF bit after the generated
CLI KOperation. Its IF-set path calls the generated STI KOperation; its
IF-clear path calls the generated POPF64 KOperation so the stock verifier
sees an IRQ-token restore on both exits. On development image SHA256
`0532036990cc5ea5a7d44723cca4c69ef486bb0a9d1fe16ef50d3bab9ea4c4cc`,
the stock verifier admitted this sleepable syscall program. Its JIT contains
each of the three bound native sequences once. A second program rereads
RFLAGS after CLI, taking the IF-clear POPF64 path while leaving both paths
unknown to the verifier. Each program checked its selected branch and final
IF value for 16 runs on each of four vCPUs. Replacing the IF-clear POPF64
call with ordinary moves produced a stock-verifier rejection:
`BPF_EXIT instruction in main prog cannot be used inside
bpf_local_irq_save-ed region`. Raw positive and negative verifier logs,
native-byte counts, vCPU rounds, image hash, and boot output are in
`results/p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`.

This probe proves the verifier's path accounting and bounded native
execution for both generated restore paths. The POPF64 path was exercised
after CLI cleared IF from an initially enabled state; entry with IF already
clear was not tested. Inserting POPF64 on that path into a source body still
needs a semantic equivalence proof. No source lowering or new descriptor
landed; the pinned canonical image still lacks STI. There was therefore no
new canonical rerun or composed BusyBox substitution. **Measured movement:
zero additional canonical roots unblocked, BPF compilations, stock-verifier
admissions, or composed functions.**

<a id="status-tlb-irq-entry-condition-check-2026-10-04"></a>
## TLB IRQ entry-condition check (2026-10-04)

The Linux source places `lockdep_assert_irqs_enabled()` immediately before
the local `CLI` / `flush_tlb_func` / `STI` region in
`flush_tlb_mm_range`. In the pinned canonical image,
`CONFIG_DEBUG_LOCK_ALLOC` is disabled. The extracted function body has one
CLI, one STI, and no lockdep call or saved-IF guard. The raw source, config,
IR, and preflight join are summarized in
`results/q-pushf-pinned-cut-20261004/flush-tlb-if-contract.txt`.
There are 47 first-reason roots in the 1,031-function preflight, including
18 BusyBox-executed roots. The source assertion is absent from the compiled
body, so it does not give the stock verifier a checked IF=1 precondition.
The paired CLI/STI recipe still cannot safely bind this hub. No opcode batch
landed and no new KVM or canonical run occurred. **Measured movement: zero
additional roots unblocked, BPF compilations, verifier admissions, or
composed BusyBox functions.**

<a id="status-irq-token-mutation-rejection-2026-10-04"></a>
## IRQ-token mutation rejection (2026-10-04)

A four-vCPU KVM probe tried the remaining straightforward proof for
unconditional STI: use generated CLI to save the stock verifier's IRQ token,
write IF=1 into its BPF stack slot, then call generated STI restore. The
stock verifier processed the store but rejected the restore with
`expected an initialized irq flag as arg#0`; the store had destroyed the
special token state. The unchanged positive guarded CLI/STI and CLI/POPF64
probes still loaded, emitted each bound opcode once, and passed 16 rounds
per vCPU. Raw output and the pinned image hash are in
`results/p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`.

This closes the simple token-edit path for matching unconditional STI when
entry IF is unknown. It does not establish that no other stock-verifier
proof exists. No source lowering or new descriptor landed, so the canonical
set was not rerun. **Measured movement: zero additional canonical roots
unblocked, BPF compilations, verifier admissions, or composed functions.**

<a id="status-kernel-range-tlb-fallback-cut-diagnostic-2026-10-04"></a>
## Kernel-range TLB fallback cut diagnostic (2026-10-04)

A one-root run of `flush_tlb_kernel_range` used the pinned 1,031-root
matching image and IR, its four-vCPU feature vector, image-derived KOperation
IDs, section conventions, and a native-callee cut. It deliberately omitted
source preflight to test the active fallback. Raw flags, compiler identity,
forms, and failure logs are in
`results/q-flush-kernel-selected-20261004/run/`. The result was **0/1 BPF
compiled**: coverage reports `percpu_access:typed_pointer_proof_needed`,
and Clang reports `couldn't allocate input reg for constraint '{ax}'`.
There was no BPF object to load or execute in KVM. This is a one-root
diagnostic, not a full canonical rerun; it does not establish that all TLB
alternatives were removed from the final IR. A new TLB KOperation alone
would not clear the observed first failure. **Measured movement: zero
additional canonical roots unblocked, BPF compilations, verifier admissions,
or composed functions.**

<a id="status-mm-range-tlb-fallback-cut-diagnostic-2026-10-04"></a>
## MM-range TLB fallback cut diagnostic (2026-10-04)

The sibling one-root `flush_tlb_mm_range` cut used the same pinned 1,031-root
image and IR, feature vector, image-derived IDs, section conventions, and
native-callee cut, again without source preflight. Raw inputs and failures are
in `results/q-flush-mm-selected-20261004/run/`. P lowered seven sites but
left 16 unmapped. Coverage reports `unmapped_inline_asm` with
`percpu_access:typed_pointer_proof_needed`; LLVM 18.1.3 then failed BPF
codegen on `couldn't allocate input reg for constraint '{ax}'` and
`unimplemented opcode: 191`. The result is **0/1 BPF compiled; verifier not
run**. There was no BPF object for a four-vCPU KVM load or composed run.
Together with the kernel-range cut, this shows both active TLB hub fallbacks
hit earlier compiler work before a new TLB opcode can affect admission. The
unconditional CLI/STI region also retains its separate initial-IF proof
requirement. This is a one-root diagnostic, not a canonical rerun.
**Measured movement: zero additional canonical roots unblocked, BPF
compilations, stock-verifier admissions, or composed functions.**

<a id="status-opcode-candidate-source-proof-labels-2026-10-04"></a>
## Opcode candidate source-proof labels (2026-10-04)

The generated MC candidate table now marks each descriptor with an additional
source requirement as `source_proof_required` instead of `ready`. This applies
to standalone PUSHF64, CLI, POPF64, STI, scalar-address INVLPG, and the
adjacent CR3 reload pair. It prevents a bound encoding alone from advertising
an unproved source lowering, especially the unconditional CLI/STI region in
`flush_tlb_mm_range` and arbitrary CR3 writes in `switch_mm_irqs_off`.
The 39 generated candidates contain 19 `semantic_proof_needed`, six
`source_proof_required`, and 14 `ready` rows. Nine generator and selected
inventory checks pass; the generated live descriptor header remains byte
identical to the pinned kernel header. Raw table:
`results/q-candidate-source-proof-20261004/candidate-opcodes.tsv`.
No native sequence, BPF object, or descriptor changed, so there was no new
four-vCPU opcode batch or canonical rerun. **Measured movement: zero
additional canonical roots unblocked, BPF compilations, stock-verifier
admissions, or composed functions.**

<a id="status-lowered-boot-feature-query-specialization-2026-10-04"></a>
## Lowered boot-feature query specialization (2026-10-04)

Three matching-image cuts exposed the remaining hub failures. The
`switch_mm_irqs_off` cut lowered five sites and left six unmapped; codegen
failed on `mov r8,%cr3` (0/1 objects, no verifier run). The two access-control
roots also produced 0/2 objects: `handle_mm_fault` hit unsupported memcpy and
named-register failures, while `arch_set_user_pkey_access` hit a WRPKRU
`{ax}` constraint. Raw outputs are in
`results/q-switch-mm-selected-20261004/run/` and
`results/q-ac-pkey-selected-20261004/two-roots-coverage.tsv`.

Capturing the latter root's final IR found the pass-order bug: machine imports
had already converted its OSPKE alternative into the declared
`bpf_ebpfos_effect_cpu_feature(516)` service. Section selection specialized
inline asm but left that service dynamic, retaining WRPKRU on the pinned
OSPKE=0 image. The generic section pass now folds constant queries covered
by the target vector. Regression checks retain WRPKRU for an enabled feature,
unknown or dynamic queries, and a local definition with the same name.
The existing native alternative differentials still pass.

A paired retry with the same compiler snapshot, image, and inputs changes
`arch_set_user_pkey_access` from 0/1 compiled to 1/1 compiled and admitted in
a real four-vCPU KVM guest. Raw before/after IR, logs, and the diagnostic-only
IR recorder are under `results/q-ac-pkey-selected-20261004/`. Its generated
entry is a two-instruction constant-return probe because the feature is
absent and the diagnostic caller discards the source return. This function
is outside the canonical executed set; no source execution or composed gain
is claimed. INVPCID native testing is separately blocked by the KVM host's
missing feature, recorded in `invpcid-capability.log`. No new opcode
descriptor landed. **Measured movement so far: zero additional canonical
roots unblocked, compiled, admitted, or composed; +1 diagnostic probe
compilation/admission outside the cohort.**

<a id="status-canonical-feature-effect-census-and-abi-debug-scope-repair-2026-10-05"></a>
## Canonical feature-effect census and ABI debug-scope repair (2026-10-05)

The completed paired 1,031-root census uses the pinned
`/workspaces/canonical/20261004-f696333e3/` image and IR, compiler snapshot
`0221e44a`, the same P plugin, image-derived KOperation IDs, and the exact
baseline loader binary. The lowering table is the baseline
`cut/ready-koperations/lowering-table.tsv` (SHA-256
`9aed74a311d61fed354286659f2dfcf3009b32668f73eae7e61e7ce45de2f65c`).
The only initial compiler difference is the boot-feature effect fold in
`0d1227e5`. Raw inputs, nine four-vCPU KVM batch logs, coverage, and source
body audits are in `results/q-feature-effect-canonical-20261004/`. An initial
incomplete attempt using the source table was excluded and is recorded as
such; it contributes no counts.

The full feature-fold census is **869 compiled / 146 ordinary admissions**,
against **871 / 145** in the paired baseline. The fold exposed two LLVM
18.1.3 crashes in `DwarfDebug::endFunctionImpl`: `tlb_flush_mmu` and
`create_init_stack_vma`. ABI cloning had copied retained-local debug tuples
whose scopes still belonged to the original subprogram. LLVM then adds that
foreign abstract scope while iterating its scope vector. The entry-inline
pass now remaps these copied tuples to their cloned owner, preserving local
variables, labels, source locations, and BTF types. It does not change
instructions or verifier semantics. A regression covers both direct and
lexical-block scopes, retained types, and BTF emission.

Both roots were rebuilt with the same frozen compiler pipeline plus this
metadata repair and loaded in a separate four-vCPU KVM guest. They compile
**2/2** and remain unadmitted **0/2**: `tlb_flush_mmu` now reaches the stock
rejection `calling kernel function flush_tlb_mm_range is not allowed`, and
`create_init_stack_vma` retains the libbpf bad relocation against
`__tracepoint_mmap_lock_start_locking`. Emitted executable bytes match a
metadata-free diagnostic build for both roots; that diagnostic is not a
loadable result. The textual-IR retry experiment was discarded. Raw repaired
objects and logs are under `repaired-two/`. The pinned image lacks ioperm;
the guest's exit helper panics after `F_GUEST_END`. Admission counts use the
completed per-case logs, not the runner exit status.

The incremental repaired census reuses the other 1,029 results from the
completed full run and replaces only these two rows: **871 compiled / 146
ordinary admissions**. It is not a fresh full compilation after the metadata
repair. The one added admission is `mm_free_global_asid`, a constant-return
probe. The source-body audit changes from **79 source-bearing / 66 probe-only**
to **77 / 69**: feature selection removes source ranges from the already
admitted `fault_in_kernel_space` and `copy_from_kernel_nofault_allowed` probes.
The baseline's two separate dead-entry retry admissions are excluded from
this ordinary-pipeline comparison.

**Measured movement: compiled +0, ordinary admissions +1 (probe only),
source-bearing admissions -2, the assigned system-instruction hubs unblocked
+0, and composed BusyBox functions +0.** No new opcode descriptor or native
opcode execution is claimed. CR3 address-space authority, unconditional
CLI/STI initial-IF proof, and STAC/CLAC scope safety remain open; the host also
cannot execute INVPCID through KVM.

<a id="status-c-intrinsic-data-from-the-canonical-module-2026-10-05"></a>
## C++ intrinsic data from the canonical module (2026-10-05)

The C++ KOperation data pass now consumes its input module instead of only
emitting a fixed descriptor catalog. It maps 34 LLVM system-intrinsic IDs to
MC instructions, and reads physical-register operands through LLVM metadata.
Its `intrinsic-opcodes.tsv` records each actual call site's opcode/encoding,
existing descriptor identity and remaining source requirement. It leaves
the module unchanged and marks every site `not_lowered`. No Python source/IR
classifier or removed generator is involved.

The canonical linked IR (SHA-256
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`)
contains **4,615 register-intrinsic sites across 1,584 functions**: 2,344
RSP reads and 2,271 RSP writes. The 1,031 canonical roots contain 305 reads
and 293 writes across 159 root bodies. Among the prior Q incremental
admissions, 15 root bodies contain 19 reads and 19 writes. These are source
inventory joins, not fresh admission results. This minimal image has no
other `llvm.x86.*` intrinsic calls in the linked module. All RSP sites map to
`MOV64rr` and still require stack ownership and continuation proof; none
acquires a descriptor or becomes ready from this encoding record.

Five host tests pass, including real LLVM call-site/metadata inspection,
distinct XSAVE/XSAVE64 encodings, unknown and non-x86 inputs, unchanged IR,
and byte compatibility of all eleven existing data headers. The generated
pointer/tag data passed another four-vCPU KVM regression: six stock-verifier
admissions, 384 executions, matching JIT/native bytes and four rejected
negative cases. That tests existing descriptors; no new intrinsic lowering
or source-body execution is claimed. The unchanged image has SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Raw data, compiler/tests, source inventory and guest output:
`results/q-kop-intrinsic-data-20261005/`.

Measured movement: **roots unblocked +0, admissions +0, composed BusyBox
functions +0**. No new canonical compilation/load was run; the last Q
incremental census remains 871 compiled / 146 ordinary admissions.

<a id="status-c-data-in-the-whole-kernel-driver-2026-10-05"></a>
## C++ data in the whole-kernel driver (2026-10-05)

The whole-kernel driver now invokes `p-x86-koperation-data,verify` on its
input module after building the pinned P snapshot. The C++ pass emits the
eleven data headers and manifests into the run's `koperation-data/`; Python
only invokes the tool. Older snapshots without this pass and explicit
lowering-plugin overrides skip the invocation. The driver no longer retrieves
or executes `koperation_generate.py`. Its now-unused source-text family
classifier, table copy and classifier arguments were deleted as well.

A one-root diagnostic using the canonical linked IR and compiler `769d45b4`
emitted all headers through this driver path. All five host data tests pass;
the input module's intrinsic manifest retains the 4,615 RSP sites above.
The selected `_raw_spin_trylock` body remains uncompiled: P reports one
unmapped asm operation, and the BPF backend rejects its `{rsp}` constraint
and named-register intrinsic. The final compiler API after classifier removal
reproduces that failure. No guest source load was attempted. This used the
canonical source table, not the prior frozen generated-lowering table; it
does not replace or compare against the earlier full census.

The data emitted by the driver passed a separate four-vCPU KVM regression
on the unchanged pointer/tag image (SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`):
six stock-verifier admissions, 384 executions with JIT/native byte agreement,
and four rejected negative cases. This is descriptor execution, not execution
of the rejected root. Raw builds, data, source failures, tests and guest output
are in `results/q-kop-driver-data-20261005/`.

Measured change attributable to this data integration: **roots unblocked +0,
admissions +0, composed BusyBox functions +0**. There is no fresh full-canonical
result; the earlier Q incremental result remains historical at 871 compiled /
146 ordinary admissions. RSP continuation, IRQ scope and CR3 authority are
still source-proof requirements, not provided by data emission.

<a id="status-register-intrinsic-width-binding-2026-10-05"></a>
## Register-intrinsic width binding (2026-10-05)

The C++ module inventory previously assigned a whole-register `MOV64rr`
encoding to i32 and i128 read/write-register intrinsics. A mixed-width LLVM
fixture reproduced all four incorrect records. The inventory now reads the
actual result/value type from LLVM; widths outside the reviewed i64 ABI
remain visible without an encoding or descriptor, with requirement
`register_width_requires_binding`. The fixture's IR is unchanged.

All six host tests pass. A fresh data pass over the canonical linked module
produced all fourteen outputs byte-identically to the previous driver run,
including eleven C headers and 4,615 intrinsic-site records (all i64, none
lowered). Raw reproduction, tests, compiler sources and output comparison:
`results/q-kop-register-width-20261005/`.

This changes an inventory binding, not native data or lowering. No new KVM
execution or full canonical compilation/admission was run. The preceding
four-vCPU descriptor regression remains the execution evidence for the
unchanged data. Measured movement: **roots unblocked +0, admissions +0,
composed BusyBox functions +0**.

<a id="status-llvm-intrinsic-bindings-through-the-c-catalog-2026-10-05"></a>
## LLVM intrinsic bindings through the C++ catalog (2026-10-05)

P now lowers actual RDTSC, RDTSCP and PAUSE intrinsic calls through the
MC-derived catalog. LLVM intrinsic IDs and real call types establish these
three source ABIs. The matching image supplies the BTF IDs. RDTSCP returns
both its timestamp and AUX through a checked four-byte stack slot. The
inventory's per-site ready record calls the same binder. Missing IDs,
non-x86 source, RSP, cache/xstate and other unbound intrinsic calls remain
visible. The eleven descriptor data headers are unchanged.

Seven host tests pass, including agreement between preflight and lowering.
The previous compiler fails BPF instruction selection for a C fixture with
these intrinsic calls (`LLVM ERROR: Do not know how to promote this operator!`).
The new compiler lowers its four sites with `changed=4 unmapped=0`, and
the resulting object passes the stock verifier. A real four-vCPU KVM run
executes it 64 times (16 per CPU); timestamps are ordered between native
before/after reads, AUX matches the pinned CPU's native RDTSCP, and JIT bytes
match the generated PAUSE, RDTSC (two sites), and RDTSCP sequences. This is
compiled fixture execution, not a BusyBox source root or composed workload.
The unchanged Linux 7.1.8+ image has SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
compiler LLVM 18.1.3. Raw builds, failures, data, tests and guest output:
`results/q-kop-intrinsic-binding-20261005/`.

A fresh paired inventory over the canonical matching linked module has
identical form and ready records. Its only 4,615 intrinsic sites are still
RSP reads/writes; it contains none of the three newly bound intrinsics.
Thus this landing affects **0 canonical roots**. No fresh full canonical
compilation/admission or composed BusyBox run was performed; measured BusyBox
gain remains **roots unblocked +0, admissions +0, composed functions +0**.

<a id="status-cache-intrinsic-pointer-bindings-2026-10-05"></a>
## Cache-intrinsic pointer bindings (2026-10-05)

The same C++ binder now covers CLFLUSH, CLFLUSHOPT and CLWB intrinsic IDs.
Their void/one-pointer source ABI binds to the existing MC-derived recipes.
The original pointer is passed unchanged; the stock proof checks its memory
argument, and L1 retains the CPU feature requirements. Descriptor data is
unchanged. RSP and xstate ownership requirements remain unresolved.

Eight host tests pass. The previous compiler fails the expanded fixture's
BPF selection (`Cannot select: intrinsic %llvm.x86.clwb`). The new compiler
lowers all eight sites across the positive and negative fixtures with
`changed=8 unmapped=0`. The positive compiled object passes stock verification
and runs 64 times over four KVM CPUs, preserving its output data and matching
all six native sequences (two RDTSC sites, one each for the other operations).
The compiled negative cache call keeps its integer-derived pointer scalar;
the stock verifier rejects it with `R1 type=scalar expected=fp`, load rc -13,
before any execution. These are bounded fixture results, not BusyBox source
or composed execution.

The first guest attempt passed verification but stopped before execution:
the old byte counter counted CLFLUSHOPT's embedded CLFLUSH suffix as another
CLFLUSH. The counter now consumes complete longest matches. That raw failed
attempt is retained alongside the passing run in
`results/q-kop-cache-intrinsics-20261005/`. The unchanged image SHA-256 is
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
Linux 7.1.8+, compiler LLVM 18.1.3.

A fresh paired canonical inventory has identical form and ready records.
Its 4,615 intrinsic calls are still RSP reads/writes, with zero cache-intrinsic
sites, so this landing affects **0 canonical roots**. No full canonical
admission or composed run was repeated. Measured BusyBox movement:
**roots unblocked +0, admissions +0, composed functions +0**.

<a id="status-source-directives-cannot-disappear-during-binding-2026-10-05"></a>
## Source directives cannot disappear during binding (2026-10-05)

The retained C++ compiler incorrectly accepted seven source streams with
extra fill, offset, padding or LEB data as the single `RDTSC` opcode:
`.zero`, `.space`, `.fill`, `.org`, `.p2align`, `.nops`, and `.uleb128`.
MCStreamer's default callbacks discarded those bytes before comparison.
The C++ KOperation encoder now rejects these unresolved directives and
symbolic data expressions. Exact `.byte`, `.short` and ordinary instruction
encodings still bind through MCDisassembler/MCCodeEmitter. No deleted Python
generator was restored or invoked.

Nine compiler tests pass, including the reproduced failures, symbolic values,
positive literal bindings, intrinsic lowering and all eleven pinned data
headers. A fresh data-pass run on the canonical matching linked module emits
byte-identical headers and an identical 4,615-row intrinsic manifest
(2,344 RSP reads and 2,271 RSP writes) compared with retained C++ results.
Raw compiler inputs, before/after failures and reports are in
`results/q-kop-directive-encoding-20261005/`.

The freshly compiled intrinsic fixture passes the stock verifier and executes
64 times in four-vCPU KVM (16 per CPU), matching all six native sequences.
The scalar-address cache fixture is rejected before execution with
`R1 type=scalar expected=fp`, load rc -13. The unchanged Linux 7.1.8+ image
has SHA-256 `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
compiler LLVM 18.1.3. Guest output is under the run's `kvm/guest.log`.
This is a source-binding correctness fix with unchanged descriptor data,
not a new source-root binding. No full canonical admission or composed run
was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-saved-preflight-reports-without-deleted-generators-2026-10-05"></a>
## Saved preflight reports without deleted generators (2026-10-05)

`global_preflight.py` still imported the deleted product classifier and could
restore it from git history with `--classifier-revision`. That dependency and
option are removed. The reporter now copies family names from the supplied
strict table, optionally joins saved KOperation candidate metadata by table
form ID, and reports absent semantic/status metadata as `not_recorded`.
It does no classification of source or IR text. Ranking also skips empty
asm, matching the actual preflight behavior; otherwise an empty asm preceding
a real blocker was incorrectly credited with its callee's closure weight.

The report regression checks a shared blocked callee, a released function,
empty-asm ranking and metadata presence/absence. A diagnostic replay over
retained canonical inventories compares the same saved table on both sides:
20,895 definitions, 3,677 direct stops, 15,120 closure stops, zero releases
and zero new stops. These are whole-module report counts, not BusyBox root
admissions. Raw output and input references:
`results/q-kop-recorded-preflight-20261005/`.

No compiler data, verifier behavior or executable code changed, so no fresh
KVM or canonical admission/composed run was performed for this reporting
repair. Measured BusyBox movement: **roots unblocked +0, admissions +0,
composed functions +0**.

<a id="status-rdseed64-intrinsic-binding-through-the-c-catalog-2026-10-05"></a>
## RDSEED64 intrinsic binding through the C++ catalog (2026-10-05)

LLVM's nullary RDSEED64 intrinsic now binds through its intrinsic ID and
MC-derived encoding to the existing `RDSEED64r` recipe. Its `{i64, i32}`
result preserves the seed value and success flag separately. The aggregate
lowering shared with RDTSCP uses the descriptor's one-byte output slot for
RDSEED, initialized before the call and zero-extended to the original `i32`
flag type. Matching-image BTF IDs come from libbpf's C API. Missing IDs and
non-x86 source retain the original intrinsic; RDSEED16/32 remain unbound.
Existing descriptor data and CPU feature requirements are unchanged.

Ten compiler tests pass. The new regression fails with the retained previous
C++ compiler, whose preflight still marks this intrinsic unready. That
compiler also fails BPF selection for the expanded compiled C fixture
(`Do not know how to promote this operator!`). The new compiler reports
`changed=9 unmapped=0`; the fixture passes the stock verifier and executes
64 times, 16 per CPU, in four-vCPU KVM. JIT bytes match seven generated
native sequences, including one RDSEED64 site. All 64 calls return success
in this bounded run; this is not an entropy-quality test. The scalar-address
cache fixture still fails before execution (`R1 type=scalar expected=fp`,
load rc -13). The first source build used a misspelled Clang builtin and
failed before guest execution; its log is retained with the passing run.

Raw compiler inputs, builds, failures, tests, canonical data and guest log:
`results/q-kop-rdseed-intrinsic-20261005/`. Unchanged Linux 7.1.8+ image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
compiler LLVM 18.1.3. These are compiled fixture executions, not composed
BusyBox source roots.

Fresh emission over the canonical matching linked module produces identical
headers and an identical 4,615-row intrinsic manifest (RSP reads/writes only).
It has zero RDSEED64 sites, so this binding affects **0 canonical roots**.
No full canonical admission or composed run was repeated. Measured BusyBox
movement: **roots unblocked +0, admissions +0, composed functions +0**.

<a id="status-direct-mcinst-interface-for-p-2026-10-05"></a>
## Direct MCInst interface for P (2026-10-05)

The C++ catalog now exposes `bindMCInstruction(MCInst, MCInstrInfo,
MCCodeEmitter, MCSubtargetInfo)`. P can bind its existing parsed instruction
while the MC context and expressions are alive, after normalizing operands
to the reviewed ABI. The result distinguishes an unresolved relocation error,
an unreviewed opcode/operand encoding (null), and a catalog recipe with its
source requirement intact. It uses the same `encodeInstruction` function as
the data generator's streamer; caller assembly text is not parsed. The API
and source-proof requirements are documented next to the generator.

The new C++ regression constructs MC instructions directly, without source
assembly or the MC parser. It checks six reviewed matches, distinguishes
CR0/2/3/4 operand encodings from CR8, rejects CR4 writes, retains the adjacent
unchanged-CR3-reload requirement, and rejects a symbolic CALL relocation.
All eleven compiler tests pass, including pinned data compatibility and
intrinsic lowering. The compiled intrinsic fixture passes stock verification
and executes 64 times across four KVM CPUs with all seven expected native
sequences; the scalar-address cache fixture remains rejected before execution
(`R1 type=scalar expected=fp`, load rc -13).

Raw C++ inputs, build logs, probe output, tests, canonical data and guest log:
`results/q-kop-mc-api-20261005/`. Compiler LLVM 18.1.3; unchanged Linux 7.1.8+
image SHA-256 `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
These are bounded compiled-fixture executions, not composed BusyBox roots.
Fresh canonical data emission produces byte-identical headers and the same
4,615-row intrinsic manifest as retained C++ results. This interface adds no
source binding; no full canonical admission/composed run was repeated.
Measured BusyBox movement: **roots unblocked +0, admissions +0,
composed functions +0**.

<a id="status-cr-reads-consume-the-shared-mc-catalog-2026-10-05"></a>
## CR reads consume the shared MC catalog (2026-10-05)

P's CR0/2/3/4 read binder now selects the reviewed descriptor through
`bindMCInstruction`, rather than a separate control-register name list.
An optional parser observer runs before the MC context and expressions are
destroyed. The existing source constraints and single-instruction requirement
remain; only the constraint-bound scratch output is normalized to the RAX
native ABI in a copy of the MCInst. Its encoded control-register operand then
selects the shared C++ catalog row. CR8 remains unbound. The observer is generic
and available for the other per-opcode binders; it does no source/IR text
classification. Descriptor data and kernel runtime are unchanged.

The eleven data/intrinsic tests and existing CR-read and adjacent-CR3-reload
regressions pass. The expanded actual C fixture lowers thirteen sites with
`changed=13 unmapped=0`, passes the stock verifier, and executes 64 times
(16 per CPU) in four-vCPU KVM. JIT bytes match all eleven native sequences,
including one each for CR0/2/3/4 reads. The fixture checks CR0 protected-mode
and paging bits, nonzero CR3 and CR4 PAE, alongside the existing timestamp,
AUX and RDSEED flag checks. These are bounded fixture observations, not a
proof of arbitrary machine state. The scalar-address cache fixture remains
rejected before execution (`R1 type=scalar expected=fp`, load rc -13).

Raw compiler inputs, builds, thirteen host tests, compressed before/after
canonical form/ready records, compiled object and guest output:
`results/q-kop-cr-catalog-20261005/`. Compiler LLVM 18.1.3; unchanged Linux
7.1.8+ image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
A fresh paired canonical inventory has identical form and ready records;
this landing changes no source eligibility. No full canonical admission or
composed run was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-invlpg-consumes-the-shared-mc-catalog-2026-10-05"></a>
## INVLPG consumes the shared MC catalog (2026-10-05)

The address-only INVLPG binder now selects its descriptor through the shared
C++ MC catalog while the parser context is live. It retains its original
scalar-address, constraint and addressing checks. Only the validated scratch
base register is normalized to the RDI native ABI in an MCInst copy; the
source scalar address is passed unchanged. A shared register-ABI helper also
serves the existing CR-read binder. Descriptor data and kernel code are
unchanged; no deleted Python generator was restored or called.

Fourteen host tests pass: twelve data/intrinsic tests, including a new INVLPG
regression, plus CR-read and adjacent-CR3-reload regressions. The INVLPG test
checks the exact original SSA address at the emitted call, agreement with
preflight, missing IDs, and retention of offset, indexed, segment, relocated,
extra-instruction and pointer-input forms. The last scalar-argument assertion
was strengthened after the full suite and passed separately; both test
versions and outputs are retained.

The expanded actual C fixture lowers fourteen sites with `changed=14
unmapped=0`, passes stock verification and executes 64 times (16 per CPU)
in four-vCPU KVM. JIT bytes match all twelve native sequences, including the
scalar-zero-address INVLPG. Existing timestamp, AUX, RDSEED flag and CR-state
observations pass. This bounded INVLPG execution does not prove correctness
for arbitrary address-space transitions. The scalar-address cache fixture
remains rejected before execution (`R1 type=scalar expected=fp`, load rc -13).

Raw compiler inputs, tests, compressed paired canonical form/ready records,
compiled object and guest output: `results/q-kop-invlpg-catalog-20261005/`.
Compiler LLVM 18.1.3; unchanged Linux 7.1.8+ image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Fresh paired canonical form and ready records are identical; this landing
changes no source eligibility. No full canonical admission or composed run
was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-balanced-rflags-read-consumes-the-shared-mc-catalog-2026-10-05"></a>
## Balanced RFLAGS read consumes the shared MC catalog (2026-10-05)

The PUSHF64/POP64r source binder now selects the PUSHF64 recipe through the
C++ `bindMCInstruction` API while the parser context is live. The first
instruction's emitted encoding selects the descriptor; the existing pop
destination and stack-balance checks supply the source contract. The
standalone push requirement is retained in the catalog. No descriptor or
kernel data changed; no deleted Python generator was restored or called.

Fourteen host tests pass: thirteen data/intrinsic tests and the existing
balanced-pushf/preflight regression. The new test checks both 64-bit pair
spellings and keeps extra instructions, wrong pop destinations, 16-bit pushes,
standalone pushes and POPF64 restores unbound. Missing image IDs leave the
original source operation intact.

The expanded actual C fixture lowers fifteen sites with `changed=15
unmapped=0`, passes the stock verifier and executes 64 times (16 per CPU)
in four-vCPU KVM. JIT bytes match all thirteen native sequences, including
one balanced RFLAGS read. Its output retains architectural reserved bit 1;
the fixture makes no assumption about the interrupt flag. Existing timestamp,
AUX, RDSEED flag and CR-state observations pass. These are bounded fixture
observations, not a proof of arbitrary interrupt/stack transitions. The
scalar-address cache fixture remains rejected before execution
(`R1 type=scalar expected=fp`, load rc -13).

Raw compiler inputs, tests, compressed paired canonical form/ready records,
compiled object and guest output: `results/q-kop-pushf-catalog-20261005/`.
Compiler LLVM 18.1.3; unchanged Linux 7.1.8+ image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Fresh paired canonical form and ready records are identical; this landing
changes no source eligibility. No full canonical admission or composed run
was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-rdseed-assembly-consumes-the-shared-mc-catalog-2026-10-05"></a>
## RDSEED assembly consumes the shared MC catalog (2026-10-05)

The RDSEED64 assembly binder now selects its descriptor through the C++
`bindMCInstruction` API while the parser context is live, sharing the catalog
used by the LLVM intrinsic binding. The nullary value/carry aggregate,
constraint-bound RAX output, one-instruction requirement, initialized byte
slot and existing L1 CPU feature guard remain unchanged. No descriptor or
kernel data changed; no deleted Python generator was restored or called.

Fifteen host tests pass: fourteen data/intrinsic tests and the existing
assembly RDSEED regression. The new test checks readiness/lowering agreement
and rejects RDRAND, narrow operands/results, wrong destination registers or
flag outputs, extra instructions and unexpected inputs. Missing image IDs
leave the original assembly operation intact.

The actual C fixture now includes both LLVM-intrinsic and assembly RDSEED
calls. It lowers sixteen sites with `changed=16 unmapped=0`, passes stock
verification and executes 64 times (16 per CPU) in four-vCPU KVM. JIT bytes
match all thirteen native sequences, with two RDSEED64 emissions. Each call
reports 64/64 successful samples, with success values restricted to 0/1;
this is bounded execution evidence, not an entropy-quality proof. Existing
timestamp, AUX, RFLAGS and CR-state observations pass. The scalar-address
cache fixture remains rejected before execution
(`R1 type=scalar expected=fp`, load rc -13).

Raw compiler inputs, tests, compressed paired canonical form/ready records,
compiled object and guest output: `results/q-kop-rdseed-asm-catalog-20261005/`.
Compiler LLVM 18.1.3; unchanged Linux 7.1.8+ image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Fresh paired canonical form and ready records are identical; this landing
changes no source eligibility. No full canonical admission or composed run
was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-adjacent-cr3-reload-consumes-the-shared-mc-catalog-2026-10-05"></a>
## Adjacent CR3 reload consumes the shared MC catalog (2026-10-05)

The CR3 reload binder's write side now selects RELOAD_CR3 through the shared
C++ `bindMCInstruction` catalog, using the live parser context. Only the
validated scratch source register is normalized to RAX; the destination's
encoding selects the reviewed descriptor. The immediately preceding CR3
read, same-block adjacency and sole-use requirements remain. The `cr3`
assembly-text prefilter is removed. No descriptor or kernel data changed;
no deleted Python generator was restored or called.

Sixteen host tests pass: fifteen data/intrinsic tests and the existing
adjacent-reload regression. The new test checks readiness/lowering agreement
and retains scalar-selected CR3 writes, CR4 writes, wrong scratch registers,
extra instructions and shared read values as unbound source operations.
Missing reload IDs leave the pair intact.

The actual C fixture now includes an adjacent current-CR3 read/write and a
subsequent CR3 read. It lowers with `changed=18 unmapped=0`, passes stock
verification and executes 64 times (16 per CPU) in four-vCPU KVM. JIT bytes
match all fourteen native sequences, including one complete reload recipe
and two separate CR3 reads; the longest-match counter consumes the read
inside the reload recipe. The observed CR3 afterward equals its value before
the pair in every execution. This is bounded evidence for the current-value
reload, not a proof or authorization for arbitrary MMU transitions. Existing
timestamp, AUX, RDSEED, RFLAGS and CR-state observations pass. The
scalar-address cache fixture remains rejected before execution
(`R1 type=scalar expected=fp`, load rc -13).

Raw compiler inputs, tests, compressed paired canonical form/ready records,
compiled object and guest output: `results/q-kop-reload-cr3-catalog-20261005/`.
Compiler LLVM 18.1.3; unchanged Linux 7.1.8+ image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Fresh paired canonical form and ready records are identical; this landing
changes no source eligibility. No full canonical admission or composed run
was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-saved-frontier-and-launcher-consume-c-results-2026-10-05"></a>
## Saved frontier and launcher consume C++ results (2026-10-05)

The data/caller audit found two remaining legacy measurement paths using the
deleted classifier: the BusyBox frontier reporter imported it unconditionally,
and the standard launcher retrieved it from git before generating a lowering
table. The reporter now reads a required saved strict table, optional saved
classification metadata and the C++ inventory's per-site readiness record.
It emits diagnostics only; absent metadata is `not_recorded`. The launcher
passes its recorded source table unchanged to the pinned whole-kernel driver,
whose C++ lifter emits KOperation data. Its old Python effect-rule and
generator stages are removed. No deleted generator was restored or invoked.

Two host regressions pass: saved metadata/readiness (including repeated
identical sites with only one bound occurrence), and a diagnostic launcher
handoff using orchestration doubles. The latter proves the table/argument
handoff, not compilation, stock verification or execution. Shell syntax also
passes. Compiler code, descriptor data and kernel code are unchanged in this
step, so no KVM execution was repeated.

The saved canonical linked-IR inventory joins all 1,031 traced functions.
Table-only and C++-readiness reports both have 893 closure-blocked roots;
readiness removes five already-bound forms from the diagnostic ranking
(126 to 121 forms), without clearing another root. These closure diagnostics
are not the per-function cut admission census. Raw commands, reports and tests:
`results/q-kop-frontier-records-20261005/`.

The audit also found legacy deleted-generator references in
`experiments/m2-busybox-set/rerun.py` and `archive/experiments/i-indirect/rerun.py`.
The former has another lane's in-progress edits; neither wrapper was invoked
in this step. They must consume the current C++ pipeline or saved reports
when migrated. The eleven replacement headers already come from the C++ data
pass, with the stock-verifier/four-vCPU execution batches recorded above.

No fresh codegen, admission or composed census was run. Measured BusyBox
movement from this reporting/orchestration repair: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-indirect-adapter-consumes-c-data-and-saved-metadata-2026-10-05"></a>
## Indirect adapter consumes C++ data and saved metadata (2026-10-05)

The clean indirect-rerun adapter still loaded the removed classifier and
passed its obsolete positional arguments to the compiler driver. It now
uses named KOperation arguments for current and historical driver signatures.
Historical reporting callbacks copy recorded metadata from the frozen table
or optional saved candidates; missing or ambiguous joins are `not_recorded`.
No source classifier or compiler rule is generated in Python. Modern frozen
lifter snapshots launch their C++ data pass directly. Historical snapshots
without that pass use retained data. No deleted generator was restored or
invoked.

Three host regressions pass: current driver arguments, historical report
metadata (including omitted fields and ambiguous matches), and actual C++
data emission with eleven headers matching the pinned data. The adapter's
C++ pass also runs on the canonical linked IR and emits eleven headers
identical byte-for-byte to the recorded output. These tests establish the
orchestration/data handoff, not compiler or verifier admission of an indirect
cohort. Compiler code, descriptor data and kernel code are unchanged here;
no KVM execution was repeated.

Raw caller/tests, C++ data, canonical data comparison and remaining caller
references: `results/q-kop-indirect-caller-20261005/`. The only remaining
non-documentation reference found by the audit is the other lane's dirty
`experiments/m2-busybox-set/rerun.py`; that wrapper was not invoked. Canonical
IR input: `/workspaces/canonical/20261004-f696333e3/linked-ir.bc`.

No fresh codegen, admission or composed census was run. Measured BusyBox
movement from this caller repair: **roots unblocked +0, admissions +0,
composed functions +0**.

<a id="status-cpuid-source-binding-through-the-c-mc-catalog-2026-10-05"></a>
## CPUID source binding through the C++ MC catalog (2026-10-05)

The existing CPUID recipe now has a C++ source binder. It validates the
implicit register contract (two i32 leaf/subleaf inputs tied to outputs
EAX/ECX, four i32 EAX/EBX/ECX/EDX outputs) before the live MC observer selects
the single encoded CPUID instruction. Lowering uses the existing typed
simulation proof and native descriptor, then reconstructs all four words
from its packed return and initialized eight-byte output. Inventory uses
the same binder. Missing IDs, wrong ties/registers/widths, different opcodes
and extra instructions retain the original source. No Python generator,
source/IR regular expression, descriptor change or kernel edit is involved.

All 16 host tests pass, including the new source-contract regression and
eleven generated headers matching pinned data. The actual compiled C fixture
lowers 22 operations with zero unmapped forms, compiles normally with llc,
and passes the stock verifier in the unchanged four-vCPU development KVM
image. It runs 64 times (16 per CPU); 256 CPUID queries across leaf/subleaf
0/0, 1/0, 7/0 and 7/1 match all 1,024 native output words. The JIT contains
four complete CPUID recipes and the other fourteen expected native recipe
patterns. Existing timestamp, AUX, random carry, RFLAGS and CR observations
pass. The scalar cache-pointer negative remains rejected with load rc -13
before execution. This is bounded execution evidence, not a general proof.

Compiler: LLVM 18.1.3. Guest: Linux 7.1.8+, development image SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Raw source snapshots, tests, C++ data, compiled object, verifier/guest log,
libbpf C BTF query and paired canonical reports:
`results/q-kop-cpuid-20261005/`.

Fresh paired inventory on `/workspaces/canonical/20261004-f696333e3/linked-ir.bc`
uses the canonical image's CPUID BTF ID 29731. It adds 120 ready sites in 61
functions, removes none, and changes no blocker count for any of the 1,031
recorded BusyBox roots. Both closure reports retain 893 blocked roots and
121 blocking forms. This inventory/report comparison is not a fresh full
codegen/admission/composed census; no such census was repeated.
Measured BusyBox movement: **roots unblocked +0, admissions +0,
composed functions +0**.

<a id="status-provider-frontier-uses-saved-metadata-only-2026-10-05"></a>
## Provider frontier uses saved metadata only (2026-10-05)

The caller audit found one more clean legacy dependency:
`tools/componentizer/plan/koperation_frontier.py` imported the removed
KOperation generator and classified source forms with Python before emitting
a merged lowering table. It now invokes the C++ inventory and joins exact
form keys against its saved baseline table. Optional saved operation metadata
is joined by that table's form IDs. Missing metadata or unmatched forms stay
`not_recorded`. It emits diagnostic counts/forms only, and removes the old
merged table when a report directory is reused. No deleted generator was
restored or called.

One host regression passes, running four real C++ inventories over two
provider test modules. It checks saved metadata with and without optional
operation records, distinct source constraints, intrinsic rows, repeated
site/provider counts, excluded failed providers, and stale-table removal.
These are reporting diagnostics, not compiler/verifier admission tests.

The reporter also runs on the canonical linked IR represented as one
provider unit: 37,162 sites, 355 distinct forms, zero forms absent from the
saved table. Its raw inventory is byte-for-byte identical to the recorded
CPUID batch inventory (`results/q-kop-cpuid-20261005/after-forms.tsv.gz`).
Missing semantic/status metadata is reported honestly for all forms. Raw
reporter/tests, canonical commands, compressed inventory and reports:
`results/q-kop-provider-frontier-20261005/`.

Compiler code, descriptor data and kernel code are unchanged. No KVM run or
full canonical admission/composed census was repeated. Measured BusyBox
movement from this report repair: **roots unblocked +0, admissions +0,
composed functions +0**. The remaining deleted-generator caller found by the
audit is the other lane's dirty `experiments/m2-busybox-set/rerun.py`; it was
not invoked or edited in this step.

<a id="status-timestamp-assembly-outputs-bind-through-the-mc-catalog-2026-10-05"></a>
## Timestamp assembly outputs bind through the MC catalog (2026-10-05)

The C++ lifter now connects plain RDTSC/RDTSCP assembly calls to their
existing MC-encoded recipes, using the same descriptor semantics as the
LLVM intrinsic bindings. The source contract is a nullary side-effecting
call with fixed AX/DX outputs and uniformly i32 or i64 result elements.
RDTSCP additionally needs a CX output or explicit ECX clobber. Each i64
register result is rebuilt by zero-extending its architectural 32-bit word;
RDTSCP's AUX uses an initialized four-byte slot. Inventory calls the same
binder. Missing IDs, wrong registers/widths, extra instructions, fenced
sequences and unselected alternatives remain unbound here. No source-text
rule, Python generator, descriptor-data change or kernel edit is involved.

The normal image-ID discovery script also exports RDTSC/RDTSCP IDs. Its
libbpf C prototype reader now recognizes the u64(u32*) ABI. Both the
canonical and development images resolve the matching descriptor/service
prototypes; the canonical BTF diagnostics reject a byte-pointer RDTSCP ABI,
a pointer-taking RDTSC ABI, and a four-byte RDSEED success slot. Frozen
supplied ID tables are not rewritten: callers must supply the newly emitted
table to enable these optional bindings.

All 17 host tests pass, including positive i32/i64 timestamp contracts and
negative opcode, register, result-width, AUX-contract and extra-instruction
cases. The actual C fixture lowers 26 operations with zero unmapped forms
and compiles through the ordinary llc BPF backend. The stock verifier accepts
it in four-vCPU KVM; 64 executions (16 per CPU) preserve timestamp ordering,
zero-extension and native TSC_AUX. JIT matching finds four complete RDTSC
recipes and three RDTSCP recipes, plus the other thirteen expected native
recipe patterns. Existing CPUID, random carry, RFLAGS and CR observations
pass; the scalar cache-pointer negative remains rejected before execution
(load rc -13). These are bounded fixture results, not a general proof.

Compiler: LLVM 18.1.3. Guest: unchanged Linux 7.1.8+ development image,
SHA-256 `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Raw source snapshots, tests, actual image IDs, C BTF diagnostics, generated
data, compiled object, verifier/guest log and paired canonical inventory:
`results/q-kop-tsc-asm-20261005/`.

Fresh paired inventory on the canonical linked IR adds 44 ready sites
(43 RDTSC, one RDTSCP) in 26 functions. Among the 1,031 recorded BusyBox
roots, 649 closures lose a blocking form, but zero roots become clear.
Both reports retain 893 blocked roots; the distinct blocking-form count
changes from 121 to 120. This is a closure diagnostic, not an admission
or composed-function gain. No full codegen/admission/composed census was
repeated. Measured BusyBox movement: **roots unblocked +0, admissions +0,
composed functions +0**.

<a id="status-image-ids-consume-the-c-mc-binding-catalog-2026-10-05"></a>
## Image IDs consume the C++ MC binding catalog (2026-10-05)

The normal image-ID script omitted CPUID and cache operations despite their
existing C++ bindings, so a compiler-driver ID table could not enable them.
The C++ data pass now emits `btf-bindings.tsv`: 19 typed opcode descriptors,
MC identities/encodings, simulation-service names and ABIs from the reviewed
catalog. PAUSE retains its baseline compiler-barrier hint descriptor. The
script consumes this manifest instead of maintaining an opcode list. A small
C++ bootstrap entry invokes the same emitter when no plugin output exists.
The nine core descriptor names remain the required baseline.

The libbpf C reader now handles the catalog's ABI declarations generically,
including CPUID's two u32 inputs and u64 output pointer. It checks scalar and
pointer widths, return type and arity; missing or incompatible descriptor/
service pairs are omitted. Legacy ABI aliases remain accepted. IRQ source
scope/token and all pointer/feature requirements remain in the source
binders and L1 descriptors. Discovery alone establishes none of them. No
Python generator, source/IR regular expression, kernel edit or descriptor
change is involved.

All 18 C++ data/source-binding tests pass; the eleven generated runtime
headers are byte-for-byte identical to the recorded timestamp batch. One
additional host test exercises 26 ABI cases through real libbpf-generated
BTF metadata: parameter order/width, pointer extent, result width, arity,
typedef pointers, missing symbols, malformed declarations and legacy aliases.
This metadata test is not stock-verifier evidence. Bootstrap and pass-based
canonical discovery produce identical tables: 24 IDs, versus the recorded
18. Development discovery produces 28 IDs, versus 22. The six additional
names are CPUID, CLFLUSH, CLFLUSHOPT, CLWB, PREFETCHT0 and PREFETCHW.

The actual compiled fixture now obtains all IDs from this manifest/script,
replacing the runner's duplicate list. It lowers 26 operations with zero
unmapped forms, compiles normally with llc, and passes the stock verifier
in four-vCPU KVM. All 64 executions (16 per CPU) pass the existing timestamp,
AUX, CPUID (256 native comparisons), random carry, RFLAGS and CR checks.
The fifteen expected native recipe patterns match. The scalar cache-pointer
negative remains rejected before execution with load rc -13. This is
bounded evidence for the exercised recipes, not execution of every catalog
row or a general proof.

Compiler: LLVM 18.1.3. Guest: unchanged Linux 7.1.8+ development image,
SHA-256 `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Raw source snapshots, tests, actual image ID tables, generated data, compiled
object, verifier/guest output and paired canonical inventories:
`results/q-kop-btf-catalog-20261005/`.

Comparing the recorded prior discovery table with the new canonical table
adds 120 ready CPUID sites in 61 functions. It changes no blocker count for
any of the 1,031 recorded BusyBox roots: both closure reports retain 893
blocked roots and 120 blocking forms. No full codegen/admission/composed
census was repeated. Measured BusyBox movement: **roots unblocked +0,
admissions +0, composed functions +0**.

<a id="status-busybox-rerun-uses-the-c-data-preparation-path-2026-10-05"></a>
## BusyBox rerun uses the C++ data preparation path (2026-10-05)

The BusyBox launcher still attempted to recover the deleted
`koperation_generate.py` from git and supplied obsolete generator arguments
to the frontier reporter. Its preparation block now invokes the pinned C++
data pass, image-ID discovery using `btf-bindings.tsv`, and C++ inventory.
`--p-table` supplies one recorded table to both reporting and compilation;
the reporter consumes the compiler's `whole-ready.tsv`. Python only
orchestrates commands and reads report/ID tables. No removed generator was
restored or called. Other lanes' pending launcher edits are preserved.

The supplied image ID table also disables inherited descriptor IDs absent
from that table. A real-image host regression seeds an unavailable RDSEED64
ID and a nonexistent candidate-report path in the environment. The C++ pass
emits all eleven unchanged headers, discovers the canonical 24 IDs, marks
only RDTSC ready in the two-intrinsic fixture, lowers RDTSC, and leaves the
RDSEED intrinsic intact. Its first draft incorrectly expected the pass's
inline-asm `unmapped` counter to include the remaining intrinsic; that failed
assertion is retained, and the regression checks the actual remaining call.
This is compiler/orchestration evidence, not execution or admission evidence.

Preparation was rerun on the pinned 1,031-root matching-image IR with LLVM
18.1.3 and the retained C++ plugin from the preceding batch. IDs, form
records and ready records are byte-for-byte identical to
`results/q-kop-btf-catalog-20261005/`. The closure diagnostic retains 893
blocked roots and 120 blocking forms. Raw data, metadata regression, reports
and source snapshots are under `results/q-kop-rerun-inputs-20261005/`.

No compiler semantics, generated descriptor bytes or kernel code changed;
no fresh KVM run or full codegen/admission/composed census was claimed.
Measured movement: **roots unblocked +0; no admission or composed-function
gain established**. This landing repairs the canonical rerun preparation
path without predicting additional source acceptance.

<a id="status-unified-builds-emit-the-c-koperation-data-2026-10-05"></a>
## Unified builds emit the C++ KOperation data (2026-10-05)

The unified runtime build compiled the C++ lifter but never invoked its data
pass. It now runs `p-x86-koperation-data,verify` once through that configured
plugin before entry ABI preparation and per-function codegen, retaining all
headers/manifests and their directory in `compiler-config.json`. Python only
orchestrates the compiler. A frozen `kop_ids` table also disables descriptor
IDs inherited from the process or configuration environment when omitted
from the table. No ID table is silently expanded and no removed generator
was restored or called.

The new real-tool host regression checks both omissions, including a stale
RDSEED64 ID and a nonexistent candidate-report input. Its unified build
emits all eleven pinned headers, one ordinary BPF object and an honest
missing-source result for its second fixture name; admission/execution remain
unmeasured. Eight existing pipeline tests also pass, with the ninth skipped
because its optional lowering-plugin directory is absent. The new regression
uses explicitly selected existing section/machine plugins and the retained
C++ lifter from the previous batch.

Canonical data generation through this unified preparation path reproduces
all eleven recorded headers byte-for-byte on the pinned 1,031-root IR. Its
frozen sixteen-ID input is retained. The unchanged development image
(SHA-256 `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
Linux 7.1.8+) then executes the pointer/tag fixture using that emitted header:
six positive programs pass the stock verifier, their JITs each contain the
expected native sequence, and all 384 executions across four vCPUs pass.
The four negative cases remain rejected. LLVM is 18.1.3. This is bounded
primitive execution, not source-body substitution or a general proof.

Raw compiler data, host tests, source snapshots and guest output:
`results/q-kop-unified-data-20261005/`. The temporary image and VM filesystem
were removed after the run. No compiler semantics, descriptor data or kernel
code changed; no full codegen/admission/composed census was repeated.
Measured movement: **roots unblocked +0; no admission or composed-function
gain established**. The preceding canonical inventory and source acceptance
results are unchanged.

<a id="status-source-architecture-is-preserved-when-binding-asm-2026-10-05"></a>
## Source architecture is preserved when binding asm (2026-10-05)

An observed compiler defect let x86-looking asm in a module with an AArch64,
i386, BPF or unspecified source triple borrow the x86-64 MC catalog. The old
plugin reported all twelve sites in the regression fixture ready and emitted
eleven descriptor calls for each of those source triples. The retained minimal
AArch64 RDTSC reproduction also contains the incorrectly emitted descriptor.
This is host diagnostic evidence, not execution of foreign-ISA source.

C++ inventory now requires x86-64 source before matching these asm bindings;
its ordinary form record still retains every site. Lowering uses the source
architecture captured before retargeting the module to BPF, as intrinsic
lowering already does. This covers RFLAGS reads, INVLPG, CR reads and adjacent
current-CR3 reloads, RDSEED64, CPUID, RDTSC and RDTSCP. MC operand/encoding
selection and the eleven generated runtime headers are unchanged. The data
emitter still works without a source module. No Python code production,
verifier change, kernel change or descriptor was added.

All nineteen C++ generator/binding host tests pass. The new test retains all
twelve original asm calls and emits no descriptor call for each foreign or
unspecified triple; its x86-64 positive case retains twelve ready sites and
eleven calls. An initial placement of the source check inside the matchers
incorrectly observed the already-retargeted BPF triple. Its seven failing
host tests and pre-KVM codegen failure are retained; the final check uses the
saved source architecture instead.

The ordinary compiled fixture lowers 26 operations with zero unmapped sites,
passes the stock verifier, contains all fifteen expected native JIT patterns,
and passes 64 executions (sixteen on each of four vCPUs) in real KVM. CPUID
matches 256 native queries / 1,024 words, and the scalar cache-pointer negative
case stays rejected with -13. Guest image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
Linux 7.1.8+, LLVM 18.1.3. This is a bounded fixture, not BusyBox substitution
or a general proof.

Paired canonical inventories use the same matching-image ID table and the
pinned 1,031-root IR. Forms and readiness records are byte-identical; 893 roots
still have an unmapped form in their same-IR direct-call closure, 138 have
none, and 120 distinct blocking forms remain. Measured movement: **roots
unblocked +0; no admission or composed-function gain established**. No full
codegen/admission/composed census was repeated.

Raw reproduction, failed first attempt, final compiler/test output, paired
reports, source snapshots and guest output:
`results/q-kop-source-arch-20261005/`. The temporary image, VM filesystems and
initramfs were removed after execution; paired form/readiness TSVs compressed.

<a id="status-required-id-names-also-come-from-the-c-emitter-2026-10-05"></a>
## Required ID names also come from the C++ emitter (2026-10-05)

The remaining shell-owned descriptor list was the nine required baseline
operations. `emitBtfBindings` now emits their `core-btf-bindings.tsv` alongside
the optional MC-backed catalog. The discovery script reads that compiler
metadata instead of containing its own operation names. The baseline's
required-symbol lookup behavior is unchanged; no new ABI or verifier check
was added. An older supplied optional manifest without the companion core
file uses the C++ bootstrap's core list and retains its original optional
manifest. The [P/Q note](../../tools/componentizer/plan/koperation-data.md)
documents both files and this compatibility path.

All nineteen generator tests and the real whole-kernel preparation and
unified-build regressions pass. New pass-based discovery, bootstrap discovery
and discovery with the preceding recorded manifest all reproduce the same
29 matching-image IDs byte-for-byte. The eleven runtime headers and optional
binding manifest are unchanged. The new core file contains nine rows.
Python still only orchestrates tools, reports or tests; no removed generator
was restored, copied or called.

The pointer/tag fixture consumes IDs from this preparation path in real
four-vCPU KVM. Six positive programs pass the stock verifier and have the
expected native sequences; all 384 executions pass. The four negative cases
remain rejected (errno 13/13/13/22). The reused image is Linux 7.1.8+, SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
LLVM is 18.1.3. This is bounded primitive execution, not source substitution
or a general proof.

Fresh inventory of the current 1,015-root matching cohort
(`20261005-de109b8a1`) is compared with the preceding recorded inventory,
using the same lowering table and ID set. Forms/readiness are identical:
879 roots retain an unmapped form in their same-IR closure, 136 have none.
No full codegen/admission/composed census was repeated. Measured movement:
**roots unblocked +0; no admission or composed-function gain established**.
No source lowering, native descriptor data or kernel code changed.

Raw compiler/test output, emitted metadata, discovery comparisons, canonical
reports and guest output: `results/q-kop-core-catalog-20261005/`.
Temporary image, VM filesystem and initramfs were removed after execution;
paired raw TSVs compressed.

<a id="status-share-mc-catalog-encodings-between-lookup-and-emission-2026-10-05"></a>
## Share MC catalog encodings between lookup and emission (2026-10-05)

The C++ binder reparsed a reviewed ABI exemplar on every lookup with the
same opcode. `opcodeEncodings()` now encodes the twenty fixed exemplars once
per compiler process, retaining only names and bytes after their MC contexts
die. The opcode header/manifest and BTF manifest consume those same encoded
identities. Source instructions still go through the live MCCodeEmitter;
opcode/operand discrimination, unresolved-fixup rejection, native sequences,
proofs and source authority requirements are unchanged. This is compiler
catalog data, not a runtime instruction interpreter or execution cache.

A host diagnostic of 5,000 identical RDTSC lookups, including catalog
initialization, took 403.061 ms before and 1.92263 ms after. This is one
bounded host measurement, not an end-to-end compilation speed claim.
All nineteen existing generator/binding tests pass. All sixteen outputs
from the current matching canonical IR are byte-identical to recorded output,
including the eleven headers, both BTF manifests and intrinsic-site report.

The compiled intrinsic fixture passes the stock verifier in a real four-vCPU
KVM guest, runs sixteen rounds on each CPU (64 executions), and reports the
expected native matches for fifteen recipe kinds. The cache call with a
scalar address is still rejected (`CACHE_SCALAR_LOAD_RC=-13`). Linux is
7.1.8+, LLVM is 18.1.3, and the reused development image SHA-256 is
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
This is bounded primitive execution, not BusyBox source substitution.

Fresh inventory of the matching `20261005-de109b8a1` cohort reproduces the
recorded forms/readiness byte-for-byte. All 1,015 root form counts are
unchanged: 879 blocked and 136 clear, using the same recorded lowering table
and 29 matching-image IDs. No full codegen/admission/composed census was
repeated. **Measured movement: roots unblocked +0; no new admission or
composed-function gain established.**

Raw source snapshots, benchmark, tests, emitted data, canonical comparison
and guest output: `results/q-kop-catalog-encoding-20261005/`. Temporary image,
VM filesystem and initramfs were removed; raw form/readiness TSVs compressed.

<a id="status-remove-obsolete-optional-reports-on-directory-reuse-2026-10-05"></a>
## Remove obsolete optional reports on directory reuse (2026-10-05)

Two consecutive C++ data-pass runs reproduced a stale-report defect: after
generating 39 candidate rows, a run without candidate input left those old
rows in `candidate-opcodes.tsv`. The pass now removes only that report when
`P_X86_KOP_CANDIDATES` is absent or empty. The regression fails on the
preceding recorded plugin and passes with the fix, including unchanged
headers and retention of unrelated output files. All twenty host tests pass.

The newly pinned `20261005-4a73cdb32` canonical IR (992 executed roots) was
run through the data pass. Its eleven headers and four constant manifests
match recorded output byte-for-byte; the intrinsic-site report is refreshed
for the new IR. No cross-cohort admission comparison is made. The compiled
intrinsic fixture passes the stock verifier and 64 executions in four-vCPU
KVM; the scalar cache address remains rejected with load RC -13. Execution
uses LLVM 18.1.3 and the same Linux 7.1.8+ development image, SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.

This changes diagnostic-output lifecycle only. No source binding, native
descriptor or kernel code changed; no full codegen/admission/composed census
was repeated. **Measured movement: roots unblocked +0; no additional
admission or composed-function gain established.** Raw reproduction, failing
and passing regressions, current canonical data and guest output:
`results/q-kop-stale-report-20261005/`. Temporary image, VM filesystem and
initramfs were removed after execution.

<a id="status-keep-non-text-sections-out-of-bound-mc-sequences-2026-10-05"></a>
## Keep non-text sections out of bound MC sequences (2026-10-05)

The C++ encoder accepted `.section .data; rdtsc` and a push/pop-section
variant as the same ready opcode as text RDTSC. Those instructions are not
emitted at the source text callsite. LLVM MC's section callbacks now reject
non-default sections and subsections before binding; section conventions
must resolve them first. Ordinary `.text` and `.section .text` still encode
RDTSC. No source/IR text classifier or regular expression was added.

The new regression covers instructions and literal bytes in non-text
sections, an alternative executable section and subsection 1. All five were
accepted by the preceding recorded plugin; all five are rejected after the
fix. Both explicit-text cases pass, and all twenty-one host tests pass.
Fresh data emission on the matching `20261005-4a73cdb32` IR (992 roots)
reproduces all sixteen recorded files byte-for-byte, including eleven headers.

The compiled intrinsic fixture passes stock verification and 64 executions
in real four-vCPU KVM; its scalar cache address is still rejected (RC -13).
LLVM is 18.1.3; the reused Linux 7.1.8+ image SHA-256 is
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
No native recipe, source lowering rule or kernel code changed. No full
codegen/admission/composed census was repeated. **Measured movement: roots
unblocked +0; no new admission or composed-function gain established.**

Raw reproductions, failing and passing tests, canonical data and guest
output: `results/q-kop-section-encoding-20261005/`. Temporary image, VM
filesystem and initramfs were removed after execution.

<a id="status-preserve-explicit-relocations-in-mc-binding-decisions-2026-10-05"></a>
## Preserve explicit relocations in MC binding decisions (2026-10-05)

The C++ data encoder accepted `rdtsc; .reloc 0, R_X86_64_16, target` as
concrete RDTSC. An ordinary LLVM MC object records a relocation over the
instruction's two bytes, but MCStreamer's default relocation callback silently
discards it. Instruction-operand fixup checks do not see this directive. The
encoder now marks that callback unresolved and rejects the binding, without
classifying source text. The regression covers the directive before and after
the instruction and after literal bytes: all three fail against the preceding
recorded plugin and pass after the fix. All twenty-two host tests pass.

Fresh data emission on both plugins against the new matching
`20261005-c58c6a6dc` IR (1,016 roots, 113,133 traced calls) produces identical
sixteen files, including eleven runtime headers and 4,659 intrinsic rows.
No native recipe, source lowering rule or kernel code changed.

Two real four-vCPU KVM runs are retained. On the newly pinned image
(`3af13b1747d4a5442ed2bb6f5343b619b486f779b3327063bdb6525a4a56a472`),
the intrinsic fixture passes stock admission and matches all fifteen native
recipe kinds, but test-run returns -524 before any execution. This image has
`CONFIG_NET=n`, which selects the unsupported syscall test-run implementation.
The reused Linux 7.1.8+ test-enabled image
(`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`)
passes stock admission and 64 executions, sixteen on each CPU; the scalar
cache pointer remains rejected (-13). LLVM is 18.1.3.

Raw reproductions, ordinary MC relocation output, red/green tests, matching
canonical data and both guest logs are in
`results/q-kop-explicit-reloc-20261005/`. Temporary development image, guest
filesystems and initramfs files were removed after execution. No full
codegen/admission/composed census was repeated. **Measured movement: roots
unblocked +0; no new admission or composed-function gain established.**

<a id="status-preserve-source-fields-in-c-data-reports-2026-10-05"></a>
## Preserve source fields in C++ data reports (2026-10-05)

A valid multiline candidate was emitted as three malformed TSV rows; tabs and
quotes in an LLVM function name likewise corrupted its intrinsic report.
The C++ emitter now quotes fields containing separators or quotes, preserving
their full spelling for ordinary TSV readers. It adds no source/IR matching
rule. Both regression cases fail with the preceding recorded C++ plugin and
pass after the fix; all twenty-four host tests pass.

Fresh data emission against the matching `20261005-c58c6a6dc` IR (1,016 roots)
matches all sixteen preceding recorded files, including eleven runtime headers
and 4,659 intrinsic rows. No descriptor, proof or native byte changed. This
report-only change reran no KVM batch or full census; execution evidence remains
the preceding canonical admission/test-run -524 and the test-enabled image's
64 successful four-vCPU executions in
`results/q-kop-explicit-reloc-20261005/`.

Raw before/after reports, red/green tests and matching canonical output are in
`results/q-kop-report-fields-20261005/`. **Measured movement: roots unblocked
+0; no new admission or composed-function gain established.**
