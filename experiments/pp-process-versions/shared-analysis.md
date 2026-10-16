# Memory objects shared between process views

Two BusyBox process groups concurrently use different versions of the same
memory split policy and exchange actual memory objects with `SCM_RIGHTS`.
A receiving process maps the creator's pages and calls the creator's bound
operations even though its own selected view differs. Both directions pass;
writes through a received mapping become visible in the creator's mapping.
This extends the earlier separate-mapping demonstration to shared data.

Raw: `results/pp-shared-objects-20261016-01/`. The compiled and native arms
run in separate four-CPU KVM guests. [Sharing results](shared-data/sharing.csv),
[lifetime](shared-data/shared-lifetime.csv), [operation costs](shared-data/operation-costs.csv)
and [individual samples](shared-data/operations.csv) are committed extracts.
Reproduce with `run.py --process-views --shared-objects --ownership
--reuse-objects results/pp-process-versions-20261016-13 --work SMALL_BUILD
--out NEW_RAW`, then `shared_report.py --run NEW_RAW --out EXTRACTS`.

The diagnostic memory file owns three allocated pages, a reference to its
immutable function table, and its VMA operations. Creation resolves the
process view once. Mapping an existing file takes its operations directly;
it does not consult the receiver's view. Linux's ordinary `vm_file`
references retain the file through mapping, splitting and fork. No new VMA
reference counter, task hook or policy-call wrapper is needed. No changes to
shared allocator or scheduler invariants are involved.

Each guest passes256 fresh-mapping policy/data checks, split evenly between
own and received objects, with workers moving across four CPUs. Two distinct
BusyBox process groups each keep their initially selected view during these
checks. The two objects contain24,576 unique bytes. Each group then changes
the last page of the received object; after socket barriers both groups
verify all49,152 bytes across their four held aliases. All object, table and
program descriptors close. Creating another object without a selected view
refuses with EBADF in both groups. Mapping ownership alone retains both
compiled program IDs. After fork and parent unmap, only child mappings
retain them; the children execute four final policy/data checks and unmap.
Both program IDs then disappear from the stock BPF registry. Module removal
succeeds. These are observed lifetime cases, not a general reclamation proof.

The same guests repeat the preceding five independent evolution/rollback
phases:360 fresh and10 old-mapping checks,20 workers/20 fork children,
eight compiled cold refusals, and separate native agreement
([outcomes](shared-data/outcomes.csv), [phases](shared-data/phases.csv)). The
four partial-preparation, response-copy and sole-mapping ownership controls
also pass ([extract](shared-data/ownership.csv)).

Per-call batch medians are9.482ns for each compiled version; native medians
are9.561/10.479ns ([callback costs](shared-data/costs.csv)). Each uses1,024
windows of1,024 calls; the largest compiled window averages100.58ns/call.
Lookup and pinning are outside that loop. The unchanged running Linux
`__split_vma` caller uses its existing `.may_split` slot and x86 indirect
thunk. Its disassembly and matching original source are retained in the raw
run. Binding adds zero version-selection instructions to this call path.
This structural result does not establish equal cache or branch-prediction
costs for arbitrary versions, and batch averages are not single-call tails.

Full userspace syscall brackets now include the costs excluded above.
Across the two groups, compiled median object creation costs97.33–106.42µs,
including allocation, table pinning and descriptor publication. Mapping
medians are2.88–7.02µs. Denying an interior `mprotect` costs0.56–0.705µs;
allowing the split costs3.43–4.80µs, excluding restoration of write permission.
The CSV retains all64 samples per operation/group/object version and their
maxima, including a2.246ms creation outlier. Creation excludes descriptor
close. These separate-guest, one-resident-copy observations establish no
speedup or causal cost difference between own and received objects.

Policy objects, stock verifier behavior and the Linux7.1.8 #63 GCC13.3 image
are unchanged. Fresh loads process6/8 instructions with independent global
verification. The original policy remains the retained, unmodified Linux
`special_mapping_split`; the evolved policy permits splitting these safe
diagnostic pages. Neither load root is attached. RT's cold typed linking
contract and immutable view API are unchanged; no verdict is reused and no
whole-image batch runs. This remains a memory-object diagnostic, not an
override of ordinary anonymous mappings, VVAR/vDSO policies, arbitrary direct
kernel calls or shared scheduler state.

After evidence commit4e5785b24 is pushed, remove the completed build tree: 169664512 allocated bytes ([receipt](shared-data/retirement.csv)). No live command, working directory or open file uses it. Raw output and borrowed RT/kernel inputs remain; zero PP build trees remain.
