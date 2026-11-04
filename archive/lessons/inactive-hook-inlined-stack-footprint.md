# Disabled hook state still enlarged ordinary lookup code

A false static-key branch does not by itself remove the compiler’s surrounding stack allocation and control flow. An optional hook can therefore slow ordinary Linux lookup even with no attached program.

## What happened

The [July 27 redesign](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-fast-path-redesign.md) compared matched namei objects after the full-v2 result: link_path_walk grew from 1,605 to 2,372 bytes and its stack allocation from 0x18 to 0x88. Moving attached-only buffers and restoration into non-inlined helpers reduced the function to 1,639 bytes with the stock 0x18 stack. KVM functional and semantic checks passed. A two-second preflight moved unattached/stock throughput toward 0.992 while active paths stayed slow; this was directional evidence, not a repeated performance result. The report also corrected apparent path_lookupat size reduction caused by compiler splitting, rather than a smaller complete path.

## Root cause

The source branch excluded execution of the hook body but left its local state and restore control flow in the ordinary inlined function; the report diagnoses this through object-code comparison.

## Options and trade-offs

Outlining optional work restores a smaller ordinary path at the cost of a call on the active path and careful local-buffer/reference lifetimes. Duplicating stock lookup code risks divergence; a shared stock-shaped helper retains early returns with compiler effort. Inspecting one symbol alone misses outlined parts. These repairs preserve Linux only with all original return paths retained, change no stock verifier rule and do not prove current compiled-kernel performance. Today’s policy-free L1 likewise needs measured substrate cost, without reviving namei hooks.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires actual observations and rejects unnecessary gates; [design Performance and Measurement](../../docs/design.md) owns same-source native comparison. The retired VFS hook is not today’s component architecture or stock compilation evidence.

## Notice it early

Compare actual native text, stack and outlined callees for the inactive condition. Use a never-attached matched control and retain semantic tests for every moved early return.
