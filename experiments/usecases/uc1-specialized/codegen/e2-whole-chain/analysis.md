# E2: the private pread chain against matched stock, cohort one

This file reports the first five-boot cohort and its within-cohort
comparisons. The pooled two-cohort figure is in [headline.md](headline.md)
and is the number to quote.

## Question and the number

The maintainer's first use case asks for a kernel function specific to a
file and process combination, with a performance improvement. This report
answers with one paired ratio: a compiler-generated private `__x64_sys_pread64`
chain, published for one cgroup over a long-lived descriptor to a hot tmpfs
file, against unmodified stock Linux built from the same configuration.

**It does not beat 1.0.** In this cohort, five alternating boots, the
specialized chain over matched stock is 1.0512 in elapsed time, range
[1.0487, 1.1446], stock faster in all five pairs. A second independent
cohort of the same command measured 1.1393 and a third 1.0476, so the pooled figure
is **1.0512 [1.0151, 1.1501]** over five cohorts; [headline.md](headline.md) carries it as
the number to quote. This file keeps the within-cohort comparisons the
pools do not cover: specialized against its own generic arm and against
the same boot before publication. On process CPU
time it is 1.1333 [1.0667, 1.2000]. The specialized path is, however, faster
than its own generic arm: 0.9532 [0.8791, 1.0383], faster in four of five
pairs. So the constant-field transform removes work relative to the identical
chain without it, and the kernel it runs in costs more than stock by enough to
hide that.

| Comparison, per-boot median then median over five pairs | Ratio | Range | Pairs where the left arm is faster |
|---|---:|---:|---:|
| Specialized / matched stock, elapsed | 1.0512 | [1.0487, 1.1446] | 0/5 |
| Specialized / matched stock, process CPU time | 1.1333 | [1.0667, 1.2000] | 0/5 |
| Generic / matched stock, elapsed | 1.1873 | [1.1023, 1.1932] | 0/5 |
| Specialized / generic, elapsed | 0.9532 | [0.8791, 1.0383] | 4/5 |
| Specialized / generic, process CPU time | 0.9412 | [0.8947, 1.0588] | 4/5 |
| Published specialized / same boot before publication, elapsed | 1.0169 | [0.9321, 1.1485] | 2/5 |
| After restoration / before publication, elapsed | 1.0012 | [0.8839, 1.0194] | 2/5 |
| Specialized / ordinary `-O2` stock, elapsed | 1.1028 | [1.1013, 1.1994] | 0/5 |
| Specialized / ordinary `-O2` stock, process CPU time | 1.1333 | [1.0667, 1.2143] | 0/5 |

The last two rows are within one boot. Publishing the specialized chain made
no consistent difference to the same workload in the same kernel, and restoring
it changed nothing measurable: the private body and the Native body it replaces
are equally fast here. The between-boot specialized/generic gap of 0.95 is
therefore consistent with the substitution helping, but it is not separable
from boot-to-boot variation on this host.

## Setup and what ran

Fifteen boots in five alternating cycles, order rotated so each cycle starts
with a different arm. Each boot is one arm and runs the unchanged
`low-level file-read` workload three times in each of three stages: before any
publication, under the loader with `--cgroup /sys/fs/cgroup/selected`, and
after restoration. Stock boots run the same nine workload executions with no
loader at all. One workload execution is 1,048,576 `pread(fd, buf, 64, 0)`
calls on one `mkstemp` file in an explicitly mounted tmpfs, each byte-checked
(`checks=1048584` per run).

- Compiled arms: the isolation tree's Native image
  (`inputs/native.bzImage`, built 2026-11-10 03:41) with the arm package
  regenerated from the current `inputs/linked-ir.preopt.bc` in the same job.
- Matched stock: `trees/stock-isolation`, upstream `25c76bea85` exported with
  `git archive`, this configuration, Clang/LLD 18, full LTO, `-Os`. Its
  effective `.config` differs from the tree's only in `CONFIG_PAHOLE_VERSION`
  (131 against 125), `CONFIG_BPF_STACK_SHIFT=13` and the `CONFIG_EBPFOS*`
  family. So the eBPFOS Native build itself is `-Os`, full LTO, and the main
  comparison is like for like.
- Guests: four vCPUs, 2048 MiB, host CPU, `pti=off`, TSC retained and read
  back in every boot, cgroup2 mounted, tmpfs at `/tmp`.

Publication and restoration come from the loader's own receipt for each of the
three repetitions of each compiled boot: `publication_attempted` true,
`published` true, `restored` true, `returncode` 0, tier `trusted`, program ids
8, 18 and 28. All fifteen boots completed with the workload's own exit status
0 in every stage and no kernel fault. The ordinary verifier still rejects this
body (`unreachable insn 73764`, `-EINVAL`), so the tier is recorded as it is:
trusted, not verified.

