# Stock loop bounds and bounded-step re-entry

**Zero source-function admission credit.** Eight small fixtures isolate loop
shapes under LLVM 18.1.3/BPF v3 and canonical stock `2d3e88d9f` in real KVM;
limits unchanged. Shape entries were loaded only, never executed.

| Shape | Load | BPF instructions | Processed instructions / total states |
|---|---|---:|---:|
| fixed count 32 | admitted, named global success | 12 | 197 / 5 |
| input count clamped to 32 | admitted, named global success | 18 | 547 / 12 |
| unconstrained 64-bit count | rejected at 1,000,001 processed | 12 | 1,000,001 / 9,806 |
| shift right until zero | admitted, named global success | 10 | 326 / 5 |
| 32-bit recurrence until zero | rejected at 1,000,001 processed | 10 | 1,000,001 / 10,002 |
| recurrence, at most 32 retries | admitted, named global success | 13 | 227 / 6 |
| indexed walk until sentinel | rejected at 1,000,001 processed | 15 | 1,000,001 / 9,618 |
| indexed walk, at most 32 links | admitted, named global success | 18 | 321 / 6 |

Counts include entry and shape body. Rejection logs retain terminating limits
and statistics, but their tails omit named start messages; only accepted cases
claim named global success. Indexed fixtures mask indexes. Maximum states per
instruction: 3–4. Tiny loops can exhaust proof work; the visible step counter
admits these shapes, without licensing a cap on source operations.

The re-entry fixture saves recurrence value, sum and progress in a map and
finishes exactly 4,096 iterations. All five timing fixtures were admitted and
executed; 31 samples match the native recurrence. Re-entry is triggered from
userspace with `getpid` through a syscall tracepoint, not the compiled runtime.

| Iterations per entry | Entries | Hardware cycles/iteration, including counter bracket | After subtracting unattached syscall batch |
|---:|---:|---:|---:|
| 1 | 4,096 | 242.092 | 58.699 |
| 16 | 256 | 21.316 | 6.762 |
| 64 | 64 | 10.627 | 4.298 |
| 256 | 16 | 8.898 | 4.190 |
| 4,096 | 1 | 7.802 | 4.184 |

Medians are from one guest CPU, with uncontrolled host frequency/scheduling.
The first column includes counter reads amortized over the whole job; subtracting
the unattached syscall batch still leaves tracepoint/state-save work. Larger
steps amortize this fixture's re-entry cost. Lock, interrupt-state and arbitrary
kernel-effect preservation remain unproved; no whole-image gain is inferred.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Fixture loop bounds and bounded steps | 0 source functions | Native recurrence matches; prototype only |

[Raw shapes, compressed KVM logs and timing samples](../../../../../results/proto-loop-shapes-20261010).
[Full record and command](../../../../../archive/history/2026-10-10-proto-loop-shapes-rounds.md).
[Loop proof-work lesson](../../../../../archive/lessons/px2-loop-proof-work.md).
[Preservation evidence](../../../../../results/docs-cleanup-loop-shapes-20261010.tar.gz).
