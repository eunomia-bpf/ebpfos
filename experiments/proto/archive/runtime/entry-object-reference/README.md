# An object reference held before the entry permit

**Question.** Does an owning reference acquired before the permit keep an
object alive when publication replaces its owning slot? Does that reference
then select the current object?

**Setup.** A stock BPF array slot owns a reference-counted, 24-byte object.
A compiled entry acquires another reference either before or after its entry
permit. It pauses before the permit compare/exchange. Another CPU leaves the
slot unchanged or closes entry, exchanges the slot for a new object, drops
the removed owner reference, replaces both helpers and reopens entry.
Sixteen trials cover each order and schedule in four-CPU KVM. Stock traffic-
control test-run executes the actual JIT; each acquisition order has its own
verified fixture. Native Linux runs separately with reference counts and
static calls. The payload is read through the retained pointer after the
permit; the helpers receive that scalar value, not the pointer.

**Result.** All 16 early references retain the old object across removal of
its owner: the removal sees count two, and final release reaches the BPF
allocator only after the caller resumes, reads the old value and drops its
reference. Both new helpers consume that old value. All 16 after-permit
acquisitions select the new object; the unreferenced old object reaches final
release before the caller resumes. The 32 unchanged controls and 64 fresh
calls select current objects. Each guest completes 128 calls / 256 helper
calls, with matching values. Across both guests, 704 state rows and 704
lifetime rows match.
There are 130 stock admissions and one expected unreleased-reference
rejection. Final execution, local, count, timeout and probe-miss errors are zero.

**What it teaches.** An owning reference preserves lifetime, not membership
in the current publication. The retained object has the same BTF layout here;
this does not establish migration or old-layout compatibility. Allocator free
queue entry is observed; later physical reuse is not.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[lifetimes](lifetimes.csv), [stages](stages.csv), [bindings](bindings.csv),
[admission](admission.csv), [rejection](rejections.csv), [attempts](attempts.csv)
and [annotation controls](tags.csv).
Raw: `results/proto-entry-object-reference-20261011-08/`, compressed;
[analysis](analysis.md) also retains all seven earlier attempts. The combined
run-time acquisition-order body still rejects at its pointer join. No product,
kernel, image or verifier change was made by this prototype.

```sh
python3 experiments/proto/archive/runtime/entry-object-reference/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/entry-object-reference/extract.py --run results/NEW-RUN
python3 experiments/proto/archive/runtime/entry-object-reference/tags.py --run results/NEW-RUN
```

The runner reuses the existing image and retained header archive named in
`run.py`; `--headers` selects another complete archive. It copies no canonical
IR, BTF or image. The input fixture is C; the controller is C++ using libbpf's
C API. Python only builds, runs and extracts reports. Diagnostic probes have
optimization disabled in the guests. This is not the entirely compiled,
zero-cost replacement runtime in the design.
Next question: what happens if a published field in that retained old object
changes while its reference remains owned.