## Work, as distinct from time

- File-system I/O per run, from `getrusage`: 0 blocks in, 0 blocks out, in all
  135 runs. The workload is tmpfs and the hot path is the page cache, as
  intended; this also confirms the numbers are not a disk measurement.
- Minor faults per run: 32 to 34, identical across arms.
- Retired instructions of the whole QEMU process tree, taken on the host with
  `perf_event_open` (`inherit=1`): stock 13.10e9 [12.84, 13.38], generic
  68.30e9 [67.25, 69.16], specialized 69.29e9 [69.18, 71.35]. Specialized over
  stock is 5.39 [5.17, 5.40]; specialized over generic is 1.014 [1.002, 1.046].
  These are per-boot totals, so they include boot and, in the compiled arms,
  admission and publication work; they bound total work but do not attribute it
  to one operation. Two facts they do support: the two compiled arms differ by
  about 1% in total instructions, and the compiled image's boot costs about
  five times stock's for the same wall time, which is where a support-build
  question belongs rather than in this ratio.

## Why the specialized body is slower: the code, not the copies

Private copies fell from 40.9 to 14.0 MB of code without moving the gap, so
copy volume is not the explanation. The machine code is. `bodies.py`
disassembles the same two images the boots ran and counts instructions by
class for the read and fork paths.

| Function | Native | Compiled | Ratio | Instruction classes that grew |
|---|---:|---:|---:|---|
| `__x64_sys_pread64` | 6 | 47 | 7.83 | loads +13, arithmetic +12, control flow +9, compare/test +4 |
| `rw_verify_area` | 28 | 62 | 2.21 | loads +13, arithmetic +10, compare/test +4, control flow +4 |
| `vfs_read` | 116 | 181 | 1.56 | loads +38, arithmetic +11, control flow +10, compare/test +3 |
| `shmem_file_read_iter` | 147 | 191 | 1.30 | loads +29, compare/test +5, arithmetic +3, barrier +1 |
| `dup_task_struct` | 97 | 143 | 1.47 | loads +18, arithmetic +15, compare/test +7 |
| `copy_process` | 851 | 1013 | 1.19 | loads +102, arithmetic +54, compare/test +11, control flow -7 |

The names differ in one class everywhere: ordinary loads, with arithmetic and
branches to feed them. The disassembly of `__x64_sys_pread64` shows what they
are. Native is six instructions: four `pt_regs` loads and a tail jump into
`ksys_pread64`. Compiled is 47, and 35 of them are four identical copies of a
seven-instruction sequence per argument offset:

```
movq $-0xa00000, %r10 ; movq %rdi,%r11 ; addq $0x38,%r11 ; subq %r10,%r11
movabsq $0x800000a00000,%r10 ; cmpq %r10,%r11 ; ja <load> ; xorl %ecx,%ecx
```

That is a bound test on each `(struct pt_regs *)` argument offset before the
field load, with a zero result when the test fails. These are the stock JIT's
probe-load range tests in that historical cohort, not required entry-ABI or
replacement checks. Their repeated emission helps explain why
the shortest function in the chain has the largest ratio and why the
already-large `copy_process` has the smallest. The transform itself is not the
cause: the same body without the constant-field substitution is 4% slower
again, and inside one boot publishing the specialized body changes nothing
measurable, so it costs about what the Native body it replaces costs. The image
frame around it costs the rest.

`tools/aot/compare_bodies.py` on the same images agrees for the special
instructions and clears the classes the audit suspected: 2,713 functions in
10,477 entries, 84 functions and 215 entries whose privileged, ordering, port
and trap instructions differ from Native (mostly `mfence` as a locked
exchange, `ud2` merges, `int3` padding), zero duplicated global definitions, and
uneven patch-table records in 111 functions for `.orc_unwind_ip` and 15 for
`__ex_table`. None of those is a hot-cache read.

## Limits

- The host is shared. Cycle 0 and cycle 4 carry the two large elapsed ratios
  (1.1446 and 1.1377); cycles 1 to 3 sit at 1.049 to 1.051. The median and the
  full range are both reported, and no pair was dropped.
- Guest hardware counters do not exist here: the isolation kernel prints
  "unsupported CPU family 6 model 183 no PMU driver, software events only", the
  host runs KVM with `enable_pmu=N`, and no `perf(1)` is installed. Counts are
  host-side totals, as described above.
- The second stock line is unmodified upstream at the kernel's upstream
  default, `CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE=y` with full LTO, same source
  and configuration (built in 368 s, effective config checked).
  Specialized is 1.1028 against it in elapsed time, [1.1013, 1.1994], stock
  faster in all five. That is a wider gap than against `-Os` stock, so the size
  optimization is not what closes it: the specialization has to pay for the
  support image, and pays slightly more against a faster baseline.
