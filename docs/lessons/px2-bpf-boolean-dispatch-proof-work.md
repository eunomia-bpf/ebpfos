# Boolean dispatch weights changed stock proof work at equal instruction count

The PX2 [BPF Boolean dispatch control](../../experiments/proto/bpf-boolean-dispatch-hint/README.md)
used Clang 18.1.3, the ordinary LLVM 18 BPF v3 backend and the unchanged
canonical Linux 7.1.8 verifier/JIT in one real KVM guest. It answers whether
the preceding native guard/hint result transfers to BPF generation and
admission; it does not measure cycles or compile a Linux closure.

The original eight-target switch, an unhinted Boolean target-0 guard, and a
Boolean guard hinting probability 0.890625 each dispatch to the same body
IR, compiled once per style. Bodies either inline eight steps or call a
shared eight-step helper. Every entry still handles all eight masked targets.
All six programs admitted; 72 BPF and 72 native C batches matched an
independent single-step arithmetic oracle on summed output, final observed
value and unchanged inputs. Three target distributions and counts 0, 15,
112 and mixed 0–127 remain bounded fixture evidence, not a proof of every
store event, concurrency or general Linux semantics.

The unhinted guard folded into the same optimized switch and identical
352-byte entry text/ten relocations as the original. The Boolean hint kept
switch weights and changed dispatch conditions and call order, while entry
size remained 44 BPF slots. The loaded closure remained 636 slots inline
or 480 shared. Public JIT entry text decreased only 234→230 bytes; all nine
conditional branches and eight direct calls remained. One near conditional
branch became short. The earlier native entry's 221→185-byte saving therefore
did not predict either BPF instruction count or JIT text saving.

The stock proof counters changed substantially despite equal instruction
count:

| Style | Unhinted processed | Hinted processed | Unhinted total states | Hinted total states |
|---|---:|---:|---:|---:|
| Inline | 39,602 | 31,111 | 2,410 | 2,166 |
| Shared | 36,941 | 28,450 | 2,413 | 2,169 |

Both styles save 8,491 processed instructions and 244 states. Maximum states
per instruction decrease 37→31, but peak live states increase 232→240. The
1,000,000 processed-instruction budget was unchanged and no case reached it.
Thus instruction count, total explored states and peak live states are
different measurements. No verification time was measured.

The backend moves target 0 from three dispatch conditions to one, and target
7 from three to four. The emitted logs name `rec2` as the last safe global
for tree/guard and `rec6` for hint. This supports a change in verification
order alongside the code change; the precise contribution of branch order,
global-function order and state pruning was not isolated. Compiler branch
weights are not passed as a safety claim to the verifier: it proves the
emitted program's actual bounds and paths. Source probability does not
justify deleting a target, assuming an input range or relaxing a budget.

Each entry was loaded separately and owns separate JIT body copies. Equal
body IR and body byte lengths do not mean shared machine text or equal call
displacements. Zero reported BPF stack bytes also coexist with machine
register saves and return frames. No cycle saving, general hint policy,
Linux-function gain or WK admission gain follows from these counts.

Evidence is in the prototype's adjacent `results.csv`, `functions.csv`,
`code.csv`, `ir.csv`, `shape.csv`, `stack.csv` and complete check/input extracts
(ten CSVs, 122,455 bytes altogether). The seven executed sources, complete
KVM serial/archive, emitted verifier logs and public code dumps remain
compressed under
`results/proto-bpf-boolean-dispatch-hint-20261010/`; `inspect.py` is a separately
saved post-run static analysis. The existing no-private-verifier/no-budget-
increase and execution-evidence rules remain in [AGENTS.md](../../AGENTS.md).
This adds a finding, not a compiler transformation or product rule.
