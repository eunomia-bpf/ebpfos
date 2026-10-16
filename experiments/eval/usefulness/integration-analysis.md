# An ordinary memory improvement runs with the current cohort

Two ordinary native/compiled KVM pairs retain59.0–60.1% lower protection-loop
cost with all272 entries installed. Original/revised medians are2,201→878ns
and2,191→897ns per pair; separate native medians are2,139/2,107ns. Revised
single-thread-process arenas retain1→3VMAs rather than the original1→1.
All ordinary threaded cases keep3/9/33/65 arena VMAs before and after1/4/16/32
workers, for both source versions. Shared-process throughput remains variable;
no general concurrent speedup is claimed.

All1,400 static resource cases pass, restore the guest's original65530
mapping limit and release their arenas. All224 threaded cases pass and release
arenas. Eight successful guests complete432 fixed jobs; the initial failed
candidate load remains a separate refused setup.

The agent's existing single-user policy for is_mergeable_anon_vma now runs
alongside the other271 linked functions. It is ordinary memory-management
code with no extension hook. The same revised C condition from EV12 defers a
populated shared merge only when mm_users reads one, map_count is below128
and more than16 mapping slots remain. The original/revised versions change
future merge choices and preserve Linux's own callers and data layouts.

Raw: `results/ev-eval-20261016-13/`. [Benefit](integration-benefit.csv),
[memory cases](integration-memory.csv), [threads](integration-thread-summary.csv),
[resource cases](integration-resources.csv).
Only ordinary groups measure ordinary benefit. The other271 functions have
identical inputs across versions, so the comparison measures the memory
policy inside a larger installed cohort. It does not establish the cost of
all272 bodies individually or benefit on broad applications.

The first candidate refuses on stale image references. Existing frozen C++
image and field relocators process retained final IR against the old and new
execution ELFs, then llc18 emits BPFv3. Five type descriptors change, zero
GEPs move. Both policy and faulty control retain their text extents; ten
instructions in each change image-specific references. Field-authority tables
remain byte-identical. [Preparation](integration-preparation.csv), [version inputs](integration-versions.csv),
[relocation extents](integration-relocation.csv),
[changed instructions](integration-relocated-instructions.csv). The actual
new objects undergo admission and binding checks; no checker is bypassed.
The revised source fragment is reused, not a newly proposed optimization or
a complete build of the modified Linux translation unit.

mm_users is a conservative snapshot with extra references, not an ownership
or lifetime proof. Thread creation may race a snapshot. The previous lifecycle
failure still applies: code rollback does not undo retained VMA fragmentation,
and later mapping limits can still cause ENOMEM. Native changed-policy
comparison, full modified-source compilation, broader applications and general
state recovery remain open. No scheduler policy, kernel, verifier, authority,
JIT or budget is changed; the image retains its inherited2,048-subprogram cap.