- The scope covers `__x64_sys_pread64` for one cgroup. Selection itself is the
  cgroup rule the loader already implements; per-file and per-process selection
  with an unchanged peer is the next measurement, not this one.

## Evidence

Raw: `TREE/raw/specialization/measure/os-20261110/`, with one directory per
boot holding `rows.json`, `instructions.txt`, `launch.sh`, `publication.json`
and the guest's own outputs. `measure.csv` (135 rows), `measure-summary.csv`,
`measure-pairs.csv` and `counters.json` sit beside them. Queue jobs 262
(failed on a call shape), 271 (failed reading the receipt) and 273 (this
cohort); the two failures are retained with their logs.

Run status: measured against matched stock. Hypothesis tested: the private
chain beats stock on this workload. Result: not on this image, by 5%.


## Per-object constructor controls, 2026-11-13

The next candidate fuses Linux's scalar-read adapter with its selected file's
iterator method. Its assumption must describe the final callback, since a
rebound file-operations table has a different address while keeping that
callback. The existing version constructor now substitutes pointer fields
through an offset path and accepts a named function value. It replaces uses
of the final load while retaining the original loads, including volatile
loads. It adds no generated call-path guard.

On the network configuration, job 575 ran the selected, foreign peer,
rebound-table and volatile fixture on the host and in KVM against the sole
Native kernel ea190d02c. Both original and transformed executions passed.
The same job's fixed source-invariants sample returned all 26 expected
verdicts, including its negative controls. Job 576 passed 14 focused host
cases in 97.18 seconds, including actual BPF emission with upstream greedy
and PBQP allocators. PBQP initially lacked its linked registration; the fix
uses LLVM's own LinkAllCodegenComponents header. The final constructor and
allocator commits are 1d50f77f98, c1e9cf6f63 and 1754ba012a.

The read-method code-quality probe stopped before emission because it read
only the first preparation-table shard. The shared read_tiers reader fixes
that lookup; job 578 is its pending execution. These results establish
fixture behavior and focused compiler compatibility. They establish neither
a normally verified Linux replacement nor live per-file publication nor a
paired performance gain. Final use case 1 remains on the file systems
configuration against that configuration's own Native. The later mainline
pin bf15e597d was integrated during publication; these KVM controls used the
earlier kernel explicitly recorded above.

## Read-method construction and normal admission, 2026-11-13

The question is whether read-method body growth can be reduced before the
file systems configuration's final paired comparison. These focused runs use
the network configuration's sole Native kernel ea190d02c. They reuse its
prepared IR, shared compiler and existing unit pipeline, without rebuilding
Source for the allocator comparison. Both upstream allocators run in parallel.

| Original read method allocator | BPF instruction slots | Frame loads / stores | Frame bytes |
| --- | ---: | ---: | ---: |
| greedy | 150 | 14 / 9 | 64 |
| PBQP | 166 | 33 / 14 | 72 |

Job 579 establishes that PBQP worsens this method's static code metrics. The
production allocator stays unchanged. Frame accesses include locals as well
as spills, and BPF slots are neither Native x86 instructions nor measured JIT
latency.

The next construction captures Linux's existing new_sync_read through the
current fs/read_write.c Kbuild recipe, retains that static definition with the
existing source-declaration frontend, and composes it with the shared shmem
Source unit. The constructor substitutes only the final read_iter callback in
the specialized arm. Current BTF gives file.f_op offset 8 and
file_operations.read_iter offset 40. LLVM removes the temporary kiocb from
the specialized source; the iov_iter still survives calls to external copy
and zero helpers. The generic adapter has 87 BPF slots and an 88-byte frame;
the specialized root has 179 slots and a 104-byte frame, plus three private
subfunctions recorded in read-method-results.csv. The two arms have different
actual method bodies; this is a compilation result, not a speedup.

The existing component packager creates the operations marker; the existing
rt_component_version API resolves shmem_file_operations.read from the Native
BTF as a table-only callable, including its originally NULL slot. Jobs 583–585
run the two ordinary load attempts in parallel guests, with no trusted retry.
In the final old-kernel sample, both prepare the table binding successfully
and both normal loads return -13. The unmodified adapter uses its original
source conditions; the specialized arm inherits only facts extracted from
the unchanged adapter and shared original method. Generic reaches 49 verifier
instructions before a scalar pointer-read refusal; specialized reaches 13.
The emitted read-method source assumptions describe field paths under the
original iocb argument; inlining changes the adapter's argument paths. The
current fact mechanism retains only matches, so it does not establish the
missing transformed read permissions. Further diagnostics must distinguish
this boundary from the kernel-address-word relaxation already committed by
VERIFIED but absent from these guests.

