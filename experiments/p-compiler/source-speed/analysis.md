# Source compilation speed

## Question and setup

Reduce repeated LLVM process startup and IR serialization without changing emitted
objects or per-function outcomes. The sample is the first 256 real definitions
from rung 1's retained linked-ir.bc, with its unchanged native.vmlinux and compiler,
BPF v4, and two workers. Inputs are under
/workspaces/store/queue/7fda2809678bcfb523deed2e2bea9a9fea0e16baa438b47652e9c9d94a6f18f1/work.
The compiler source snapshot is
/workspaces/store/snapshots/ea568bb826991d85fe51093870f932c8df0521dd455db5370f1f99c40d426297/source.
Both recipes use separate cold diagnostic caches; the shared unit-result store
and tools/jobs are untouched.

compare.py runs the production compile_source function and its existing metrics
writer, selecting the sample through the existing extractor options. Retained
separate-path objects are used only as byte-comparison inputs for subsequent
candidate runs. build_reader.py uses the existing CMake/Ninja toolchain and
Clang's VFS overlay to substitute only the changed reader headers into the
retained build sources. Other compiler inputs and binaries remain retained.

## Results

results.csv contains the native compilation-metrics.json values. Full metrics,
per-function comparisons and command timings are retained under
results/source-speed-20261105/. The final two metrics are in
separate/compilation-metrics.json and lazy-readers/compilation-metrics.json.

The measured sample changes from 498.841148 to 387.021987 seconds,
a 22.42% wall-time reduction on the shared machine.
All 256 final objects compare byte for byte. Function IDs, names, stages,
errors and object availability agree. Output paths are normalized for comparison.
All 256 compiler-derived lowering_cache_key values change because the two
reader binaries changed; this is the existing compiler-content invalidation,
not a change to unit-result reuse.

A separate one-unit fault control substitutes source-control.so for the
kernel-globals plugin in a temporary compiler alias directory. Both recipes
report kernel-globals and the same normalized failure record; combined
execution replays the original stages to recover the failing stage name.

## Changes and rejected candidates

The successful path uses two opt pipelines instead of eleven. Assembly changes
the module triple and layout from x86 to BPF; opt initializes its target machine
before executing passes, so a process boundary after assembly is necessary.
Fusing across that transition changed 14 of 256 objects. Explicit analysis
invalidation alone did not fix those 14. Reopening opt at the target transition
eliminated every object difference. Existing pass ordering, O2 callbacks,
fresh-analysis boundaries and the backend remain intact.

Process fusion alone did not establish a wall-time improvement: its complete
run took 583.226933 seconds, against the earlier 498.841148-second baseline.
The original command timings attributed approximately 84% of aggregate
compiler-command time to kernel-globals and types. Their native DWARF readers
expanded unrelated compilation-unit DIE trees. They now retain LLVM's lazy
unit representation when a unit's file table cannot match any requested
source-file identity. The complete unit inventory and existing declaration
matching are preserved. No rejection, verifier or runtime check is added.

The first overlay build missed the standard builder's captured-source paths.
That sample was stopped and excluded from these results. The corrected build
covers both retained and build-captured paths; it completed the final 256-unit
comparison above. Earlier bootstrap interruptions produced no accepted metrics.

## Remaining work and limits

This is a bounded sample, not a whole-image byte-equivalence or KVM claim.
Timing windows on a shared machine have scheduling noise. Production source
compilation now selects the verified combined path; rebuilt compilers also
receive the native-reader improvement.

The next identified cost is decoding the entire DWARF address/line matrix even
though these readers use only the file-table prologue. LLVM's standard prologue
parser can avoid those rows; that change remains pending. The upstream
[LLVM DWARF context implementation](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.8/llvm/lib/DebugInfo/DWARF/DWARFContext.cpp#L371)
shows the full line-table parsing currently used.

A/export is outside this step. Its current census exporter runs serial batches
(default 2048 entries), starts a guest export per batch and retains guest_seconds
for resume. No A/export job or modification was made.

Disposable sample inputs, compiler aliases, diagnostic caches and private
comparison build trees are removed after retaining the small evidence files.
