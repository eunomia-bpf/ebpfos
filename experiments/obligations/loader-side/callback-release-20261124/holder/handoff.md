# USECASE: keep escaped-code versions through rollback

Coordinator04:05 decision authorizes this experiment-side reference holder.
No kernel, image-link, library, verifier/JIT or application rebuild. Phobos
is offline: this is committed host preparation and a run handoff, not a
claim that the new holder has executed in a guest. Keep the existing image,
Native base, packages,2GiB/four-vCPU placement and application settings.

## Selection and lifetime rule

Every version whose code can store addresses into kernel memory must retain
the containing program graphs while any resulting slot can still be reached.
The284 reviewed records in ../stored-callback-sites.csv include53 direct
stores,45 source-reviewed handoffs and186 prepared table fields. Join every
containing object in each record to the actual loaded program ID through
the loader transaction's object/program_id pair, including duplicate private
copies. A short program name or the callback name alone is not this join.

The692 missing final IRs leave full escape coverage open. For these frozen
tests the selected unit is therefore the **whole loaded candidate version**:
all842 program IDs, including the42 loaded but unpublished roots. Retain
each actual program ID once per version; do not load the package again for
each policy update. The permanent image baseline is not a second dynamically
loaded version. New distinct loaded versions get their own holders and
ledgers; do not silently release an older holder to make room.

The independent holder is forked before the first bootstrap detach. It keeps
only the acquired program FDs and ordinary stdio, closing its inherited
links/maps/policies. Thus it preserves code without keeping a publication
attached. The parent reuses these same FDs for its prepared function array,
then closes its copies normally. The child verifies every inherited FD's
prog_id through /proc/self/fdinfo, writes its ready record atomically and
survives controller and image-link exit. It has no timer-based release or
release-on-controller-exit path. Retain it for the live inode/socket lifetime.
The current test keeps it until the VM stops executing; do not kill it as
part of userspace cleanup while the guest can still dispatch callbacks.
No object teardown proving all stored slots unreachable is observed here,
so no earlier release is implemented. A future release needs that actual
per-version object/subsystem lifetime evidence, not elapsed time or a flush.

## Committed change and commands

The existing segment controller in
experiments/usecases/component-composition/high-frequency-20261123/controller.py
implements --retain-stored-addresses. The existing network runner forwards
that flag and --retained-version only in within-boot mode. Defaults preserve
the historical runs. It uses the already mapped libcomponent.so/libbpf;
no build_library, new loader or program transformation is introduced.

Use the native-callback-mounted-config.json command from the original
component-within-boot experiment, with a new run name, plus these two options:

```
--retain-stored-addresses --retained-version ext4/upstream-native-2470
```

The exact core command is:

```
python3 experiments/perf/driver-upgrade/network.py --tree /workspaces/store/trees/edit-loop-native --applications /workspaces/store/apps/static --run 20261124-ext4-native-held-callbacks-01 --image native --package /workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470 --map-create-package /workspaces/store/trees/edit-loop-native/raw/case4-map-create-register-abi-20261123/native --within-boot-switches 10 --segment-seconds 30 --workload-disk /workspaces/store/trees/edit-loop-native/inputs/workloads/e4/disk.raw --build-data-disk /workspaces/store/trees/edit-loop-native/inputs/workloads/userland-data/workload-data.ext4 --capture-loader --capture-jit-program ext4_alloc_inode --capture-jit-program ext4_destroy_inode --capture-release-trace-offset 72 --retain-stored-addresses --retained-version ext4/upstream-native-2470
```

First use that command's existing --dry-run; confirm its generated controller
command includes the new flag and passes shell syntax checks. Queue only
after the new tool/data commit is available on phobos. Keep a fresh run/output
directory per boot; the holder does not overwrite a previous ready record.
No producer or component regeneration is requested. The running guest writes
/output/retained-version.json with holder PID, FD/program pairs, acquisition
time, reported code/memlock fields and holder RSS. Return it and collect
actual fdinfo/liveness again after final rollback; its acquisition file alone
is not a current-state observation. Preserve all holder startup failures,
including FD limits and missing libbpf/PID metadata, as failed runs.

## Which programs and how much retained memory

retained-programs.csv lists all842 program IDs/names and per-program memory
fields from the existing2494 live inventory. retention-plan.json joins all
284 sites to containing graphs, with no unmapped object among known sites.
IDs belong to2494 only: acquire the fresh run's IDs dynamically, never reuse
158 or another historical ID as an identity. For reference, constructor158
has reported JIT70,071B and memlock28,672B; its private callback also occurs
in other prepared graphs, all retained by the whole-version policy.