These candidates have not executed their new method bodies in Linux, been
published live, or produced a paired timing. A new-kernel fixed sample belongs
to CONFIGS. The next body-growth subset exposes the whole configured iterator
implementation translation unit to the same LLVM composition, to test whether
the remaining iterator state and dispatch disappear. Final ordinary admission,
every-file correctness and paired measurements remain on the file systems
configuration against its own Native; the whole-image headroom threshold
does not substitute for the sparse method's measured generic cost.

Exposing the complete configured lib/iov_iter.c translation unit removes the
remaining local iterator object, but grows the specialized root from 179 to
377 BPF slots and from 104 to 112 frame bytes (job 587). It provides neither a
static size improvement nor a measured performance gain. A focused upstream
Os versus O2 comparison of that same source is queued separately; the default
production compiler is unchanged. Job 590 repeats normal loading with the
updated sole Native kernel 9cd6d3bb6. Generic still refuses a scalar read after
49 instructions, and the iterator-fused specialized arm after 9. Neither
executes or publishes the new method body.

The new-pin fixed sample first failed before KVM because an expanded fixture
set applied an entry-only metadata assertion to a read now located in its
callee. Its expected vector also omitted the added guarded original, and
the byte-swap negative lacked a C pointer cast. Commit badc75c470 repairs
those fixture defects without weakening negative expectations. The repaired
sample (job 588) reaches KVM: 31 of 33 actual verdicts match. The full-width
address-copy and address-add positives, cases 27 and 32, still reject; every
negative matches. Their complete traces show option B followed by option A's
probe-safe scalar read outside the nominal BTF field view, then refusal of
the loaded word's dereference. In check_ptr_to_btf_access, that read sets the
existing probe_scalar flag, while option B has already promoted the source
pointer's trust. The later address-word marker requires PTR_UNTRUSTED on the
saved source type and therefore loses this origin. The proposed generic
relaxation is to retain the same full-width component read's address origin
when the existing probe_scalar flag is true, as well as when the saved source
is untrusted. All width/copy negative controls remain. Kernel/probe changes
remain with VERIFIED under the maintainer's 07:40 instruction; these runs
establish a reproduced refusal and its traced condition, not a validated fix.


### Read-method execution and protocol-loop relaxation, 2026-11-13

The question is whether the smaller scalar-read adapter can pass the ordinary
verifier and execute only for its selected files, before measuring its cost.
These are focused network-configuration diagnostics on the one Native base;
the final performance comparison remains on the file systems configuration.
Guests have four vCPUs and 3 GiB. The controller creates patterned 16 KiB
files and compares byte contents, return lengths, errors and file positions.

| Queued job | Sole kernel | Focused result |
|---|---|---|
| 592 | 9cd6d3bb6 | Iterator-fused O2 and Os both 377 BPF slots / 112-byte frame; abandon this size route |
| 593 | 6d231fed4 | Existing fixed source sample 33/33 matches; generic ordinary load accepts; specialized retry loop refuses |
| 596 | 9bb7e9627 | Expanded fixed source sample 38/38 matches in real KVM; subsequent exercise stops at observer compilation |
| 597 | 9bb7e9627 | Generic ordinary verified load, live per-file publication and every exercised correctness case pass; specialized refuses unknown#2608 |

Kernel commit 9bb7e962787db5fd1517c3a69bafa976b036689a extends the existing
option E protocol-state coverage route to compiled definitions. It retains
the same SCC, state-equality, memory and resource obligations and assumes
Native protocol progress; it adds no runtime counter or guard. The existing
untagged protocol-loop fixture supplies five new cases in the existing fixed
sample: producer-driven and balanced ring-buffer loops accept; out-of-bounds
access both inside and after the loop, and a leaked ring-buffer reference,
reject. All prior 33 expected verdicts remain. The 38-case passing sample
preceded the kernel/shared-compiler publication. Jobs 594 and 595 stopped
before KVM on missing fixture include paths; 596 passed that sample but its
optional exercise then stopped on the observer's missing compile-only flag.
Those host fixture defects were fixed without changing expected verdicts.

Job 597 uses the smaller adapter: generic new_sync_read has 87 BPF slots and
an 88-byte frame; specialized has 179 slots and a 104-byte frame. Generic
loads at verified tier 0 through the ordinary component-version API. A real
BPF observer witnesses entry to the new JIT for a selected file; existing
and foreign files remain on Native, and readv retains its original method.
The 81 length/offset combinations include negative offsets and EOF. Sequential
read position, full/partial buffer faults and a pipe peer also agree. Detach
leaves a late-opened file Native while selected files retain their version;
an inherited selected descriptor still reads correctly after closing the
owner's version handle. The observer closes before any optional timed work.
This run disables paired timing and establishes execution and scope behavior,
not a speedup or a proof covering every possible Linux input.

