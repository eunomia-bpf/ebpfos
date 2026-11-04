# Two continuations sharing one access reservation

**Question.** If one parent transfers one reservation to two continuations,
may the first completion release it, or must protection remain until the last
continuation finishes using the field?

**Setup.** A parent reserves access, increments the counter, initializes two
continuation records and actually returns. The first continuation finishes;
admission closes and copying is attempted before the second finishes. Three
policies release on the first completion, release on the last, or complete both
before closure. Sixteen trials per policy run in separate native Linux and
stock-JIT KVM guests. Every continuation is a separate source entry and test
invocation; there are no diagnostic holds or work loops.

**Result.** All **16 first-completion releases per guest** allow copying while
one sibling remains pending. The second continuation increments the marker at
its saved counter address, omits its update from the counter and returns the
wrong value. All **16 last-completion releases** reject early copying with 16,
retain protection for the sibling, then copy correctly. All **16 finish-first
controls** also preserve results. Every policy ends with both records inactive,
remaining work zero and balanced reservation/release totals.

Native/JIT match **96 trials / 864 source entries**. All **48 loads admit**:
239 BPF instructions, 1263 JIT bytes, 1 function,
unchanged verifier budget. First builds, guests and extraction pass; unexpected
errors and recursion misses are zero.

**What it teaches.** The first completed child does not finish a group of work
protected by one transferred reservation. Releasing after the last field access
preserves this measured group; balanced counts at the end do not establish that
copying happened at a safe time. General workqueue and retirement protocols
remain open.

[Analysis](analysis.md), [cases](cases.csv), [events](events.csv),
[summary](summary.csv), [admission](admission.csv), [attempts](attempts.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-siblings-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-siblings/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-siblings/extract.py --run results/NEW-RUN
```

C is fixture input; C++ controls libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
