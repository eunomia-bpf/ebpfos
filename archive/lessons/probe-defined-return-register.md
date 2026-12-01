# A store-only BPF probe still needed a defined return register

A diagnostic focused on memory stores still needs to satisfy the entry’s return-value ABI. Ignoring R0 because the intended oracle is a shared-memory word caused an independent verifier rejection that the earlier failed case had masked.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) records P2 exiting without setting R0 and rejecting as `R0 !read_ok`. This appeared after the first arena-echo case was repaired. Setting a defined return value let the probe judge the actual store through its shared-memory word. `results/arena-echo-corrected-kvm-20260919/` preserves the intermediate rejection and `...-v2/` the passing historical KVM run. This workstream did not rerun it.

The complete [intermediate serial](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919/stdout.txt) localizes this failure after the input/oracle repairs: P1 echoes `1111111111111111` through memory and returns low word `11111111`. P2's actual bytecode stores its sentinel at instruction 7 and reaches EXIT at instruction 8 with no r0 definition. `BPF_PROG_LOAD` returns errno 13 with `R0 !read_ok`, followed by `ARENA_ECHO_PROBE_FAIL: P2 rejected` and `probe_exit=1`. That store is present in the checked program; rejection means this P2 program was never test-run, not that its store executed and failed to reach userspace.

The [committed repaired source](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c) inserts `r0 = 0` before P2's EXIT. Its control flow loads and tests P1, checks P1's outputs and only then loads P2, explaining why an earlier P1 failure masked this independent ABI defect. The [final serial](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919-v2/stdout.txt) records P2's full stored word `2222222222222222`, the PASS marker and probe exit zero. The two [identity records](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919/identity.txt) have different probe hashes but identical image/configuration hashes. The intermediate source itself is not a separate tracked revision in this commit; its emitted P2 instructions are retained in the verifier log. These are read historical controls on modified Linux `7.1.8+`, not a new stock or compiler admission.

On 2026-10-10 the completed WK round's `map_lsapic_id` body stopped at
instruction 17, an EXIT on its NULL-argument path, with **`R0 !read_ok`**.
The separate [diagnostic-coverage lesson](unreadable-register-diagnostic.md)
records the parser's omitted spelling and recovery, including its earlier
optional BTF note. That repair changes reporting rather than source ABI or
admission. Evidence is the
original cached verifier member
`results/wk-cache/records/51/518cab81053cacfcdfb94eba107ac6485af723fdb7d73cb1b7f34ce2ff6816c2.zip`
and the [committed loss extract](../archive/experiments/u-imports/wk-001808-losses.csv)
beside the [U analysis](../archive/experiments/u-imports/STATUS.md).

## Root cause

The probe’s intended observable effect and the BPF entry’s mandatory return contract were treated as interchangeable.

## Options and trade-offs

A memory-only oracle is appropriate for a store but does not remove the entry ABI. Defining an irrelevant diagnostic return adds one small instruction and satisfies the unchanged verifier contract. Relaxing verifier read tracking would conceal a real undefined-output bug. This preserves the intended store semantics; it is no source-function admission or product performance result. For this diagnostic P2 return zero is deliberately arbitrary because its oracle is the shared word. A compiler lowering of a Linux function must preserve that function's actual return behavior and cannot invent zero merely to clear an unreadable-register rejection. [Actual P2 comment and entry](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c), [Design P4](../../docs/design.md).

## Decision and rule location

The probe owns its entry return definition; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps verifier semantics unchanged and retains raw failures. [Design P4](../../docs/design.md) requires defined source outputs.

## Notice it early

Load each fixture independently and inspect every exit’s return register even when correctness is judged through another output. Distinguish load refusal, test-run failure and output mismatch in the first failing log. The [sequential probe](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c) illustrates why a later case needs its own admission observation even after an earlier case passes.

## Related lessons

[test run return width](test-run-return-width.md), [privileged stack reads](privileged-stack-reads.md), [workload oracle boundaries](workload-oracle-boundaries.md).