The specialized arm now passes the earlier retry-loop point and stops at
`invalid func unknown#2608`. Offset 2608 is a retained native-sequence record,
not a Linux helper ID. Its actual x86 bytes decode as
`lock btsq $0,(%r15); setb %dil; movzbl %dil,%edi`, with read/write/clobber/
scratch masks 512/2/128/0 and no allocated metadata besides text. The existing
scalar RMW model already covers bit-test operations; a fuller state trace
must distinguish a matcher refusal from an input memory-capability refusal.
No specialized method has executed or published yet. Neither these network
results nor the earlier whole-image 18.473% headroom threshold establish the
file systems configuration's sparse generic cost. That cost and the paired
Native comparison remain required.

Raw evidence is retained under TREE/raw:
`verified-source-controls-20261113T195715Z/{receipt,verifications}.json`,
`specialization/read-method-backends/20261113T200128Z/adapter/`, and the
corresponding `steps-usecase-*` directories. TREE is the sole persistent
`/workspaces/store/trees/edit-loop-native`. The generic load.csv contains
all 12 passing checks and successful publish/detach; specialized load.csv
records -22. The source-controls receipt is an admission result, while the
overall 596 job remains failed because its later observer build failed.

Job 598 adds a controller-only detailed-log option and repeats the two
ordinary loads in parallel. Generic again passes all live checks. The
specialized trace reaches the same bit operation: filemap_get_entry returns
void *, native_prototype_pointer_result marks a void pointee as an unknown
scalar, and the unchanged result moves from R0 to R9. On the non-value,
non-NULL branch, R9 is still a scalar when the atomic sequence is visited.
The RMW model permits typed kernel memory, but excludes this scalar before
its ordinary access path. This identifies an opaque Native pointer-result
boundary; it does not justify treating arbitrary scalar values as writable
objects. Source-derived pointee information or another existing generic
pointer contract is needed, including write authority and negative controls.
The 64 KiB detailed log fills, so this diagnostic load returns -28 while
retaining the underlying unknown#2608 and final verifier statistics; job
597's compact log remains the admission errno -22. The detailed option is
disabled again for subsequent work and for timing. Raw trace:
`TREE/raw/specialization/read-method-backends/20261113T201315Z/adapter/`.


## Per-file direct-call boundary, 2026-11-14

Job 600 retained ordinary method boundaries instead of inlining the tmpfs
callback into the scalar adapter. This emits 85 BPF instruction slots with
an 88-byte frame, against generic's 87 slots and 88-byte frame. The changed
IR calls the external Native `shmem_file_read_iter` directly; its package
imports no private callback body. These are network-configuration code-size
diagnostics, not file systems performance figures.

The generic arm again loads at verified tier, publishes per object, and
passes all 12 scope, byte/error and lifetime checks. The fused specialized
arm still returns -22 at the recorded atomic operation. The smaller direct
boundary arm returns -13 after four instructions: its unchanged GS-based
current-task result in R5 is nullable at the first task-field load. The
original source-fact transport represented neither the inline assembly
result nor its integer-to-pointer conversion, so this use lost its original
unchecked-source precondition. This is distinct from the sixth-register
JIT destination repair below. No specialized body executed in job 600.

The existing source-path matcher now represents the unchanged assembly
expression, signature, operands and integer-to-pointer conversion. Parallel
host diagnostics retain equal original/unchanged facts while changed
instructions, changed operands and narrowed addresses do not borrow the
original fact. Readback of the actual generic and direct-boundary modules
also records the same current-task origin. This establishes source-fact
transport only; queued fixed verifier controls and live execution remain
required. Raw job-600 evidence is under
`TREE/raw/specialization/read-method-backends/20261114T064529Z/adapter/`;
source-origin diagnostics are under
`results/usecase-source-asm-origin-20261114/host-origin-facts/`.

## Existing sixth-register allocation, 2026-11-14

Question: can the register allocator reduce frame traffic by using the existing
sixth native argument register as a volatile temporary in source ABI functions?
The shared modified LLVM18 BPF backend already models R12/W12, its native R9
mapping, call clobbers and calling convention. Commit8a9b73b31e removes its
permanent reservation only for functions with a DISubprogram and the existing
`ebpfos.source.value-abi` record. Ordinary BPF keeps the reservation. Kernel
d1fea2e4da allows that existing register as a native-frame probe-load result,
using the existing exception-register mapping. These changes add no emitted
runtime instruction or verifier-driven instruction rewrite.

