# Record-pointer loops: the three remaining remainder bounds

**Question:** Do bounds 33, 34 or 35 change admission or verification work for
the global nonnull record-pointer loop? The [previous prototype](../bpf-loop-record-pointer-smaller-bounds/README.md)
admitted bound 32 and rejected bound 36; those intermediate bounds were missing.

**Setup:** Six entries pair a global scalar-index dispatcher (`o33/o34/o35`)
with a global record-pointer dispatcher (`n33/n34/n35`). Both select the same
eight recurrences. Pointer callers form `&data.inputs[index & 255]`; scalar
callees form that address. Four-visit countdown groups precede the remainder;
the command pointer, volatile effects and stock BTF `arg:nonnull` contract
remain unchanged. Only the visit bound changes within each interface. This is
a C fixture, not an automatic lowering of Linux functions.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries and dispatchers retain those flags. C++
libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in place:
Linux 7.1.8 #10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier,
JIT and budgets unchanged. The WK transport carries only this fixture; no
whole-image batch, canonical IR/BTF/image copy, or product/kernel edit.

**Result:** All six new entries admit; [verdicts](admission.csv). The
[adjacent-bound extract](boundary.csv) also cites the prior run explicitly:

| Bound | Source of measurement | Scalar processed instructions | Pointer processed instructions | Pointer verdict |
|---|---|---:|---:|---|
| 32 | preceding prototype | 6,283 | 576,971 | admit |
| 33 | this run | 6,283 | 576,971 | admit |
| 34 | this run | 6,283 | 576,971 | admit |
| 35 | this run | 6,283 | 576,971 | admit |
| 36 | preceding prototype | 6,619 | 1,000,001 | caller work limit |

At every new bound, scalar total/peak/max states are 155/136/7; pointer states
are 21,024/275/24. All limits are 1,000,000, `mark_read=0`, load return zero
with incidental saved errno 22. Each completed pointer/index comparison adds
570,688 processed instructions, 20,869 total states, 139 peak states and 17
maximum states/instruction; [differences](proof-delta.csv). The pointer retains
423,029 instructions of budget. Increasing the admitted maximum remainder
from zero to one, two or three produces identical aggregate counters in the
measured bounds 32–35. Bound 36 permits a ninth full group; the work jump
coincides with that change. This does not identify the pruning mechanism or
prove a general monotonic threshold. The prior rejection is a failed prefix,
not a completed proof comparable to these completed checks.

All [3,360 BPF cases](checks.csv) and [3,360 native cases](native-checks.csv)
match a [4,096-case single-step oracle](oracle.csv). Each form at bounds
33/34/35 executes respectively 544/560/576 cases, covering every count 0 to
its bound and all four remainder classes. Counts 0, 1, 32 and 33 each have
96 BPF and 96 native checks; count 34 has 64 each, count 35 has 32 each.
Recurrence counts 0/112, two distributions dominated by targets 0/7 and four
command patterns execute. [Native controls](native-control.csv) reproduce
predecessor outputs and unchanged-input flags on the same bounded domains.
Checks compare final sum/observed values and unchanged input/count/commands;
they establish no intermediate-write, fault, concurrency or Linux-equivalence
proof. No above-bound execution, cycles or bounded-step re-entry timing.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv).

The pointer entries retain 150 BPF slots/139 instructions, a 40-byte frame and
708 JIT bytes; scalar entries retain 123/119, 48 bytes and 596 JIT bytes.
Both have 13 branches/seven call sites. Pointer/index dispatchers retain
28/32 slots, zero frames and 136/156 JIT bytes. Entry stack loads/stores are
7/5 versus 9/6. Native entries are 454 versus 366 bytes; dispatchers 91 versus
106, each with eight native tail transfers while BPF calls and returns.
[Detailed code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native functions](native-functions.csv), [entry JIT](jit-entries.csv).
Each loaded program has ten functions: scalar 747 slots/4,296 total JIT bytes,
pointer 770/4,388. Eight recurrences each retain 74 slots/443 JIT bytes and
zero frames; [functions](functions.csv). Moving address formation into the
caller changes instructions as well as the interface, so type checking alone
is not isolated. [IR](ir.csv), [frontend](frontend.csv), [comparisons](code.csv).

Within an interface, [unlinked text comparisons](linkage-code.csv) differ only
at guard-immediate bytes 76 and 84; relocation tuples agree. The same holds
against bound 32 and prior bound 40; [boundary](boundary.csv) and
[historical controls](control.csv). Pointer/index bytes differ. No executable
is rewritten; no relocated/JIT byte equality is claimed. [BTF](btf-functions.csv)
and [optimized signatures](optimized-signature.csv) preserve one global
argument: a 4-byte integer index, or an 8-byte pointer to const/volatile
24-byte `Input`, tagged `arg:nonnull`; both return 8-byte integers.
Success logs retain only aggregate statistics and the last recurrence's safe
message, 173 scalar/178 pointer bytes; [log scope](log-scope.csv).
[Failure trace](failure-trace.csv) is header-only because this run has no
rejection. No successful detailed trace or per-function work attribution.

Host postprocessing initially mixed a relative new run path with an absolute
repository path while constructing the adjacent-bound table. Resolving the
run path before reading the table repaired it; the retained source and
reproduced failure are `inspect-linkage-relative-path-source.gz` and
`inspect-linkage-relative-path-failure.gz`. No executable or KVM run changed.

**What it teaches:** In this measured bracket, bound 35 admits with the same
work as 32 and bound 36 loses admission. Additional remainder visits do not
increase the reported counters here, while a new possible full group does.
Scalar dispatch stays much cheaper. No Linux lowering, typed-pointer model
extension or WK gain follows. Next question: does an ordinary nullable global
record-pointer interface at bound 35 finish caller checking and then fail the
independent callee check?

**Data/raw:** `results/proto-bpf-loop-record-pointer-remainder-boundary-20261010/`.
This analysis and adjacent CSVs (535,058 bytes total) cover the one KVM run and
host code/BTF diagnostics. Prior raw is
`results/proto-bpf-loop-record-pointer-smaller-bounds-20261010/`,
`results/proto-bpf-loop-record-nonnull-work-20261010/` and
`results/proto-bpf-loop-four-static-dispatch-20261010/`, covered by their
[bound-32/36](../bpf-loop-record-pointer-smaller-bounds/README.md),
[bound-40 pointer](../bpf-loop-record-nonnull-work/README.md) and
[bound-40 scalar](../bpf-loop-four-static-dispatch/README.md) reports.
Compressed source/build output, full stock logs, KVM output, public BPF/JIT
dumps and byte-exact archived scratch remain. Only archived scratch retires
after this analysis and CSVs are pushed; compressed raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary/run.py --out results/proto-bpf-loop-record-pointer-remainder-boundary-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary/extract.py --out results/proto-bpf-loop-record-pointer-remainder-boundary-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary/inspect-linkage.py --out results/proto-bpf-loop-record-pointer-remainder-boundary-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary
```
The last command reads the three retained predecessor runs and new run scratch.
