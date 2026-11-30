# Boolean dispatch hints on the BPF backend

**Question:** Does the Boolean target-0 guard from the preceding
[native control](../native-dispatch-boolean-hint/analysis.md) retain branch weights,
change generated BPF/JIT code and admit through the unchanged stock verifier?

**Setup:** Six small entries: the original eight-case switch (`tree`), an
unhinted `selected == 0` guard followed by the same switch (`guard`), and that
guard with `__builtin_expect_with_probability(..., 1, 0.890625)` (`hint`). Each
has either eight inline recurrence bodies or eight bodies calling a shared
8-step helper. Counts are masked to 0–127; unsigned 64-bit updates wrap and
write the volatile observation field on every step. Each entry processes
256 records and writes their summed results. This is a dispatch fixture,
not extracted Linux functions or a fix for WK failures.

Clang **18.1.3**, `-O2 -g`, BPF `-mcpu=v3`; entries also use
`-fno-jump-tables`. Bodies compile once per style to LLVM IR, then link with
all six entries and one actual global data structure. Ordinary `llc-18`
emits the combined object. Individual entry objects expose text and call/data
relocations before linking. Native C builds use the same sources, ordinary
`-O2 -g`, the same entry flags and one common body object per style, without
LTO. The C++ harness uses the libbpf C API and
`/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a`.

One real KVM guest, one CPU and 4 GiB, boots the existing canonical image
in place: **Linux 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026, x86-64**.
Each load selects one entry from the combined object. Its ordinary raw
`sys_enter` attachment runs on `getpid`; all other syscall numbers return.
The verifier/JIT and their budgets are unchanged. Public program information
supplies translated instruction slots, JIT bytes, per-function addresses and
lengths. Complete emitted verifier logs and public code dumps are retained.
The transport imports only the existing WK guest helper; no whole-image work
or product/kernel edits are involved.

**Result:** All six programs admitted, without reaching a limit. All
**144 batches** matched the independent C++ single-step arithmetic oracle:
72 BPF and 72 native C batches, 256 records each. These cover counts 0, 15,
112 and a mixed 0–127 sequence, with four seeds (0, 1, all ones and a fixed
constant), and distributions uniform (32 records per target), hot0 (228 for
0, four for each other target), and hot7 (the same counts with 0/7 swapped).
Each check compares the result sum, last observed value and unchanged input
records. These bounded checks do not establish every intermediate store,
fault behavior, concurrency or Linux-source equivalence. No cycles were timed.

| Body style | Dispatch | Loaded BPF slots | JIT bytes | Entry JIT bytes | Processed instructions | Total states | Peak states |
|---|---|---:|---:|---:|---:|---:|---:|
| Inline | Tree | 636 | 3,778 | 234 | 39,602 | 2,410 | 232 |
| Inline | Guard | 636 | 3,778 | 234 | 39,602 | 2,410 | 232 |
| Inline | Hint | 636 | 3,774 | 230 | 31,111 | 2,166 | 240 |
| Shared | Tree | 480 | 2,741 | 234 | 36,941 | 2,413 | 232 |
| Shared | Guard | 480 | 2,741 | 234 | 36,941 | 2,413 | 232 |
| Shared | Hint | 480 | 2,737 | 230 | 28,450 | 2,169 | 240 |

The processed-instruction limit is **1,000,000** throughout. The hint saves
**8,491 processed instructions** in either style (21.44% inline, 22.99%
shared), and 244 total states. Maximum states per instruction fall 37→31,
while peak live states rise 232→240. These are counts from one admission
per entry, not measured load times. Successful loads report `rc=0`; saved
`errno=22` remains set after the successful library return and is not a
rejected load.

All optimized entries contain one switch. Only the hinted entries retain
weights: default and seven nonzero cases each have 58,720,256; case 0 has
3,825,205,248 (printed as signed `i32 -469762048`). These are compiler
frequencies, not permission to omit any target. The unhinted guard and tree
have identical **352-byte / 44-slot entry text and ten relocations**. The
hint has the same size and relocation count but different instructions and
relocation sites/targets. All entries have 42 instructions, including two
loads occupying two slots each, nine static conditional branches and eight
direct call sites.

Static inspection places target 0 behind three dispatch conditions in the
tree and one in the hint; target 7 changes from three to four. JIT entries
retain nine conditional branches, eight calls, three pushes, two pops and
one `leave`. Near conditional branches decrease two→one, accounting for the
four-byte entry reduction. [shape.csv](shape.csv) records static counts and
call order; it is not a hardware branch counter or an execution trace.

Loaded bodies retain the same lengths across entry forms: 3,544 inline
recurrence bytes, or 2,312 shared recurrence bytes plus a 195-byte helper.
Each separately loaded entry owns its own JIT copies, with distinct addresses;
common source/IR does not mean shared machine text across programs. All 23
source functions report zero BPF stack bytes after lowering; this does not
mean zero machine stack use. The call order also changes: emitted verifier
logs name `rec2` as the last safe global in tree/guard, and `rec6` in hint.
Different code order and conditions accompany different proof work; this
experiment does not isolate the verifier's precise pruning mechanism.

**What it teaches:** A Boolean likelihood hint can change BPF dispatch and
stock verification work without changing instruction count. Fewer processed
instructions can coexist with more peak live states. The verifier checks the
emitted paths, not the source probability. The preceding native text saving
(221→185 bytes) does not transfer to BPF slots or JIT size (234→230 here),
and none of these sizes establishes a cycle gain, a general dispatch policy,
a verifier limit increase or an admission gain for WK.
[Lesson](../../../../../archive/lessons/px2-bpf-boolean-dispatch-proof-work.md).

**Data/raw:** Ten adjacent CSVs total **122,455 bytes**:
[results.csv](results.csv) (six admissions), [checks.csv](checks.csv) (144),
[inputs.csv](config.csv) (3,072), [functions.csv](functions.csv) (57 loaded
functions), [ir.csv](ir.csv) (six), [frontend.csv](frontend.csv) (six),
[code.csv](code.csv) (six), [stack.csv](stack.csv) (23),
[execution.csv](execution.csv) (one) and [shape.csv](shape.csv) (six).
`extract.py` produces the first nine; the post-run `inspect.py` produces
static shape counts from saved disassembly, with its source saved separately.

Raw: [results/proto-bpf-boolean-dispatch-hint-20261010/](../../../../../results/proto-bpf-boolean-dispatch-hint-20261010),
**3,894,539 bytes in 123 compressed files**: seven sources used for the run,
compiler output, IR, objects/loader, complete KVM serial/archive, verifier
statistics, per-function code/disassembly and the post-run inspection script.
Uncompressed derived work retires only after this analysis and CSV extracts
are pushed; compressed evidence remains. No canonical IR, BTF or image copy.

```sh
python3 experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint/run.py --out results/proto-bpf-boolean-dispatch-hint-NEW
python3 experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint/extract.py --out results/proto-bpf-boolean-dispatch-hint-NEW --csv-dir experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint
python3 experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint/inspect.py --out results/proto-bpf-boolean-dispatch-hint-NEW --csv-dir experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint
```

**Next:** Does this BPF dispatch layout improve cycles for short and long
bodies, and what happens when the dominant target is 7 instead of 0?