Setup: isolation tree, mcpu v4, shared compiler built06:23UTC on the pinned
kernel. Queue817 rebuilt the sole Native/tools and passed the fixed38 controls
(actual verdicts match all38 expectations), raw
`TREE/raw/verified-source-controls-20261114T062336Z/receipt.json`. Queue821 ran
66 compiler diagnostics on33 retained compiled units selected from the read
entry's own `entries.json` origins. That currently retained record names159
origins; it is a distinct static cohort from the earlier198-name report.
All66 compilations completed. Object bytes used anonymous memory, while MIR
and outcomes were retained under
`TREE/raw/attribution/20261114-r12-chain/register-pressure/`.

| Variant | Definitions explicitly using R12/W12 | Frame stores | Frame loads |
| --- | ---: | ---: | ---: |
| Existing source ABI, candidate allocation | 5 | 61 | 58 |
| LLVM debug-stripped reservation control | 0 | 75 | 77 |

The main static changes are `iov_iter_zero` (stores25to15, loads21to8),
`vfs_read` (stores17to13, loads3to1) and `shmem_get_folio_gfp` (loads37to33).
`xas_find` and `map_id_range_up` also use the additional volatile register.
These names describe measured definitions; no optimization selects them by
name. The complete per-definition results are in [register-pressure.csv](register-pressure.csv).

Limits: MIR frame accesses include locals as well as spills. Debug stripping
retains the old reservation but can also change debug-derived contracts, so
this control is not a claim of isolated Native runtime improvement. The
`filemap_read` diagnostic keeps54stores/31loads and uses no new temporary;
its eight R12 mentions are call clobbers, not allocations. Debugger observation
confirmed that the new predicate actually succeeds there. The active compiler
is the shared global toolchain installed into `TREE/compiler`; an older
`TREE/toolchain/native-BPF` directory is not its source input.

The static allocation and fixed sample were established at this stage. The
following sections report subsequent execution controls. The matched AOT
rebuild, `compare_bodies.py`, and ten pinned alternating Native/compiled
workload pairs remain pending; historical workload ratios remain unchanged.

### Native register execution, 2026-11-14 07:07 UTC

After the KOperation restoration, kernel735ea92c6c retains the conditional
sixth-register allocation. Queue823 passed the owner worker/source/frame
controls (38 source expectations; native-frame size40to40). Queue824 then
passed the source sample and the existing NativeSequence fidelity runner on
the sole rebuilt Native image. Its retained receipt is
`/workspaces/store/queue/job-824/trials/1794639653824948521/receipt.json`;
the execution data is `TREE/raw/kops-fidelity-perf-r12-restored-20261114/`.
The source fixture commit is40e4dfa633 (rebased from a477c0dd76).

All110 source definitions completed1024 inputs in each of two existing runner
modes, enabled0and1: 225280 comparisons, zero mismatches. Each input compares
return value, the complete input/output memory, preserved CPU registers, x87
stack position and the interrupt-enable flag. Of220 summaries,122 used the
ordinary verified tier and98 the trusted tier; passing these execution checks
does not promote a trusted program to verified admission. The complete220-row
result is `experiments/perf/attribution/native-register-results.csv`.

The new register_pressure definition has encoded BPF R12 operands at instruction
slots14,15and18 in the actual compiled fixture; both runner modes each complete
1024 inputs with zero mismatches, through the trusted tier. This establishes
execution of a definition that allocates the extra volatile register and
contains a declared native R9 clobber. It does not assert a live value surviving
a declared clobber. The register_call_pressure definition likewise completes both modes
through the verified tier, with a C callback that deliberately clobbers R9.
Its actual allocated BPF body contains no R12 operand, so this case checks
indirect-call preservation but is not evidence of an R12 value live across a
call. The allocator is expected to treat that register as caller-saved.

Module load and comparison exit codes are0. Module unload returns1 and logs
Function not implemented: this Native configuration does not support unloading.
The guest lifecycle ends with the runner; the unload result is retained rather
than treated as successful cleanup. These tests do not establish fault recovery
for a probe whose destination is R12, or whole-image workload equivalence.
The compiled image still predates this Native rebuild. Matched AOT body
comparison and ten alternating pinned Native/compiled pairs remain pending;
these execution counts add no new workload speed ratio.

Configuration identity: queues823and824 ran with CONFIG_EBPFOS_KOPERATION
unset. KOPS discovered that the allnoconfig rung excluded its default and is
rebuilding the sole pair with the option explicitly enabled (queue825).
The results above establish the actual disabled-option Native run; they do
not establish the forthcoming enabled-option image or its paired performance.

### Sixth-register probe recovery, 2026-11-14 09:17 UTC

