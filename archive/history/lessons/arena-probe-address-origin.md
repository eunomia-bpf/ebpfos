# An arena probe cast a map immediate instead of its mapped address

A pointer-coherence experiment can test the wrong address if it converts the map-immediate register rather than the intended userspace arena address. A resulting failed read then cannot establish that user and kernel mappings disagree.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) corrected two arena echo programs that applied `BPF_ADDR_SPACE_CAST` immediately after `BPF_PSEUDO_MAP_FD`. They instead loaded the explicit arena base before conversion. After separate oracle repairs, KVM observed both sent 64-bit words correctly. The commit withdrew the earlier incoherence interpretation.

The invalid run remains `results/arena-echo-20260919/`; intermediate and corrected results are `results/arena-echo-corrected-kvm-20260919/` and `results/arena-echo-corrected-kvm-20260919-v2/`. These are historical arena-storage-kernel controls, not current stock typed-memory evidence; this workstream did not repeat them.

The complete [repaired probe](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c) creates a one-page mmapable ARENA map with `map_extra = 1UL << 44`, maps 4096 bytes shared at that base, then constructs the same numeric base in each BPF program. The map-immediate load remains first, but a separate two-word `LD_IMM64 https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/` overwrites r1 before the address-space cast. The [intermediate verifier trace](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919/stdout.txt) confirms the actual sequence: r1 is initially `map_ptr`, then `0x100000000000`, then `arena`. The presence of a map instruction therefore does not make its register the intended mapped address; origin must be traced at the cast itself.

The same [intermediate serial](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919/stdout.txt) already records P1's full-word echo, then rejects P2 for unreadable r0. The [final serial](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919-v2/stdout.txt) records both sent words and `probe_exit=0`. These were two one-shot, sequential programs on one page, without loops or may_goto. Four online KVM CPUs do not turn them into concurrent coherence, migration or lifetime controls. The [two identity records](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/results/arena-echo-corrected-kvm-20260919-v2/identity.txt) share the same image/configuration hashes as the intermediate run; the serial identifies modified Linux `7.1.8+` and its historical native runtime. The original invalid run is named in the commit body but has no tracked file in the era's path log; it was not independently read here.

## Root cause

The probe used the map-immediate value as if it were the mapped userspace virtual address. The failure therefore did not exercise the stated address relation.

## Options and trade-offs

Blaming arena coherence avoids harness inspection but leaves the failed observation unexplained. Constructing the intended address explicitly is small diagnostic work and preserves the question. It establishes only coherence for the tested words; it does not grant type, field or lifetime authority or validate an arena compatibility architecture. P3/P4 still require actual pointer contracts and faithful Linux behavior, and no performance claim follows. Isolating two finite directions removes traversal and termination from this diagnostic at small harness cost. Testing a full traversal would additionally need correct branch destinations and visit counts, which belong to [the backedge lesson](../../lessons/probe-backedge-sequencing.md). Reintroducing arena storage as a compatibility route would conflict with today's [design](../../../docs/design.md); the useful fact is precise input construction and scoped interpretation.

## Decision and rule location

The diagnostic source owns its actual test address; [CONTRIBUTING.md](../../../CONTRIBUTING.md) owns withdrawn erroneous interpretations and truthful verifier identity. [Design Verification](../../../docs/design.md) still requires typed static safety.

## Notice it early

Trace register origins through map load, address load and conversion, and compare the resulting address with the actual mapping before interpreting memory observations. Reset each destination word before its program runs and verify each direction separately, as the [actual probe](https://github.com/eunomia-bpf/ebpfos/blob/4ec6c54ca5ca9c9af12057423c6a6a1a8191a0ce/tests/may-goto-loop-bound/probe_arena_echo.c) does. A successfully admitted cast is not evidence that the input was the address the experiment intended.

## Related lessons

[arena confinement](arena-confinement.md), [pointer roundtrip origin](../../lessons/pointer-roundtrip-origin.md), [workload oracle boundaries](../../lessons/workload-oracle-boundaries.md).
