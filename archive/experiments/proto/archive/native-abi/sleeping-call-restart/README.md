# A sleeping pipe write and entry restart

**Question.** How long can a sleeping call retain the old function, and does
restarting at its entry preserve native Linux pipe behavior?

**Setup.** Native C++ in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0. A compiled old function writes
8,192 bytes (`A` then `B`) into an empty 4,096-byte Linux pipe. Wait until
4,096 bytes are queued and the call is still active. The baseline delays the
reader 150 ms. Two replacement controls interrupt the blocked thread with
SIGUSR1 (no SA_RESTART), join the old call as its quiescent point, and invoke
a new compiled function: replay the full entry, or retain the positive short
write count and write only the suffix. Compare every output byte.

**Result.** Baseline old call remained active 150.72 ms and returned 8,192;
output matched. Interrupting it returned a positive 4,096-byte short write.
Naive entry replay retired the old call in 0.229 ms but produced 12,288 bytes,
including 4,096 duplicate `A` bytes. Preserving progress retired it in
5.78 ms and produced the exact baseline 8,192-byte sequence.

**What it teaches.** A blocking operation can publish effects before its
wait. Entry replay alone loses its progress and changes Linux behavior.
Progress transfer, a continuation or reversible pre-wait effects is needed
for this case; BTF signatures cannot supply that information. Reader delay
can keep the old call alive arbitrarily longer. These are real Linux pipe
writes and thread joins; there is no kernel code unloading, actual runtime
switch protocol or eBPF admission. A signal is the diagnostic interruption
mechanism and its partial-return behavior is explicitly observed.

**Raw.** `results/px1-sleep-restart-20261010a/`: compressed console/build logs,
commands and summary.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/native-abi/sleeping-call-restart --native \
  --out results/px1-sleep-restart-new
```