Queue832 passes on the KOperation-enabled Native configuration built by825.
The latter's fixed38 receipt has actual==expected for all38 outcomes, at
`TREE/raw/verified-source-controls-20261114T071813Z/receipt.json`. Its AOT
stage failed during export, so that successful source control is distinct from
a completed matched image or a performance result. The tested Native kernel
is735ea92c6c, with bzImage modification time07:17:49UTC and SHA256
`ef4faf58ae4fb030c2467adc5bca482e36396d50fb40c0875c89bb68d7547dfd`.
The shared checkout subsequently advances independently; it is not the identity
of the image used for this execution control.

The final fixture b4c77ac474 reads one kernel-supplied address word, preloads
R12 with minus one, then loads through that address into R12 and returns it.
Input uses ordinary MEM/MEMSX operations and the existing nonnull/untrusted
argument contract. The test module inspects the actual internal instruction,
native-frame status and exactly one exception entry before executing; a plain
load cannot pass that check. This adds no compiler, verifier or JIT policy.
The public translated-instruction API sanitizes PROBE_MEM back to MEM, so
that API alone cannot establish exception coverage.

| Load form | Valid-address cases | Guard-page cases | Mismatches |
| --- | ---: | ---: | ---: |
| Unsigned8 | 1024 | 1024 | 0 |
| Unsigned16 | 1024 | 1024 | 0 |
| Unsigned32 | 1024 | 1024 | 0 |
| Unsigned64 | 1024 | 1024 | 0 |
| Signed8 | 1024 | 1024 | 0 |
| Signed16 | 1024 | 1024 | 0 |
| Signed32 | 1024 | 1024 | 0 |

All14336 comparisons pass against Native copy_from_kernel_nofault, including
zero initialization after a real vmalloc guard-page fault, continuation, full
return width, preserved registers, x87 stack position and interrupt-enable
state. Each load is admitted through the verified tier and has a JIT body.
The same job repeats the110 source definitions in both runner modes:225280
comparisons, zero mismatches. Module load and comparison return0; unload
still returns1 with Function not implemented and is retained as a limitation.

Raw: `TREE/raw/kops-fidelity-perf-r12-probes-address-20261114/`; queue receipt
`/workspaces/store/queue/job-832/trials/1794647811957569660/receipt.json`.
`experiments/perf/attribution/native-register-probe-results.csv` keeps all four
attempts' source comparisons, the final probe-load/paired observations and
attempt outcomes. Earlier829 submitted internal-only probe opcodes and was
rejected before execution;830/831 admitted plain direct parameter loads but
failed the fixture's probe assertion. Their fault cases never executed. Those
failed attempts and the dependency-skipped826 remain in raw storage.

This closes focused JIT destination recovery coverage, not whole-image workload
measurement. A matched rebuilt AOT image and protected boot are still required
before own-body comparison and ten alternating pinned Native/compiled pairs.

## File systems per-file read method, 2026-11-14

Job 604 completes the fixed source sample: all 38 actual verdicts match the
unchanged expected verdicts, with the five origin comparisons inside the
existing source control. Generic and direct-boundary versions load normally
at verified tier, publish per object and pass all 12 recorded checks,
including the direct JIT witness, excluded old/foreign/late files, byte/error
comparisons and retained-file lifetime. The fused version still refuses -22
and has no execution or timing result. Direct-boundary retains the Native
callback; it does not compile that callback's whole private chain.

Five alternating cycles give selected/Native median 1.004531
[0.921733,1.022620] for generic (faster in1/5), and 1.000622
[0.974027,1.005973] for direct-boundary (faster in2/5). Both measured arms
report zero workload errors and equal byte checksums. Each has its own
same-boot Native descriptors; their separate guests' absolute times cannot
be divided to isolate a specialization effect. These ranges are five cycles
in ONE boot per arm, not independent-boot confidence intervals. The candidate
does not establish a gain over Native.

The sparse generic threshold is nominally 1-1/1.004531=0.4511% of compiled
time. Its spread crosses Native, so this is a pilot estimate, not a stable
positive overhead. The 18.4733% whole-image threshold does not apply. Real
application Q2/Q3 now take priority; this is constructor/measurement evidence,
not a database result or a conclusion that all specialization is unprofitable.

## Isolation configuration method control and stale tool, November 15

Job 1001 exercises the existing constructor on the current isolation Native
base, with AUTOBIND disabled. It reuses the same configuration and controller;
three arms run in parallel, each with its own same-guest Native descriptors.
All three load normally as verified and pass all twelve recorded functional
checks, including entry engagement, foreign/old files, readv, offsets/EOF,
buffer faults and retained-handle lifetime. This supplies bounded file-table
route evidence; it does not establish a live update of an already-open old
Native file or a large-application gain.

