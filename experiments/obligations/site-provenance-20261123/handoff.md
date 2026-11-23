# Retained site replay handoff

Item19 step1 selects the original and all five retained filemap_get_entry
packages through existing combine_load_files. It preserves object/frame paths
and groups different field-authority sidecars separately. Object bytes/BTF
stay intact. Existing export --verify-only --syscall-loader prepares the
original load arguments and changes logging only, at level15.
The selected data map gives each input a distinct logical basename: the
unchanged logger attributes open(2) by basename+program, and several retained
variants otherwise share object-0.o/filemap_get_entry. Actual object paths and
the producer's source_object references remain unchanged.
The standalone site_load adapter delegates to that unchanged logger and
also observes its copied instruction/func-info/line-info/native-sequence
buffers and program BTF. Saved site-inputs-attempt-*.json files are data
snapshots, outside the existing attempt-*.json verdict selection. They do
not modify syscall fields or the original exporter control.

USECASE runs on phobos-vt, where the five retained candidate maps exist.
For each arm (native and aot), use the following command first with --dry-run,
then through the existing queue (--kvm --lane USECASE --memory-gib 12):
```
python3 -m verifier.tools.componentizer.effects.sites replay --config experiments/obligations/site-provenance-20261123/config.json --out /workspaces/store/trees/edit-loop-native/raw/site-provenance-20261123 --image native
```
Change --image to aot for the other arm. Then collect:
```
python3 -m verifier.tools.componentizer.effects.sites collect --out /workspaces/store/trees/edit-loop-native/raw/site-provenance-20261123
```

Publish through Git replay.json, selected inputs/plan-*/origins.json and
files.json/image.tsv, each verdict/verifications.json (gzip is fine), notes.json.
Retain original objects and raw guest/run/verbose attempts. Also export the
new site-inputs-attempt-*.json records from that same verbose directory.
These contain the exact submitted indices and BTF graph. Also export the
selected retained ELF objects (data, not regenerated), or their existing
full numeric instruction/relocation/BTF/BTF.ext dumps and native-sequence
descriptors, to map submitted program indices to source/BTF access paths.
Record image metadata, job/trial, rc, CLI previews and workerCC/LD/AR0/0/0.
ENOSPC, ambiguous captures and absent inputs stay open. No producer runs.

The parser records the most recent printed instruction and source comment for
each emitted note. This is an attribution candidate, not a complete site map.
Frozen note_probe_read_scope emits A once per subprogram; later uses need
reconstruction from complete instruction/state history and submitted BTF
correspondence. Startup notes can lack a PC. Complete sampled option sets
do not imply complete site lists.

After collecting both arms, use the same standalone checker entry:
```
python3 -m verifier.tools.componentizer.effects.obligations --config experiments/obligations/site-provenance-20261123/review-config.json --out results/site-provenance
```
The equivalent relocated-data command is:
```
python3 -m verifier.tools.componentizer.effects.sites review --out /path/to/retained-replay-root --contracts experiments/obligations/site-provenance-20261123/filemap-boundary.json
```
Keep each arm's relative inputs/load directories when exporting records;
replay.json includes relative record locations, so Git transfers can be read
on VERIFY without access to phobos-vt's absolute raw paths.

Comparison requires source expression, actual BTF access path, opcode/value
and CFG guards. Each old event can justify one new event. An explicit site
grant must contain its full predicate and source origin and is reported as
an external contract. Stock rejection stays separate. Missing or truncated
logs, unresolved alias/call/native-sequence effects and A's deduplicated later
uses remain open. The kernel's actual emitted-note format is parsed; source
comments do not create notes. The stack pass intersects initialized bytes at
joins, follows frame aliases/spills and leaves opaque escaped-stack effects
open. New uninitialized reads and new shared-field writes are reported as
checker rejections. Rejected/open reports still return zero.

The first boundary table records the original page-cache acquisition,
reload/retry, release/return and RCU protocol, including Linux's __rcu field
and __acquires_shared/__releases_shared annotations. Numeric call order can
refute a declared order in the abstract CFG; successful same-object pairing,
inlined events and all exits require their own witness. This pass supplies
those limits explicitly and makes no fixed logic-error verdict in advance.

F source finding on pinned c6426300d8: git grep across kernel/ and include/
finds ebpfos_field_access only in include/uapi/linux/bpf.h (struct and load
ABI fields), with no executable kernel consumer. Those declarations do not
enforce per-field write sets. Item19's fallback is standalone bytecode write
comparison; the kernel stays frozen.
