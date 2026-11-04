# Robust futex relocation — retained report

Commands retain their original repository working-directory context.

## Original README

# Robust futex owner death after relocation

**Question:** after relocating a held robust futex, where does owner exit write
the owner-death state and deliver its wake?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2.
A child registers one held-lock node through Linux's `set_robust_list` ABI. Its
shared anonymous mapping contains the list head, original node and replacement.
The original word is `owner TID | FUTEX_WAITERS`; the replacement starts zero.
`get_robust_list` confirms the registered head. Proc confirms the owner blocked
in a pipe read before the parent changes anything. No pthread mutex is copied.

A parent thread waits on the original word with shared-key
`FUTEX_WAIT_BITSET`, an absolute monotonic one-second deadline and match-any
mask. Proc confirms actual sleep and captured arguments. Keep everything;
copy the held word and requeue the waiter; copy and rebind only the held-lock
list; or do both. Requeue wakes zero, moves one and compares the captured held
value. The list offset stays unchanged, `list_op_pending` stays null and all
storage stays alive. A separate untouched owner/waiter pair is the reference
for each case. Eight sequential repetitions/policy, 32 cases.

**Result:** all 32 diagnostic cases passed. All 64 owners exited normally and
were reaped, all 64 waiter threads joined and final wakes found no registrations.
`H` below means the original held value; `D` is `FUTEX_WAITERS | FUTEX_OWNER_DIED`
(`0xc0000000`, with owner TID cleared).

| Candidate policy | Old word after exit | New word | Exit wakes waiter, 8/8 | Resumed old-address read |
|---|---|---|---|---|
| Retain | D | 0 | Yes | D |
| Copy + move waiter only | D | H | No | D after manual wake |
| Copy + rebind held-lock list only | H | D | No | H after manual wake |
| Copy + move waiter + rebind list | H | D | Yes | H |

Every reference woke naturally and read D. In both incomplete migrations,
the candidate remained asleep across 5 ms after owner exit; a manual wake of
its actual queue then returned one. Manual repair changes no word and does not
make the incomplete migration correct. Doing both delivers the replacement's
owner-death wake, but the suspended frame still reads its original word.
These raw futex calls return 0 on wake; no pthread `EOWNERDEAD` return or lock
acquisition/recovery algorithm is tested.

| Change | Measured setup min/median/max, us |
|---|---:|
| Copy + move waiter | 2.91 / 3.07 / 3.87 |
| Copy + rebind list | 0.36 / 0.43 / 0.62 |
| Copy + move waiter + rebind list | 2.51 / 3.13 / 3.93 |

Setup includes clocks, copying, list stores and, when moving, the requeue and
empty-source wake check. Requeue alone took 1.86–2.98 us. Natural candidate
returns took 45.80–123.80 us from the owner's timestamp immediately before
`exit`; references 21.76–138.83 us. The deliberately quiet windows took
5.14–5.18 ms including proc reads; manual-wake-to-return took 45.21–97.87 us.
Costs include scheduling and use the selected `kvm-clock`; outliers retained.
These measurements are not migration pause or latency bounds.

**What it teaches:** the held-lock list, wait registration and suspended
caller's pointer are separate references. Fixing either list or wait queue
alone loses the exit notification, and fixing both does not update that caller.
[Lesson](../lessons/robust-futex-exit-state.md#px1-robust-futex-exit-registration).

**Limits:** native diagnostic, zero eBPF admission; no BTF-generated migration,
code replacement, storage retirement, PI mutex, pending robust operation,
concurrent owner activity, list-offset change or mutex recovery semantics.

**Raw:** [compressed console/build/identity logs, commands and checked analysis](../../results/px1-robust-futex-relocation-20261010a).
One stack-depth notice split record 25. `analysis.json` records its exact removal
only from the parsing view and checks all complete records; raw and the runner's
partial summary are unchanged. Results untracked; existing image read in place;
temporary executable/initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/robust-futex-relocation \
  --out results/px1-robust-futex-relocation-REPEAT
```

**Next question:** is rebinding the linked robust entries enough when
`list_op_pending` still names a relocated lock?
