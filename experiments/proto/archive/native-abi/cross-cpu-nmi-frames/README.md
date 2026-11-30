# One compiled call tree on four CPUs

Question: can one stock-JIT program keep separate caller and callee frames,
including a pointer into each caller's locals, while task and NMI invocations
are simultaneously live on different CPUs?

Setup: a task invocation initializes sixteen volatile caller words and passes
their address to a noinline callee with sixteen more words. A test-only kernel
function sends APIC NMIs to the other three CPUs. Those handlers enter the
same loaded program and hold their live frames until all four invocations
have arrived. The task checks its callee and caller words, then releases the
handlers; all callers and callees check their words and caller pointers.
Each CPU takes the task role for 64 groups. Separate native and compiled Linux
KVM guests execute the same body expressions. No entry guard is changed.

Result: **256 task calls and 768 actual NMI calls per guest**, with zero
observed local-word, caller-pointer, context, timeout or recursion-miss errors.
One compiled instance performs all 1,024 invocations. Its caller and callee
use distinct private allocations, with distinct bases across CPUs, at
328/488 bytes per frame. The program admits at 633 BPF instructions and
3,301 JIT bytes; the stock verifier processes 978 instructions with its
unchanged 1,000,000 limit.

What it teaches: the per-CPU storage and stock guard permit this bounded
cross-CPU overlap without duplicating the program. This extends the earlier
[same-CPU NMI measurement](../private-stack-subprogram-nmi/analysis.md), where
the guard suppresses an already-active instance's inner work. It supplies no
same-CPU nesting, suspended-task stack transfer, typed per-CPU object producer
or complete compiled NMI entry solution. The native synchronization function
is a diagnostic carrier, not a KOperation or product implementation.

[Analysis](analysis.md), [case counts](cases.csv), [frame observations](frames.csv),
[function sizes](functions.csv), [summary](summary.csv), [guest identities](guests.csv).
Raw: `results/proto-cross-cpu-nmi-frames-20261011-01/`, compressed and retained.
Both guests use the existing test image #63 in place; no canonical IR/BTF/image
copy, product change, custom verifier/JIT or whole-image run.

```sh
python3 experiments/proto/archive/native-abi/cross-cpu-nmi-frames/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/cross-cpu-nmi-frames/extract.py --raw results/<fresh-run>
```
