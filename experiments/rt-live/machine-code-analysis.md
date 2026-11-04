# Scheduler machine-code review

**Functions active together: 135 from the prior verified switch; this review
adds no activation and collects no new timings.** The operator requested code
inspection instead of further timing studies. Current preparation was first
committed and pushed as `e431a474b`. The two compiler changes below remove
specific instruction sequences. Near-native latency remains unestablished.

Raw: `results/rt-scheduler-code-shape-20261016-01/`. `dump/` is a new **load-only**
KVM readback of the unchanged retained 137-original scheduler object. Both
copies admit at 18,001 processed instructions. The controller's `dump` mode
exports ordinary `BPF_OBJ_GET_INFO` JIT bytes, function lengths, addresses and
translated BPF, then closes both objects before opening the publication
manager. No source function, observer or workload is invoked. It captures
156 JIT globals and 24,581 machine-code bytes per copy. Native disassembly uses
the same execution image's ELF, not an independently rebuilt native fixture.
[Identity](../../archive/experiments/rt-live/machine-code-data/identity.csv) retains both image and object hashes;
the compiler/linked-source history is in the
[135-entry cohort report](cohort-analysis.md). New builds use Clang/LLVM 18 and
the existing x86 BPF JIT; no kernel, JIT or verifier changes are made here.

[Every instruction](../../archive/experiments/rt-live/machine-code-data/instructions.csv) records address,
bytes, mnemonic, origin, native correspondence and disposition: 1,462 rows,
including the complete native `do_task_stat` caller and native boundary
bodies. [Ranges](../../archive/experiments/rt-live/machine-code-data/regions.csv),
[origin counts](../../archive/experiments/rt-live/machine-code-data/origins.csv),
[call edges](../../archive/experiments/rt-live/machine-code-data/calls.csv) and
[sizes](../../archive/experiments/rt-live/machine-code-data/code-size.csv) make the grouped attribution readable.
Arithmetic regions correspond to one native instruction rather than an
artificial one-to-one register mapping. Source/data-flow rows remain source
work or register-allocation differences; they are not all removable extras.

| Function | Native instructions / bytes | JIT instructions / bytes | Main extra work |
|---|---:|---:|---|
| `cputime_adjust` | 61 / 192 | 177 / 614 | limb multiply, 64-round divide, protected reads, spills, non-tail unlock |
| `balance_push_set` | 39 / 142 | 86 / 330 | per-CPU helper, protected reads, IRQ boundary calls, two forwarding wrappers |
| `double_rq_lock` | 28 / 113 | 76 / 301 | per-CPU instruction setup, three spill slots, branch/select and load/ALU/store expansion |
| `prio_changed_stop` | 7 / 21 | 28 / 88 | pointer checks, protected read, separate sign extension, frame |
| `sched_cpu_starting` | 16 / 71 | 51 / 179 | per-CPU helper, guarded real-global reads, constant DIV expansion |

The first four workload rankings were previously unpaired observer spans,
not equal-input prices of activation. The historical controlled arithmetic
comparison put `cputime_adjust` around +150 ns. This review does not convert
either observation into an instruction cost or pool those different cohorts.
The previously expensive `cpupri_find` and `__pick_last_entity` diagnostic
bodies are absent from this published 135-entry object. Their retired raw
JITs are not represented as newly recovered code here; existing
[priority](../../archive/experiments/proto/archive/performance/sched-priority-loop-cost/handoff.md) and
[selector](../../archive/experiments/proto/archive/performance/sched-selector-body-cost/handoff.md) reports retain their
separate comparisons.

The actual stat path is `do_task_stat` → `cputime_adjust` → native
`_raw_spin_lock_irqsave` / `_raw_spin_unlock_irqrestore`. The caller at
`812d2048` or `812d208d` prepares the four C register arguments directly,
including a real stack `task_cputime` and the task/signal's existing previous
cputime object. Its normal E8 calls the original entry. The already-published
binding adds one direct entry JMP to JIT code; it performs no lock, atomic,
lookup, counter or ticket operation per call. This load-only review does not
reinstall that JMP; the prior [entry-byte extract](../../archive/experiments/rt-live/timing-context-data/entry-code.csv)
owns that evidence. Both complete native C wrappers are also dumped, even
though the stat caller has inlined their setup.

