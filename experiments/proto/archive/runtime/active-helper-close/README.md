# Closing a replacement while its helper frame is active

**Question.** Do stock `freplace` link destruction and closure of the last
user-space program object wait for an executing replacement helper to return?
Can that helper finish after its program ID disappears?

**Setup.** Separate native Linux and compiled BPF KVM boots, four CPUs each.
A caller on CPU 0 invokes a helper twice. The replacement pauses inside its
first invocation with 16 volatile helper words and 16 caller words live.
CPU 1 either removes the replacement while paused or waits for caller return.
CPU 2 observes closure before releasing the pause. Every compiled trial loads
a fresh extension; its sole link and program object are then destroyed.
Program-ID enumeration opens no observation descriptor. Native Linux patches
a static call but keeps the module's code resident.

**Result.** Per guest: 32 changes, 64 enclosing calls and 128 helper calls.
All 16 compiled closures during an active helper return before it resumes;
its program ID is already absent in all 16. It then finishes with the old
result, and the second helper invocation uses the original implementation.
All 16 after-return controls keep both helper results in the replacement
version. Every following call uses the original helper twice. Native and
compiled functional tables match, with zero checked local/result errors or
timeouts. One caller and 32 extensions pass unchanged stock verification.

**What it teaches.** Last user-space handle closure and program-ID removal
do not establish that old code has finished running. This bounded test checks
continuation through those events; it does not observe machine-code page
reclamation or implement general component retirement. The pause kfunc,
native carrier and user-space publisher are test machinery, not product
KOperations or the compiled runtime. The native comparison measures entry
replacement, not native code unloading.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stock admission](admission.csv), [guest status](attempts.csv), and the
[updated destruction lesson](../../../../../archive/lessons/deferred-bpf-object-destruction.md).
Raw: `results/proto-active-helper-close-20261011-01/`, compressed and untracked.
The first build and both KVM guests succeeded.

```sh
python3 experiments/proto/archive/runtime/active-helper-close/run.py --out results/proto-active-helper-close-new
python3 experiments/proto/archive/runtime/active-helper-close/extract.py --run results/proto-active-helper-close-new
```

The runner uses the existing image in place and the retained small header
archive from the preceding prototype. It copies no canonical IR, BTF or image.
