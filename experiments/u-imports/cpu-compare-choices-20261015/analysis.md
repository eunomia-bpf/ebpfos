# Finite CPU-cache compare operands

The complete current U compilation class has **two functions**:
`try_release_thread_stack_to_cache` and `dup_task_struct`. A generic compiler
rule changes compilation **0 → 2**, with **zero newly admitted bodies** and
zero admission losses. [Counts](groups.csv), [individual verdicts](verdicts.csv),
[exact writer spans](fields.csv), [controls](controls.csv), [identities](identities.csv).
The largest U admission class remains the preceding ownership17 cohort; this
step does not remeasure it or credit a gain there. Its checked CPU input and
the two V-owned walk regressions retain their stronger checks.

Both original bodies select the two `cached_stacks` entries with an index
whose inferred signed range is 0..1. The old compare rule accepts only a
constant global displacement. The new C++ rule admits a complete inferred
range of at most sixteen indices, only when that entire range fits the
original source object. It dispatches at the source instruction to the
existing descriptor at each exact offset, and merges the observed old value.
Sixteen limits compiler expansion; it does not bound or truncate source
execution. A final default arm covers the last proven index. No array size
is treated as an incoming index proof. Unknown or excessive ranges still
refuse. Existing scalar operand, segment, instruction, CPU template and
stored-pointer checks remain. No new KOperation, kernel change, pointer
promotion, annotation or source NULL check is introduced.

The source-call traversal also needed repairing. A block split moves the
remaining instructions to another list; the old block-local early-increment
iterator keeps the old end. The first candidate stalled the assembly pass
at approximately 100 seconds/99.9% CPU and was terminated before KVM. The
final pass snapshots tracking handles to each function's source instructions,
including instructions a preceding lowering may erase or replace. Both final
complete pipelines finish. This is the existing GS traversal trap, recorded
in its existing lesson, rather than a verifier loop failure.

The paired pipelines use WK003254's frozen compiler **25490598d**, original
prepared input and per-root native definitions. Only the compare rule and
assembly traversal differ. The same matching L1 image has SHA-256
**c74a822dde6512173ccf0908a5109b1998287871f5b1df73550a9c0f347c8778**.
Both baseline compilations reproduce the actual `CMPXCHG64rm` requirement;
they produce no loadable object. The candidate emits both complete original
bodies. Their pre-load writer tables contain CPU fields 81964/4, 96976/8 and
96984/8. The last two are the actual cache elements, not a section-wide write
grant. All 32 finite-choice controls and all 20 previous compare controls pass,
including LLVM verification, payload/source-offset agreement and the old
instruction exclusions/repeated-pass identity.

One real four-vCPU, 4-GiB KVM guest loads both candidate originals on that
image. Its complete serial output reaches `CONTROL_COMPLETE`; neither
verifier log is truncated. **Neither original executes.**

- `try_release_thread_stack_to_cache`: body rejects at instruction **29**,
  `pointer store: stored value is not a BTF pointer`, 27 processed instructions.
  Its incoming parameter is independently checked as `mem_or_null(sz=72)`;
  the selected cache slot is a nullable BTF `vm_struct` pointer. A byte-memory
  input cannot become a stored BTF pointer merely by preserving its bits.
- `dup_task_struct`: body remains unchecked. The entry's actual typed current
  task cannot satisfy its fixed-memory writer interface: instruction **5**,
  `arg#0 fixed memory cannot erase typed write authority`, five processed.
  A valid source input contract and allocation/field obligations remain.

Thus this is a verified compilation repair, **not** an admission or BusyBox
execution gain. V retains pointer provenance; U continues the exposed typed
storage/input-contract obligations. The allocator stops are unchanged and
were not rechecked: `pcpu_next_md_free_region` scalar R0 access at76;
`pcpu_chunk_refresh_hint` native `pcpu_chunk` scalar-only pointee restriction
at35. No whole-image run was started.

Raw evidence is retained compressed in
`results/u-cpu-pointer-compare-20261015/`: both complete compiler arms,
original extracted inputs, actual native subsets, 52 host controls,
initial traversal interruption and unsuccessful initial `-lbpf` link,
final plugin, objects/writer tables and KVM command/serial/receipts. The final
build links the same installed `libbpf.so.1` used by WK's plugins. Source and
derived archives preserve the exact compiler inputs. After source/evidence commit **db67db0ce** was pushed, the archived two ELF
and writer hashes and all three changed compiler/test source files were checked
against the build. The sole **48,825,019-byte** U build was then deleted; raw
evidence remains (`cleanup.json.gz`). Annotations +0, total1. Containing WK acceptance pending.
