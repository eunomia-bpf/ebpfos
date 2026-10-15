# RT / U / V handoff

RT: build the entire retained135-member source object with U's storage-aware
image and normal `ebpfos-native-kernel-globals` lowering. Construct the test
callers against that same image after binding source storage. Reuse existing
`.ksyms` declarations only with their complete matching allocation description.
Use actual `runqueues` through `bpf_this_cpu_ptr` for the checked runqueue
arguments. Keep all135 calls in the single load entry and keep every Linux
body separate. Relocate image-local instruction symbols before loading.

Preserve source writer rows as well as regenerated rows. Complete native ABI
prototypes may omit unused source formals, so rediscovery alone loses real
writes. When moving a retained row to a different image, require the complete
BTF type graph to match, retain the function/offset/size and use the actual
image's type ID. Do not infer an extra permission from a same-sized record.
For a native VAR typedef, analyze layout through its stripped type but declare
the write under the exact type retained by the real pointer. This run's sole
late metadata correction is calc_global_load_tick / calc_load_tasks:
record228→typedef33715, unchanged offset0/size8 and unchanged BPF object.

U: the published source-write path needs that nominal VAR typedef carried
through the pre-load declarations. This prototype consumed the concurrent
working-tree fix; its complete source and diff are frozen with the results.
The unmodified `243a38327`-era tool in the first snapshot instead emits228
and rejects. This commit includes no product-file change. The image itself
needs no repair for this refusal.

V: after those repairs, the next first failure is set_sched_topology storing
its untrusted `sched_domain_topology_level *` formal into the real
sched_domain_topology pointer global at3133. Destination type and write rows
now pass. Its input contract and actual caller need a valid stored-pointer
producer/lifetime. Requiring a checked trusted-or-NULL input, if justified by
the source interface, would still require every caller to establish that
precondition. Do not grant a pointer capability from a byte map, pointer bits,
a matching record name, a source NULL branch or the existence of the global.
No such repair is claimed or executed here.

The final complete object still refuses at13,243 processed under the normal
1,000,000 limit. The113 selected/14 support completed independent checks are
a refused prefix, not normal admission. Publish none of this135-member object
until all checks pass. Then apply the earlier shared caller-boundary shape:
pre-resolve/pin one complete graph, drain all actual enclosing callers once,
patch the complete direct-call set while they remain quiescent, adopt the new
graph and release the old graph only after its users drain. No per-function
activation accounting goes on the call path. Actual scheduler/IRQ/NMI callers,
state migration and ABI matching remain RT's integration obligations; the
four test callers in the preceding63-body prototype establish none of those.
