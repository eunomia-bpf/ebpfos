# Item15: capture existing guest interfaces

USECASE: collect on the next actual ext4/virtio-net Native/AOT run, before
items8/20. Use the frozen c6426300d8 image and its existing loader/bpftool;
no image, loader, producer or kernel build. This is read-only evidence for
the standalone report, not a publication gate. Record CC/LD/AR0/0/0.

Keep `capture/<package>/<native|aot>/<run>/` with these moments:

- `before/`: baseline immediately before starting the existing publisher.
  Also retain its existing pre-publication load receipt/log if present.
- `live/`: from the loader's existing `-- COMMAND` workload/hold interval,
  after successful publication and before that command exits. This is also
  the state **before unlink**; keep the loader alive while reading its FDs.
- `rollback/`: immediately after detach returns, then after the existing
  reclamation observation if that run already has one. Retain failed and
  partial transactions too. Do not mistake an OOM-truncated run for rollback.

For each moment save monotonic read begin/end, command/return code/stderr,
and the following files. Read independent inventories concurrently. Re-read
link information at the end of the capture; changed revision/epoch means
the sweep was not a coherent snapshot. Equal values alone do not prove
global coherence or prevent an intervening update.

| Missing inventory / checker field | Existing interface and exact evidence boundary | Moment and retained file |
|---|---|---|
| Linked entries, `bindings`, `entries` | `bpftool -j link show` includes ENTRY target BTF/program arrays, operations IDs, revision, detached, epoch/migration/reverse IDs in the frozen implementation. `/proc/<loader-pid>/fdinfo/<fd>` additionally exposes count/revision/detached and target/program pairs. Join actual target IDs through BTF with **all** producer entries, including table-only and unbound ones. | All three: `links.begin.json`, `links.end.json`, `fdinfo/<pid>/<fd>`. Keep actual `files.json`, `image.tsv`, `functions.tsv`, `operations.tsv`, `entries.json` once under `package/`. |
| Rules, scope policy, `rules`, `co_running` | KERNEL_RULE link info/fdinfo exposes policy prog ID, epoch, version count and detached; it does **not** enumerate the prepared version arrays or all decisions. Retain existing launch arguments and cgroup inode/path, `cgroup.procs`, `cgroup.threads`, `/proc/<pid>/cgroup`. `bpftool -j prog show` and `bpftool -j prog dump xlated id ID` describe the policy. Dump only its actual `map_ids` if any (`bpftool -j map dump id ID`); the standard cgroup predicate uses an embedded inode and kfunc, **not a presumed rule map**. Existing maps are not the internal rule list. | All three: `programs.json`, `policy-ID.json`, `maps.json`, `maps/ID.json`, `scope/`, `publisher-command.txt`. Preserve actual verified/trusted flags; `--verified-only` is compatibility syntax, not enforced policy. |
| Providers and edges, `providers` | `bpftool -j prog show`, `bpftool -j map show`, per-ID program info, map contents and loader receipt give resident IDs, map references, targets and actual execution tiers. `/proc/modules`, `/sys/module/<name>/refcnt` where present and `/proc/kallsyms` describe Native/module providers. BTF and retained producer catalog imports/entry bindings supply names/types; IDs alone do not establish a complete callee/type-version dependency graph or runnable entry. | All three: `programs.json`, `maps.json`, `maps/ID.json`, `modules.txt`, `module-refcnt/`, `kallsyms.txt`; once `btf/vmlinux`, relevant module `/sys/kernel/btf/<module>` or `bpftool btf dump id ID format raw`, plus existing catalogs. Record inaccessible files/errors. |
| References, `threads`, `active`, `queued`, `callbacks`, `decisions` | `/proc/<pid>/task/<tid>/{stack,status,wchan}`, FD links/fdinfo and existing tracefs workqueue/timer/scheduler records expose **observed** frames/holders/work. Save trace and per-CPU loss stats if already available. They do not enumerate suspended BPF frames, every escaped callback, decision refcounts or decision→provider ownership. Frozen `rule_tasks.c`/`kernel_rule.c` have no complete userspace decision/ref inventory. | All three: `tasks/<pid>/<tid>/`, `fdinfo/`; continuous existing records `trace/`. Missing full decision/reference inventory remains named open; an empty stack or drained workload is not `complete:true`. |
| Inverse and retirement journals, `journals`, `operation.unlink_order` | Existing `image-link --result PATH --jit-metadata ...` emits per-entry publication/restoration, program/target IDs, flags/errors and publish/detach timings in stdout. Its result is written during load and at final cleanup, **not at the live checkpoint**. Copy without replacing original. ENTRY link info exposes current generation and migration/reverse IDs; internal `entry_set` saved Native slots, retired generations and `entry_sharing_sets` journals are not exported by fdinfo/bpftool. No `/sys` journal file exists in this implementation. | Retain load-time receipt if observed under `before/transaction.json`; full final `transaction.json`, `publisher.stdout`, `publisher.stderr` at run root, plus live links. `rollback/` lookups may show present/ENOENT after detach; neither result proves no old references. Actual unlink order needs existing supervisor/syscall records, otherwise absent. |