| Arm label in raw | Root BPF slots | Stack bytes | Selected/Native median | Full range |
|---|---:|---:|---:|---:|
| generic | 87 | 88 | 1.028691 | 0.867661–1.131172 |
| specialized | 87 | 88 | 0.821241 | 0.811324–1.114360 |
| specialized-boundary | 87 | 88 | 1.010884 | 0.997793–1.020952 |

These are five alternating windows in one boot per arm, not ten independent
boot pairs. Every recorded workload error is zero. Crucially, the selected
field assumption did not run: no ASSUMED_FIELD appears, LLVM's root comparison
is equal and all three emitted root instruction byte sequences are equal.
The favorable second row therefore establishes no specialization effect.
Keep all of these observations as a generic-equivalent constructor control.

The installed `compiler/version-object` was dated November 12, predating the
November 13 nested-field implementation 1d50f77f98. The canonical
`special-codegen-probe` target depended on `tools` but omitted its separate
`version-object` prerequisite. Commit 0d70b57c2b adds that existing dependency
for every invocation, with no compiler policy or runtime check. Follow-up
1003 passes the existing selected/peer/volatile/nested host and KVM controls
in 9 seconds and the unchanged 38-verdict source sample in 286 seconds.
Its refreshed method probe completes, but its arm results fail: generic and
direct-boundary load normally as verified, then fail the selected-entry
observation; the fused arm rejects normal load with -13. Thus no arm earns
timing or improvement credit. Field substitution now changes the emitted
root: generic has 87 slots/88 stack bytes, fused 183/104 plus three private
helpers, and direct-boundary 85/88. Diagnostic command completion is not
successful admission or execution. Raw remains at
`TREE/raw/specialization/read-method-backends/20261115T062333Z/`.
The source-control receipt is
`TREE/raw/verified-source-controls-20261115T062318Z/receipt.json`.

Raw for 1001 is
`TREE/raw/specialization/read-method-backends/20261115T060409Z/`: per-arm
compiler inputs/logs, results.json, admission.json and guest records remain.
No historical result or performance benchmark is changed.

Raw remains on will: TREE/raw/specialization/read-method-backends/20261114T115014Z/.
Result metadata records configuration03-filesystems, kernel23fc2d8d2d,
parent03a1e071bb and originals from the current original-methods package.
The fixed sample is TREE/raw/verified-source-controls-20261114T114949Z/.
This extract moves through Git; all original raw data remains in will.

## Native metadata and execution route diagnosis, November 15

Jobs 1010 and 1013 use the isolation Native base, kernel 6768d7f827, the
unchanged three constructor variants and parallel four-vCPU guests. The
canonical probe also omitted its consumed native.btf and callable-symbol
prerequisites. Commit b99a48fdcb names their existing make edges. BTF was
older than native.vmlinux (04:56 versus 06:22); it refreshes at 06:41. Both
fixed source samples match all 38 expected verdicts. Refreshing metadata
does not resolve the constructor failure.

| Arm | Slots / stack bytes | Normal load | Observed selected entries | Timing |
| --- | --- | --- | --- | --- |
| generic | 87 / 88 | verified | 0 | unavailable |
| fused | 183 / 104, plus three helpers | rejected, -13 | unavailable | unavailable |
| direct boundary | 85 / 88 | verified | 0 | unavailable |

The controller now retains actual counts rather than only the assertion
result. Both existing/foreign and selected reads observe zero entries in
the two normally loaded variants. The actual kernel.config and build/.config
have AUTOBIND=y. The object-file routing hooks are compiled only with that
option disabled. The configuration log for the preceding Native rebuild,
steps-btf-modules-20261115/config.log, invokes config without the extra
per-object fragment; its requested configuration was written at 06:10:58.
This identifies a route/configuration difference from successful constructor
control 1001, rather than evidence that these reads execute the new body.
CORE, which owns configuration order, received the exact evidence; USECASE
changes no configuration.

The existing optional instruction trace is exposed through a diagnostic CLI
option, leaving the tracked benchmark configuration unchanged. In 1013 the
fused rejection is instruction 278, atomic64_fetch_or at a scalar address
in the private shmem_get_folio_gfp flag path. The terminal reason is unknown
alignment for an eight-byte access. The verbose 64 KiB buffer also returns
ENOSPC (-28); the normal stats-only run 1010 returns -13. Both raw logs
remain. This is a verifier limitation, not execution or speed evidence.
The constructor now records all parallel guest verdicts before propagating
a failing guest status to make; 1013 correctly reports failure in the queue.

Raw: TREE/raw/specialization/read-method-backends/20261115T064200Z and
20261115T064549Z. Results retain all three arms. The favorable old 1001
generic-equivalent timings retain their original limited interpretation.
The large-application Native-first gain remains open, as does switching an
already-open file during its run. No performance result replaces the prior
complete ten-pair isolation measurements.
