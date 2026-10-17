# Replacing a helper while its caller is active

**Question.** Does stock BPF function replacement preserve one helper version
for an enclosing call that invokes that helper twice? Does publishing after
the caller returns avoid mixed versions?

**Setup.** Two separate four-CPU KVM boots of Linux 7.1.8 #63: native Linux
`static_call_update`, then Clang 18 C++ BPF with a global helper replaced by
stock `freplace`. One caller on CPU 0 pauses between two direct helper calls;
CPU 1 publishes either during that pause or after return. Sixteen alternating
changes per policy include attaching and detaching the replacement. The caller
keeps 16 volatile local words live. The fixture's helpers return zero and put
their full result in shared storage; both programs pass the unchanged verifier.

**Result.** Per native/compiled guest: 32 changes, 64 enclosing calls and 128
helper calls. All 16 changes during an active call produce an old first result
and a new second result. All 16 changes after return preserve the old version
through both helper calls. Every following call uses the new version twice.
The native and compiled case tables match; local, result and timeout errors
and reported BPF recursion misses are zero. The caller has three JIT functions
(1,105 bytes); the extension has one (63 bytes).

**What it teaches.** Replacing a helper changes subsequent calls even when
its caller is already running. Stock admission and safe instruction patching
do not themselves provide whole-call version consistency. This controlled
single-caller wait avoids the mix; it does not implement the compiled runtime's
general drain, state migration or code retirement. Both code objects stay
loaded. The pause kfunc and ioctl publisher are test machinery, not product
KOperations. This is a small fixture, not compilation of a Linux core function.

See [analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[publication operations](publication.csv). Earlier return rejection, failed
reattachment and missing-header preparation are retained there.

From the repository root, using the retained small header archive:

```sh
python3 experiments/proto/archive/runtime/active-helper-rebind/run.py --out results/proto-active-helper-rebind-new
python3 experiments/proto/archive/runtime/active-helper-rebind/extract.py
```

The extractor checks the four recorded attempts; a new run needs its name
added before extraction. The runner reads the existing image in place and
archives only its small inputs, objects and compressed guest output.
