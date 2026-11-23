# Retained upstream ext4: runtime attempts and Source record repair

The question is whether the different upstream ext4 implementation can be
loaded, published under the existing compilation/services workload, and
rolled back on the frozen Native and AOT images, followed by two cgroups on
different compositions. This item remains open.

The images are c6426300d8, with 2048MiB and four vCPUs on host pool0–3.
The per-file upstream selection and image headers/data are retained. Job2308
finished the 692-component preparation with842 entry objects, zero candidate
producer failures and zero native exceptions; executable sections total
47,831,792B. The reused baseline has840 entries and two historical producer
failures. Production counts establish available inputs, not live publication.

| Completed attempt | Native | AOT |
| --- | ---: | ---: |
| Initial prepare/execution input-path collision, before guest startup |2335|2336|
| Guest without an inner-loader serial copy:600s console inactivity, no final guest export |2341|2342|
| Guest with stage and original loader log copies |2344|2345|
| Trusted programs in the last completed inner load receipt |582|558|
| Inner publication shell status |137|137|
| Entry links / operation maps published |0 /0|0 /0|

Both diagnostic kernels explicitly OOM-kill image-link before publication.
Native records707,384KiB anonymous RSS for the killed loader and155,503
unreclaimable slab pages; AOT records694,984KiB and153,012 pages. Each page
is4096B in these guests. Both mount the data disk and finish service warmup.
No ext4 version is shown serving an application or rolling back. The last
partial publication.json says returncode0 because it was written after an
earlier successful individual load; its publication_attempted=false and the
process's137 status are essential. The changing pipeline_bug counts printed
while objects remain unloaded are intermediate ledger states, not final
verifier or compiler refusals. Execution tier is trusted.

The complete128 exported guest files per diagnostic arm, kernel logs,
partial transactions, scripts, host input records, queue receipts and full
logs are in oom-2344/oom-2345. Old2341/2342 guest output was not exported;
only its retained serial, command, input and memory records are available in
incomplete-2341-2342. No missing output is represented as a successful arm.

The controller previously released clients-go only inside the publication's
child. If publication failed first, workers waited forever. It now releases
them after the loader returns as well, preserving the failing publication
status. Such subsequent work is an image-version control and supplies no
published-version timings. Diagnostic logging is opt-in, leaving the original
loader arguments intact; original queued scoped commands remain unchanged.

The diagnostic LLVM plus three-service combination also OOM-killed cc1plus
after the loader had died and the loaded-program slab had been released.
That combination lacks a usable baseline in this memory setting. The next
run uses the already retained2114/2115 libbpf compilation plus services
workload, with the same2GiB/four CPUs and original service parameters.
The version holder now waits for both the build and all three client windows,
so a short compilation cannot withdraw a version before a30s service window
ends. Earlier LLVM outcomes remain fully retained.

A concrete Source serialization defect contributes to loader memory use.
Representative bound-0.o contains21,002 KOperation symbolic records for211
distinct mappings, taking734,968B. Identical mappings from linked Source units
were emitted repeatedly. The frozen loader copies this entire section per
object and retains it until transaction cleanup. Its code already frees the
libbpf object and raw ELF after each load, so those resources are not being
incorrectly blamed for retained copies.

The existing runtime-object packer now serializes each identical
(id,name) pair once in original first-occurrence order. Different mappings
remain, including conflicting names for the same ID. The frozen loader,
its input format, BPF instruction bytes, BTF, relocations and component
bindings are kept. The pack job reports byte comparisons for every other
section and semantic symbol/mapping comparisons over all842 objects. The
original compiler objects and pre-pack transaction maps remain retained.
No image, Native, backend, verifier, JIT or application binary is rebuilt.
The existing focused test2346 passed, including an intentionally conflicting
mapping and unchanged code/BTF checks; this is not guest publication evidence.

Global publication, application integrity under the new version, withdrawal,
measured differences and simultaneous scoped compositions still need their
actual runtime receipts. The standalone VERIFY result remains0 discharged /
80 open; capture.md has not arrived, and coherent guest inventories are not
inferred from these partial load records. Paper files remain untouched.
