# BusyBox locked-memory roots and caller preemption context

On the matching 990-function BusyBox set, this compiler change leaves BPF
codegen at **156/990** and increases stock-verifier admission from
**58/990 to 60/990**. No compiled or admitted function is lost.

| Paired arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Frozen compiler control | 156 | 58 |
| Locked-memory roots + caller context | 156 | 60 |
| Change | 0 | +2 |

The largest verifier rejection class was invalid memory access (67 roots).
The generic root selector previously recognized LLVM memory instructions
but missed required locked inline-assembly memory operands. It now uses
LLVM's indirect operand constraints to select the same checked diagnostic
map root. It contains no per-function cases and makes no additional bounds
claim; P lowers the operation and the stock verifier checks every access.

Unlock callees also consume a preemption depth supplied by their caller.
`u-entry-context`, enabled with `--entry-context`, composes the minimum and
net preemption effects of stock disable/enable kfunc calls through direct
callees and acyclic control flow. A uniform exit delta determines the
diagnostic wrapper's incoming depth and any balancing enables afterward.
Loops, recursion, unknown callbacks and unequal exit deltas are left
unchanged. This is compiler effect composition, not a verifier or a safety
proof. No kernel or verifier change was made.

| Function | Control failure | Candidate |
| --- | --- | --- |
| `_raw_spin_unlock` | Unmatched `bpf_preempt_enable` | Pass; 17 processed instructions |
| `_raw_read_unlock` | `R1 invalid mem access 'scalar'` | Pass; 19 processed instructions |

Both wrappers receive one stock `bpf_preempt_disable` immediately before
the source call. The source `.text` sections compare byte-for-byte equal
between the freshly compiled control and candidate objects. The read-unlock
root-only pilot advanced to the unmatched-preemption rejection, so both
generic rules are needed for that admission. The stock complexity limit is
1,000,000. Invalid-access failures fall 67→66, pointer-type-labelled failures
24→23; other first-failure classes are unchanged. Unmapped x86 operations
remain the largest overall blocker (726), followed by codegen inline-asm
stops (105).

## Matching set and execution evidence

The selection is exactly the 990 names traced during the BusyBox workload in
`results/u-busybox-ipi-20261003/trace-final/executed-functions.tsv`.
The trace, compilation IR and all load guests use image SHA-256
`6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`.
This is the newer set, not the older 1,021-name trace from another image.
Compiler: Ubuntu Clang/LLVM 18.1.3. Guest: Linux 7.1.8, real KVM,
`-enable-kvm -cpu host -smp 4`, stock verifier and its upstream budget.

Raw evidence is `results/s-busybox-entry-context-20261003/`:

- `control-full/coverage.tsv` and `candidate-full/coverage.tsv` contain all
  990 selected roots; corresponding `guests/{0,1}/guest.log` record every
  object load. All four guests report four CPUs, `F_GUEST_END`, and QEMU
  exit 0. The same function times out during verification in both arms;
  it is counted as neither an admission nor a rejection.
- Both arms reuse the unchanged 726 preflight stops from
  `results/p-current-20261003/full/`, regenerate all 264 roots that clear
  that preflight, and freshly load all 156 emitted BPF objects. F/P/U,
  machine imports, ABI packing, pruning, form table, maps (4096 bytes ×16),
  bound imports and splitter are frozen at compiler revision
  `52567490fc0a3ced30b41c3ada0b14d8d753f21e`. Only the candidate root and
  context plugins differ.
- `paired.py`, `root-{control,candidate}.cpp`, `context-candidate.cpp`,
  `koperation-ids.tsv`, and per-function logs retain the exact experiment
  recipe and sources. Replays use `python3
  results/s-busybox-entry-context-20261003/paired.py control-repeat` and
  the same command with `candidate-repeat`; they reuse the frozen plugins
  and matching image. For the standard census driver, pin the baseline with
  `--pass-revision 52567490`, and pin this change with
  `--checked-output-root-revision` and `--entry-context-revision` while
  enabling `--entry-context`.
- The host regression `python3
  tools/componentizer/imports/test_entry_context.py
  .build/s-busybox-entry-context/context.so` passes: consuming, producing,
  and nested effects are balanced; unequal paths, loops and callbacks are
  unchanged; all source bodies are preserved.

The matching kernel image stays in `.build/s-busybox-percpu/bzImage`, and
the reused LTO IR stays in `/tmp/u-busybox-ipi-20261003/`; no new kernel build
was needed. Unused lane-S build outputs were removed to recover space.

These are synthetic-entry loads, not execution of the compiled unlocks on
live Linux locks. The wrapper supplies diagnostic memory and caller context;
live substitution still needs the native caller's state and ownership
contract. There is no live-execution or `D_L` gain. Arena compat isolation
is not verification.