Inside `cputime_adjust`, four argument copies occur in **both** bodies. The
native lock call is the same operation and destination as the JIT call. Native
`812d2ca5` / `812d2cae` perform MULQ/DIVQ. JIT `a0003f9c..a0004023` has 38
static instructions for partial products and adjoining operand setup;
`a000402e..a0004089` has a 28-instruction loop repeated 64 rounds. Depending
on the three conditional XORs, that loop executes 25–28 instructions per
round, before surrounding work. This explains an instruction explosion
without assuming a fixed instructions-per-nanosecond ratio. Seven spill
stores and seven reloads reflect the resulting pressure. Three protected
reads add 26 instructions; two NULL checks add six. Native ends with an
unlock tail JMP after restoring its frame. BPF instead calls unlock and
returns through its own epilogue. The source monotonic clamps and both locks
remain required.

The stock JIT adds its NOP3, frame and second ENDBR around the shared
ENDBR/ftrace prefix (`emit_prologue` in `kernel/arch/x86/net/bpf_jit_comp.c`).
Its register saves, protected-read ranges and NULL traps are listed separately
from source BUG checks. `prio_changed_stop`'s priority inequality trap exists
in native too; deleting it would change Linux semantics. BPF load followed by
two sign-extension shifts corresponds to native's single MOVSLQ. No private
JIT or bytecode editing is introduced to remove stock machinery.

`balance_push_set` and `sched_cpu_starting` call the ordinary
`bpf_per_cpu_ptr`: its complete native body adds a CPU bound check and
call/return to the table-offset calculation. Large offsets name the same real
storage: `__percpu_area + 0x260c8` equals `runqueues + 0x48` in this image.
`balance_push_set`'s native IRQ disable/enable helpers contain ENDBR, CLI/STI,
RET; native has inline CLI/STI. Existing per-CPU INC/DEC expansion also
materializes the area/operand and dummy results. These are source preemption
effects through existing primitives, not new framework synchronization.
`sched_cpu_starting` reads the same two globals as native: the extra work is
address materialization and two protected-read guards, not private map loads
or additional source-global loads. Typed scalar views/proven producers are
needed before removing those guards.

Two changes are integrated into generic compiler paths, with no function
names or entry configuration:

* `idioms/wide_integer.cpp` skips the high-half limb calculation when two
  zero-extended word operands both fit u32. Their exact product then fits
  u64. It freezes the source words before extending, uses one ordinary low
  multiply, and keeps the original general limb calculation otherwise.
  [Product instructions](../../archive/experiments/rt-live/machine-code-data/product-instructions.csv) show
  the non-NULL narrow control path falling from 51 to 26 executed
  instructions. The complete helper grows from 161 to 188 bytes and the wide
  path gains six instructions; this is a guarded short-path tradeoff, not a
  universal improvement. Host checks compare both words of 60,000 full-wide
  cases, 20,100 word pairs, and 188,400 shift cases with native IR/Python
  arithmetic. Ordinary KVM syscall loads of both arithmetic controls pass
  2,100 pairs each with zero differences, including full-word overflow cases.
  The retained scheduler object was already lowered, so this product change
  is not claimed to have changed its `cputime_adjust` body. The concurrent
  zero-high DIV fix was published by P as `d35546148`; RT neither stages it
  nor claims it here. Its native-half arithmetic is separate from skipping
  the product's high-half calculation.