The historical whole-version sums are24,425,202B bytes_jited and14,872,576B
bytes_memlock. They are separate kernel-reported fields, **not** an exact
total physical-memory increment and not measurements of the new holder.
For every new version record fresh unique IDs, code/charged byte sums,
used map IDs and their unique charged sizes, BTF/allocator limits, holder
RSS, /proc/meminfo and relevant kernel slab/vmalloc observations. Do not
multiply shared maps or the same graph by the number of switches. Report
unaccounted/shared overhead explicitly. Compare post-rollback retention
within the actual guest; workload memory changes are not automatically
attributed to the holder. Repeated switches of the same prepared graph
should not create additional holders or grow its ID set.

## Test condition and evidence

Reuse Native within-boot repetitions with the same application segments.
Plan at least100 qualifying post-rollback conversion-work executions over
at least10 fresh Native boots; record the actual populations and every
failure, rather than reporting the planned counts as results. Continue
diagnostic repetitions if those conditions have not yet occurred.

A qualifying occurrence requires same-boot evidence of all of the following:

1. An inode initialized while the upstream constructor was selected remains
   alive across rollback. Keep an original open file/inode in the untimed
   diagnostic phase. Record constructor/work-slot identity using the existing
   JIT/BTF observer and available kprobe/tracefs facilities; derive offsets
   from the actual BTF. If that join cannot be observed, leave it open.
2. The original controller/image-link ownership has ended after final
   rollback, while the independent holder's matching FDs remain open. Merely
   selecting the image in an intermediate segment is insufficient: the old
   controller already held its graph in those segments before this fix.
3. That surviving inode queues rsv-conversion work **after** rollback and
   the worker executes the retained private ext4_end_io_rsv_work, with its
   same-boot callback/work address and execution completion recorded. Original
   application I/O or an untimed existing-file write/fdatasync diagnostic may
   exercise it; an fsync return alone does not establish that this work ran.
4. Join workqueue queue/start/end with the existing release/JIT-invalidation
   observations, program-private addresses and holder liveness. Count zero
   dispatches into an already invalidated callback interval. Missing probes,
   lost trace records or absent private-address correspondence leave that
   assertion open, even if the guest does not panic.2494's failed probes are
   not a passing zero. Record all registration errors and per-CPU loss stats.

Keep the untimed witness/holding phase outside the unchanged11 timed
segments. The original runner may need its existing supervisor barriers
kept open long enough for this phase; preserve workload processes/file FDs
and the holder throughout. Do not stop the holder along with the build-loop
or loader. The ready PID's FD set should remain one copy of the actual
version's842 program IDs at every sampled rollback point. Still run the
existing8,000-key, byte/ELF/Pg checks; functional failures remain failures.
Return raw outputs, per-boot qualifying counts, released-text dispatches,
unobserved joins, retention memory and every original receipt through Git.
No unsafe old-mode run is needed to recreate2472; retain its historical
counterexample as the before evidence.

## Standalone retirement report

The package input uses stored_address_sites and
stored_address_sites_complete:false while full IR is missing. Use the
actual transaction to generate program_bindings; retention-plan.json shows
the shape. A direct CSV path to ../stored-callback-sites.csv is also accepted
with the matching object→provider bindings. Refresh state.providers and
held_program_refs from real holder/process/fdinfo observations, preserving
kind, version, program_id and fdinfo_program_id, and true acquisition-before-
retirement only when the recorded ordering supports it.

Run the existing manual command after assembling those two inputs:

```
python3 -m verifier.tools.componentizer.effects.obligations --package /path/to/captured-package.json --state /path/to/captured-state.json --out /path/to/retirement-report
```

Return escaped-addresses.csv as well as all ten obligations. Known sites
can be covered by held program references while the full retirement/drain
obligation stays open for unknown IR, frames, callbacks and coherent state.
A provider still reachable from a site must not be marked physically
retired just because a holder protects it; the holder postpones reclamation.
The checker is report-only and does not attach to any product pipeline.

## will execution preparation, 11-24

The coordinator06:50 instruction moves these runs to will while phobos is offline. The paths and order are in ../will-20261124/run-plan.json. Its optional --callback-witness now creates ten1MiB files under the upstream policy before the first upstream timed segment begins, keeping the FDs across rollback. The guest supervisor resumes100 buffered writes/fdatasync calls only after wait(loader_pid) completes. These100 I/O calls are triggers, never100 claimed callback executions. Constructor JIT return probes fetch the actual callback field using the image BTF offsets; filtered workqueue queue/start/end and raw queue/worker probes record private callback addresses. Missing probes, lossy traces or an unjoined inode keep the witness open. The unchanged11x30s segments/10 policy updates precede the post-loader diagnostic. Current code is host preparation pending the restored image; no new guest success is claimed.