`bpftool -j link show`, `bpftool -j prog show`, `bpftool -j map show` are
concrete commands, with output redirected to the named files. For individual
IDs use the same frozen binary. If it cannot decode a custom type, retain
the error and loader fdinfo instead; do not build a replacement. Follow FD
symlinks only to identify BPF objects; never read a process environment or
unrelated file contents. The workload child may have closed CLOEXEC FDs;
inspect the actual loader supervisor PID, not just that child. Do not pin
extra objects for this capture: extra holders change retirement observations.

## Files consumed by the existing checker

Raw bpftool/proc files are evidence, not a new auto-import format. Return
them through Git with a small `capture-index.csv` (`moment,file,command,rc,
read_begin_ns,read_end_ns,missing_reason`) and the **existing** two inputs:

- `publish-package.json` + `publish-state.json`, based on before-publication
  observations; `unlink-package.json` + `unlink-state.json`, based on live
  observations. Use the schema in [loader.md](../../../../verifier/tools/componentizer/effects/loader.md#current-binding-state-input).
  The existing `native/aot-publish/unlink-state.json` names in config.json
  can point to these captured states. `rollback/` is evidence of the outcome,
  not a replacement for the before-unlink snapshot.
- Map observed records to `providers`, `bindings`, `entries`, `rules`,
  `journals` and references only where they support those exact fields.
  Keep `complete` flags absent/false for partial inventories. An ordinary
  successful detach can support a retained transaction subpremise, but
  cannot fabricate `saved_before_publication`, a prepared inverse patch,
  `pending`, `remaining`, or a full provider/reference inventory.
- `snapshot`, `commit_snapshot`, `coherent` require actual prepare/commit
  observations. The frozen image-link has no pre-syscall snapshot hook or
  exported global binding snapshot lock; before/live sweeps and matching
  rule epochs do not supply that missing record. Do not invent equal labels.

The remaining composition records are separate: existing package dependency
imports, baseline/candidate source effects, full BTF shared layouts, field
authority/invariant/old-state contracts and executed normal verifier records.
Keep available inputs under `package/` or `contracts/`; otherwise name the
exact missing record. BTF supplies representation, not field authority or an
invariant. Successful trusted loads supply no normal verified verdict.
Likewise text-poke's successful quiescent transaction is protocol evidence;
there is no exported logical-operation/queued-decision census in that API.
This capture can resolve exposed state and bounded transaction facts without
promising discharge of obligations whose records the frozen image lacks.

Source basis checked read-only: frozen kernel `tools/bpf/bpftool/link.c`
(`show_entry_members`, KERNEL_RULE), `kernel/ebpfos/function_entries.c`
(`entry_link_info`, `entry_link_fdinfo`, `entry_set`), `kernel_rule.c`
(`rule_info`, `rule_fdinfo`), `rule_tasks.c`, `text-poke-epoch.c`; existing
loader `runtime/link/image_tiers.h` (`entry_receipt`, `write_tier_result`),
`image_link.c`, `component_version.c` info APIs and `cgroup_rule.c`.
