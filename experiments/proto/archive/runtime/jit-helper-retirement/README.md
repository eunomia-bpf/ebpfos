# Stock JIT code-block release after an active helper returns

**Question.** After a replacement's handles close and its program ID disappears,
does stock JIT code-block freeing wait for an already-running helper and caller
to return? Can the completed free operation be observed afterward?

**Setup.** Extend the preceding closure fixture with a stock kernel return
probe on `bpf_prog_pack_free`. Match its allocation range to the extension's
actual loaded JIT address. Pause the replacement helper while closing its last
user-space handles, then hold it for requested intervals of 1/5/20/50 ms, four
trials each. Sixteen after-return controls use the same observation intervals.
A native Linux static-call guest runs separately for the functional comparison;
its module stays loaded and supplies no native code-free comparison.

**Result.** All 32 compiled blocks enter and complete the free routine exactly
once, after the enclosing caller returns. No free starts during any active
helper hold. All 16 active closures return and remove the program ID first.
All blocks occupy 1,024 bytes, containing 997 JIT bytes. Probe misses, local,
result and timeout errors are zero. Per guest, 64 enclosing calls / 128 helper
calls have matching native/compiled results. One caller and 32 replacements
pass stock verification with the unchanged 1,000,000 work limit.

**What it teaches.** ID removal precedes execution drain; completion of the
stock code-allocation free routine follows it in this RCU-protected fixture.
These are distinct observable boundaries. The native observer and pause kfunc
are test machinery, not KOperations or a compiled runtime. This measures
release of a code allocation within the stock allocator, not whether shared
backing pages are unmapped. General retirement, queued callbacks, sleeping/NMI
entries and the runtime's own replacement remain open.

[Analysis](analysis.md), [summary](summary.csv), [release observations](retirement.csv),
[functional cases](cases.csv), [admission](admission.csv), [guest status](attempts.csv)
and the [extended destruction lesson](../../../../../archive/lessons/deferred-bpf-object-destruction.md).
Raw `results/proto-jit-helper-retirement-20261011-01/` is compressed and
untracked. The first build and both real KVM guests succeeded.

```sh
python3 experiments/proto/archive/runtime/jit-helper-retirement/run.py --out results/proto-jit-helper-retirement-new
python3 experiments/proto/archive/runtime/jit-helper-retirement/extract.py --run results/proto-jit-helper-retirement-new
```

The existing image is read in place. Only small prototype sources, objects,
disassembly and raw guest outputs are archived; canonical IR, BTF and images
are not copied.