* `idioms/constant_word_division.h`, called by normal component ELF
  preparation, uses LLVM's exact unsigned reciprocal description for i32
  constant divisors requiring no add correction. The multiply fits i64.
  Zero, signed, dynamic, wide, powers of two and add-correction cases keep
  their existing lowering. 1,130,770 host quotient checks over 263 divisors
  pass; 152 divisor bodies lower. Re-emitting the complete unchanged
  scheduler library and loading both copies succeeds at 18,005 instructions
  under the same 1,000,000 limit, with the same 156 globals and 372 supplied
  writer rows. `sched_cpu_starting` and `update_max_interval` each replace
  nine JIT instructions (saves, setup, DIV, restores) with MOV magic, IMUL,
  SHR, exactly the native arithmetic shape. Each shrinks seven bytes; total
  JIT bytes become 24,567. The other 153 globals have identical bytes after
  masking E8 displacement relocation; the load-only driver also has relocated
  map addresses. [All body changes](../../archive/experiments/rt-live/machine-code-data/component-changes.csv)
  and [after code](../../archive/experiments/rt-live/machine-code-data/after-instructions.csv) remain explicit.

The two lock forwarding bodies each contain nine instructions / 27 bytes.
Removing them would bypass an additional BPF CALL/frame/return before the
native E8. The generic structural
[`native_forwarder_review.cpp`](native_forwarder_review.cpp) inlines only an
ABI-identical single checked native call. Its scalar control and five
exclusions pass, but **both full scheduler copies reject** at 1,386 processed
instructions: `balance_push_set`'s per-CPU interior pointer passed directly
to `_raw_spin_lock` is not referenced/trusted. The diagnostic remains outside
the product export path. U/P handoff: the actual `bpf_per_cpu_ptr` result is
`ptr_or_null___percpu_layout`; after the existing NULL check and `+155848`,
the native call still lacks trusted subobject origin. Keep that actual origin
through inlining before removing the boundary. This is not a private global
map and is not repaired by removing trust checks. The existing admitted
library remains available; this refused optimization is never published.
The full-width arithmetic fallback also still needs attention: BPF has no
single 128-by-64 DIV instruction. An original assembly-only math leaf would
need its declared, registered native prototype before it could replace that
loop through the existing boundary; this review adds neither a native
substitute nor a new KOperation.

[Loads](../../archive/experiments/rt-live/machine-code-data/loads.csv),
[checks](../../archive/experiments/rt-live/machine-code-data/checks.csv) and the
[100 edge-pair extract](../../archive/experiments/rt-live/machine-code-data/product-checks.csv) retain the key
numbers. All 2,100 raw product pairs were collected in `wide-kvm-4/`. Earlier
controls were also retained before the pushed cleanup below: the first two socket-type attempts stop before instruction
verification on the minimal execution image; switching to its supported
syscall type exposes a real nullable output-pointer refusal at 44/49
instructions. The final arithmetic fixture keeps an explicit source NULL
guard and passes. The initial static runner also needed `-lzstd`; the first
host summary failed after its comparisons because a loop variable shadowed
the argparse result. Both harness errors were corrected and rerun.

Reproduce the code readback with `entry_build.py` and `native_switch ... dump`,
then `machine_code.py --exports .../exports.csv.gz --jit .../1.jited.gz
--kallsyms .../kallsyms.gz --native MATCHING_ELF --out RAW_CODE --function NAME`
for the names in the size table plus their recorded callers/wrappers.
The raw tree retains commands, compiler output and full disassembly. The
committed control sources are `test_wide_integer.py`,
`test_wide_product_path.cpp` / `fixtures/wide_product_path.c`, and
`test_constant_word_division.py`; the latter two take the ordinary pass and
libbpf paths. These are bounded arithmetic/admission checks. No source-state
differential for the scheduler, new BusyBox switch, nanosecond saving or
complete removal of the listed overhead follows from this review.

After `6fa6faefd` and the earlier union checkpoint were pushed, removed the two cited raw result trees and 15 review build outputs (260907008 allocated bytes); [cleanup receipt](../../archive/experiments/rt-live/machine-code-data/cleanup.csv) retains exact paths. Shared native/provider inputs and retained source libraries remain available; one RT build root remains.
