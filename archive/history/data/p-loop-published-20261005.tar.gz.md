# p-loop-published-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-published-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 12,251,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/PUBLISHED.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/PUBLISHED.md):

> The actual C++ route-entry and publish-entry producers run in unified order.
> **6,000 native differential cases pass** across void, unsigned and signed
> returns, with zero/1/63/64/65/128/129/1,024 boundary counts and random inputs.
> Both typed and published invocations preserve complete memory, once-only
> preludes and exact continuation counts. Typed invocations also compare final
> return values. Published invocations discard that value and return zero.
> LLVM verification and direct BPF emission pass. Effectful/volatile wrappers,
> ordinary callers of either boundary and ABI-owned byval storage remain
> unchanged. Raw `results/p-loop-published-20261005/native-entry-final.log`.
> The existing scalar, snapshot and affine-pointer differential passes another
> **11,000 cases**; raw `native-steps.log`.

Recorded command/input/tool observations:

- `p-loop-published-20261005/cohort-before-marker-fix/927-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-unified-published/functions/927/8.bc -o /workspaces/repository/.build/p-unified-published/objects/927.o
- `p-loop-published-20261005/kvm-regression/console.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026
- `p-loop-published-20261005/kvm-regression/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-loop-published-20261005/native-entry-initial.log`: opt: /tmp/p-loop-route-6rthr1pl/void/effect.ll:3:1: error: expected top-level entity
- `p-loop-published-20261005/native-entry-initial.log`: subprocess.CalledProcessError: Command '['opt', '-load-pass-plugin=/tmp/p-loop-route-6rthr1pl/loops.so', '-passes=p-loop-steps,verify', '/tmp/p-loop-route-6rthr1pl/void/effect.ll', '-o', '/tmp/p-loop-route-6rthr1pl/void/effect-out.bc']' returned non-zero exit status 1.
- `p-loop-published-20261005/native-entry-initial.log`: LOOP_DIRECT_VOID_PASS cases=1000 prelude=once
- `p-loop-published-20261005/native-entry-initial.log`: LOOP_PUBLISHED_PASS cases=1000 context=unchanged prelude=once
- `p-loop-published-20261005/native-entry.log`: LOOP_DIRECT_SIGNED_PASS cases=1000 result=final-only
- `p-loop-published-20261005/native-entry.log`: {"retry":{"arguments":["ptr","ptr"],"btf_func":8,"btf_proto":7,"entry":"ebpfos_function_entry","entry_calling_convention":0,"result":"void","source_calling_convention":0}}
- `p-loop-published-20261005/native-entry.log`: PASS: C++ typed/published entries, 6000 native cases; effectful/ordinary callers/byval unchanged

The extract contains 63,187 observation/field/table rows from 1973 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32,172 regular files and read 17,085 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-published-20261005.tar.gz.001.csv](p-loop-published-20261005.tar.gz.001.csv), [p-loop-published-20261005.tar.gz.002.csv](p-loop-published-20261005.tar.gz.002.csv), [p-loop-published-20261005.tar.gz.003.csv](p-loop-published-20261005.tar.gz.003.csv), [p-loop-published-20261005.tar.gz.004.csv](p-loop-published-20261005.tar.gz.004.csv), [p-loop-published-20261005.tar.gz.005.csv](p-loop-published-20261005.tar.gz.005.csv), [p-loop-published-20261005.tar.gz.006.csv](p-loop-published-20261005.tar.gz.006.csv), [p-loop-published-20261005.tar.gz.007.csv](p-loop-published-20261005.tar.gz.007.csv), [p-loop-published-20261005.tar.gz.008.csv](p-loop-published-20261005.tar.gz.008.csv), [p-loop-published-20261005.tar.gz.009.csv](p-loop-published-20261005.tar.gz.009.csv), [p-loop-published-20261005.tar.gz.010.csv](p-loop-published-20261005.tar.gz.010.csv).
