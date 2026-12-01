# Component composition: per-process operating-system components

Question (paper row C1): can a whole component be replaced and composed per
process? The conditions the claim is judged on are listed below with where
each one is measured; the sections after them give the raw observations.

The table below is the design-time condition list. **The current answer, one
row per clause of the deliverable with the run that settles it, is "M10 status
against the claim's clauses" at the end of this file** — that is the table to
quote. Its driver row is settled by `agent-loopadd5-boot-20261113` (job 714):
**all four families witnessed 4 of 4 in both scopes**, so the composition
claim now covers the file path, the network path, the scheduler and the driver.

**On the current image the claim's tier status is two verified and two
trusted.** Job 1434, on the image linked 2026-11-17 14:58 from kernel
`4e83a3af00` and source `cdb4fc0e5f`, read `filemap_get_entry` and
`inet_hash_connect` **verified**, `alloc_pid` and `loop_add` **trusted**, in
all sixteen phases, from each phase's own transaction receipt. Sixteen of
sixteen phases also read `loader_rc 0`, `linked_entries 1`,
`restored_entries 1`, `other_task_executions 0` and
`shared_object_read_across_cgroups True`. The last of those is a possible
observation that never ran on this harness, not a measured zero — the field
behind it is absent on every row; see "`global_change` cannot fail on this
harness" below (CORE, 2026-11-18).

The same split was read before on job 1302 (kernel `c6acd9425e`, source
`b25c104fa1`), and an earlier pair on job 1125's image (jobs 1145–1147) read
one verified and three trusted. The split is therefore stable across the three
images measured, and current on the one in the tree.

**Two things to know before quoting a number from here.** First, which image it
came from: 713/714 (boots), 716 (cost) and 717 (LTP) ran on the build that was
in `inputs/aot.bzImage` before 15:13, while 728 (selftests) booted at 15:59 on
the later one — the table "Which image each measurement used" gives the boot
time for every run. Second, that the numbers have been read back from their
own files; "Which numbers have been checked against their files" lists what was
checked and what each check returned.

| condition | result | where |
|---|---|---|
| versions change behaviour, not tunables | **27** components with two bodies that both compile and differ in emitted code; each changes exactly one definition, verified per component. **On the widened pool this must be re-done at closure width**: no reached holder's closure differs whole against one release, so a version takes each file's text from the furthest release the image's headers accept (v6.16 for 31 of 36 files of the ext4_file_write_iter closure) | "The corrected pool in one boot", "Three selection defects", "The widened pool, and what a version must differ across" |
| components chosen by what the application executes | 6,589 of 6,650 eligible view-scope holders probed by kprobe, 293 reached; five methods a hooked `tcp_congestion_ops` table binds are then excluded, leaving 288 | "The pool at 293 reachable holders", "Three selection defects" |
| no already-hooked implementation counted | 13 struct_ops types read from the image's own `register_bpf_struct_ops` sites; the methods their tables bind are excluded | same |
| one boot, two processes, different compositions | `avg_vruntime` ran as program 13 in one cgroup and 19 in the other, then 52 and 58; witness-proven execution | "One boot, two compositions, one component" |
| several components per process | **11 components publish** in the 27-component boot, both sides each (21 of 54 phases) | "The corrected pool in one boot" |
| boundary below an existing hook | operations-table holders, with struct_ops-hooked tables excluded | "Which components and why ineligible" |
| applications continue | PIDs unchanged in all 54 phases of every boot that ran the pool (84/85, 85/86 in different boots), reaching 165,811–184,712 file rounds per application window; no phase reopens a file or socket | "The corrected pool in one boot", "The four measurements in one boot" |
| objects shared, not copied | one inode read by two processes through one descriptor; one cgroup's change does not slow the other | "A shared descriptor under two compositions" |
| descriptor between processes | SCM_RIGHTS transfer, receiver reads and exits 0 | same |
| blocked work outstanding across a switch | `read(2)` outstanding 2.0035–2.0038 s, returns after the switch; 54/54 phases complete a deferred AIO write and a fired POSIX timer across the link | "Descriptor transfer and a blocked operation across a switch", "The four measurements in one boot" |
| repeated publication and rollback | 21 of 54 phases publish, 8.10–8.50 ms each, detach 27–41 µs; each of the 21 links and detach-restores, and the other 33 are refused transactions that leave the image's entries in place | "The corrected pool in one boot" |
| code reclamation | 21/21 published phases: the program id is absent after the 3 s grace period **and** 24,576 bytes of BPF/module vmalloc are returned | "The four measurements in one boot" |
| interior calls stay direct | 5 direct BPF-to-BPF calls, 0 kfunc, 0 helper in the published objects | "Ordinary interior calls stay direct" |
| shared descriptor follows | the receiving process's composition, not the object's version | "A shared descriptor under two compositions" |
| shared-field agreement | 26 of 27 components' two bodies write the same set of fields; `inet_bind2_bucket_init` disagrees on `fastreuse`/`fastreuseport` | "Differential effects, checked where a static check can reach" |
| application restart or reconnection | none: no phase reopens, no socket changes | every run's snapshots |
| which task executed a version | one of 12 hardware hits resolves: `left-c17-0` under `swapper/2`; the others read zero (no task set at that stop) or a non-task value, and each row records the raw reading | "Attribution: which program, and now which task" |
| switch pause, application-side | plain window 30.6 µs–0.61 ms worst case; published window 8.35–12.04 ms median, so the switch is what the application feels, not the host's noise floor | "The four measurements in one boot" |

The plan's own list of what must be recorded is complete: executed versions
(witness-proven, per program id), object identities (the shared inode and the
one descriptor), original application PIDs and endpoints (unchanged in every
phase), consistency outcomes (26 of 27 agree on written fields, one reported
disagreement), publication pauses (loader control time and the application's
own measurement, against a baseline), reclamation (id absent and bytes
returned), interior calls (5 direct BPF-to-BPF, 0 kfunc, 0 helper) and the
descriptor-scope answer (the recipient's composition). Task naming is an
addition beyond that list, and its transport limit is stated below.

What is **not** established, and is reported as open:
- the reachable pool is thin on the ext4 read, write and open paths. The 27
  components come mostly from printk, the maple tree, RCU, scheduling and the
  network stack; `bio_add_page` is the block layer and `pipe_poll` the pipe
  path. The 6,650-holder eligibility came from the 11-10 discovery: CORE's
  gate removal and the 11-11 isolation image both landed after it, so the
  pool is expected to widen on the next discovery run.
- **Two of the claim's four classes are selected but not published.** The 27
  components cover file system (5), network (5), scheduler (4), a driver (1)
  and twelve others. The 11 that publish are network 2, other 5 and scheduler
  4: **no file-system component and no driver component has published yet.**
  All five file-system components and `memory_open` are refused by the
  verifier, each with a named verdict (table above). The largest family, five
  components, is a global-address lowering gap: a kernel symbol's address
  arrives as a scalar and the load through it is a plain load
  (`memory_open`'s `r4 = 0x0 ll` relocated to `random_fops`, and `devlist[]`
  indexed from `r3 << 2`). That is one lowering fix shared by five
  components, not five defects.
- Two refusals are layout, not lowering: `cubictcp_acked` and
  `tcp_data_ecn_check` read past this image's 712-byte `struct sock` (offsets
  1236 and 1576), so they need a newer image.
- `kernfs_name_hash` reaches 32,000,001 processed instructions and
  `__follow_mount_rcu` exceeds the jump-sequence bound, so those two need the
  budget the maintainer already approved. The loop-path functions
  (`insn_get_prefixes`, `ktime_get_coarse_real_ts64`) need the bounded-loop
  rule the design records as pending.
- `avg_vruntime`, `place_entity` and `vruntime_eligible` are run-queue state;
  their per-view difference still needs the proof the paper's scope section
  asks for. Measured: `avg_vruntime`'s two bodies differ in a weight helper
  that is a no-op unless `cfs_rq->sum_shift` is non-zero, so on this workload
  they execute different instructions and compute the same average.
- the two bodies of a shared object must agree on its field meaning
  (differential effects). effects.py now checks the field *sets*: 26 of 27
  agree, and `inet_bind2_bucket_init` is reported as disagreeing on
  `fastreuse`/`fastreuseport`. Equal values are not checked.
- reclamation is shown for the programs probed, not for every version.
- task attribution resolves on one of twelve hits, and the transport now
  explains the rest precisely. With `qemu.PhyMemMode:0` the stub translates
  *kernel text* (`m ffffffff812e2a30,8` returns instructions, ten reads out
  of ten) but answers `E14` for every direct-map address
  (`0xffff888100000000`, `0xffff88810cfa3d40`, `0xffff888200000000` all
  fail). The per-CPU area and every `task_struct` live in that direct map,
  so what the read reaches is the text mapping, not the kernel's full page
  tables. That is why one hit resolved (its slot read happened to fall in a
  range the mapping covers) and the others read zero or a stale value.
  Naming a task systematically needs a reader with the kernel's own page
  tables — a guest-side reader, or `PhyMemMode` off plus the direct map
  populated in the stub's view. The witness states the task when the read
  gives one and records the raw value otherwise.

Resources: repository revision and kernel commit are recorded in each run's
`observations.json`; raw guest transcripts are under
`/workspaces/store/trees/edit-loop-native/raw/components/<run>/`.

The sections below begin with the historical discovery diagnostics from job
221, which characterize the **old isolation inputs before rebuild job 224** and
are kept as history, not as coverage of the current image.

## Which components and why ineligible

There are 9,308 function holders (zero marked eligible), and 3,094 operations
holders (325 marked eligible). The rule is image-derived private closure
membership, not a handwritten subsystem or target list. Eligibility is the
reader's conjunction of runtime presence, complete observed inline ownership,
bound entries, absence of missing native holders and a nonempty entry set.
It establishes neither compilation nor verifier/load/execution success.

Four disjoint combinations account for all **12,077** ineligible components:

| Recorded reason combination | Components |
|---|---:|
| Unbound entries only | 2,561 |
| Incomplete inline ownership only | 2,109 |
| Both incomplete inline ownership and unbound entries | 5,633 |
| Boot-only and no runtime entry points | 1,774 |

Individual reasons overlap: 8,194 components have unbound entries, 7,742
have incomplete observed inline ownership, and 1,774 have each of the last
two flags. Missing native holders contributes zero in this catalog.

The following classification uses the source file of a function holder, or
the source files of an operations holder's entry methods. The actual syscall
table holder and its retained table-entry membership take precedence. Mixed
source families and unresolved owners remain separate. This is a classification
of **component holders**, not a count of functions reachable in each subsystem.
The syscall row is one large holder with **369 entry points and 8,834 members**;
it is not one syscall. Its only recorded blocking class is incomplete inline
ownership. Counts per individual reason overlap within a row.

| Holder source family | All | Eligible | Ineligible | Unbound entries | Incomplete inline ownership | Boot-only / no runtime entries |
|---|---:|---:|---:|---:|---:|---:|
| File systems | 945 | 14 | 931 | 619 | 663 | 102 |
| Network | 1,343 | 66 | 1,277 | 833 | 932 | 106 |
| Drivers | 1,543 | 27 | 1,516 | 1,066 | 961 | 183 |
| Scheduler | 182 | 1 | 181 | 157 | 125 | 17 |
| System calls | 1 | 0 | 1 | 0 | 1 | 0 |
| Mixed source families | 117 | 3 | 114 | 0 | 114 | 0 |
| Other core sources | 7,993 | 214 | 7,779 | 5,519 | 4,946 | 1,088 |
| Unresolved source | 278 | 0 | 278 | 0 | 0 | 278 |

Unbound entries further classify as `missing_entry` in 8,148 components,
`noinstr` in 39, and discarded text in 7. These rows count components bearing
each kind, rather than counting entry functions. Their generator is
[report.py](report.py); the committed extracts are [counts](results.csv),
[subsystems](results-subsystems.csv), [reason combinations](results-reasons.csv)
and [entry kinds](results-entry-kinds.csv).

## Generic mechanisms and limits

- **Unbound entries:** existing private page-table views and automatic binding
  can supply instruction bindings without a reserved global text slot. Global
  publication still needs automatically generated entries or the existing
  enclosing-holder closure. A new-image per-view discovery and actual live
  run must establish how much of the class this removes. Deferred and blocked
  work consistency remains a separate, unproved obligation.
- **Incomplete inline ownership:** capture and connect the Native compiler's
  DWARF, optimizer input/remarks, substituted-result caller graph and precise
  source scopes. A generic provenance repair can remove shared uncertainty
  across many holders; its actual effect must come from regenerated counts.
- **Boot-only / no runtime entry:** these 1,774 components are classified after
  init-memory retirement. A live binding mechanism does not resurrect the
  retired code. Boot/AOT execution and live replacement require separate rows;
  these flags cannot be counted as a successful runtime replacement.

Thus this historical global ratio falls far short of evidence for arbitrary
filesystem, driver, scheduler and syscall implementation replacement. Generic
mechanisms have identifiable targets, but their promised reach is not a result.

## Resource cost and next image

The old complete global catalog is **1,431,416,805 compressed bytes**; its two
scalar CSVs total **1,048,399 bytes**. The maintainer observed about 41 GB
resident, with an earlier 41.5 GB sample. The killed job retained no exact
maximum-RSS receipt. It held the shared tree for both scope passes; the
per-view result was not completed.

Job 228 generated this breakdown from the retained catalog with upstream
`jq --stream`, retaining only root/source/entry/flag facts. It took
**839.388 seconds**; Python's maximum RSS was **80,844 KiB**, and maximum child
RSS was **13,732 KiB**. These are analysis-process resources, not the old
reader's peak and not the new reader's performance. Raw inputs and outputs:

- `/workspaces/store/trees/edit-loop-native/inputs/components/catalog.json.gz`
- `/workspaces/store/trees/edit-loop-native/raw/component-history-221/`
- `/workspaces/store/trees/edit-loop-native/raw/steps-components-history-20261110/`

The committed queued target `components-history-report` runs:

```
python3 tools/eval/composition/report.py --catalog /workspaces/store/trees/edit-loop-native/inputs/components/catalog.json.gz --out /workspaces/store/trees/edit-loop-native/raw/component-history-221
```

Rebuild job 224 completed config, Native, tools, Source units, export, AOT and
boot. The replacement report path lazily reads one bitcode function body at a
time, retains compact graph facts and interned source/physical identities,
then releases the body. Both binding scopes share one source intake. It
streams scalar/source-holder CSVs and only the selected complete closure;
it leaves optional address-copy use analysis explicitly unperformed. It does
not add a compiler/verifier/runtime admission rule. Focused equivalence and
resource checks precede the single new-image discovery. Its actual peak,
output size and elapsed time remain pending; syntax success and tiny fixtures
cannot establish the full-image resource bound or the composition claim.

## Step 1: one whole closure replaced live on the compiled image (2026-11-10)

**Selection.** The pool is the 11-10 discovery on the isolation tree. Its
global scope marks 325 holders eligible (file systems 14, network 66,
drivers 27, scheduler 1, mixed sources 3, other 214). [reach.py](reach.py)
(job 249) put a kprobe on all 424 methods of these holders in a Native
guest while the experiment's BusyBox application ran for 30 s; 6 methods
of 2 holders were reached: `memory_fops` (mixed sources, 2 members) and
`cubictcp` (network, 11 members by discovery, 7 methods). The largest
eligible file-system holder, `bad_inode_ops` (21 members), runs only after
`make_bad_inode()`, which this image's file systems call on inode read
errors and for ext4's boot-loader inode; none of the 14 eligible
file-system holders was reached. The selected holder is therefore `cubictcp`, the largest eligible
closure the application reaches ([reach.csv](reach.csv)).

**Closure on the current tree.** [version.py](version.py) takes each
method's census unit: 9 functions, the 7 methods plus the 2 callees that
`cubictcp_cong_avoid`'s unit still copies privately. Every other callee is
a direct native call under the direct-call rule of 9662510514 (discovery,
which predates it, listed 11).

**Versions.** The baseline is the tree's prepared objects, the code the
compiled image runs. The candidate is one whole-closure compiler
transformation: the plan's loop unrolling (`version-object
--unroll-count=4`, then LLVM `loop-unroll`) and emission for BPF v3 in
place of v4. It changes the code of 5 of the 7 methods
(`cubictcp_cong_avoid` 2,688 to 2,928 BPF bytes, `cubictcp_acked` 944 to
976, `cubictcp_init`, `cubictcp_recalc_ssthresh`, `cubictcp_state`);
`cubictcp_cwnd_event_tx_start` and `tcp_reno_undo_cwnd` (128 and 40 bytes)
keep identical code ([versions-cubictcp.csv](versions-cubictcp.csv)). The
candidate computes what the baseline computes. Behaviourally different
versions are the COMPOSE workstream's next step. It was emitted without option
B's source tags (b4bc965ea7); it loaded with the export's tiers:
`cubictcp_init` and `cubictcp_state` verified, the other five trusted.

**Run.** [live.py](live.py) (job 253) booted `inputs/aot.bzImage`. The
application is one BusyBox shell ([workload.sh](workload.sh)) running
ext4 file activity on the loop disk and a loopback TCP stream between two
BusyBox `nc` (64 KiB every 10 ms). Each of two rounds published the
baseline, then the candidate, through `image-link` with all 7 methods in
one plan; `image-link` restored the compiled image's entries when the
phase ended. Results per phase are in
[live-cubictcp.csv](live-cubictcp.csv):

| Phase | Linked / restored | Publish / detach control | Methods executed | Stream blocks during phase |
|---|---|---|---|---|
| baseline-0 | 7 / 7 | 0.691 / 0.100 ms | 3 of 7 | 17 to 2,177 |
| candidate-0 | 7 / 7 | 0.691 / 0.077 ms | 3 of 7 | 2,275 to 4,425 |
| baseline-1 | 7 / 7 | 0.700 / 0.068 ms | 3 of 7 | 4,523 to 6,676 |
| candidate-1 | 7 / 7 | 0.695 / 0.073 ms | 3 of 7 | 6,772 to 8,927 |

- **Versions executed.** A QEMU hardware breakpoint on each loaded
  method's JIT address hit `cubictcp_cwnd_event_tx_start`,
  `cubictcp_cong_avoid` and `cubictcp_acked` of that phase's programs in
  all four phases. The candidate's `cubictcp_cong_avoid` JIT body is
  1,226 bytes against the baseline's 1,141, so changed code ran. The
  other four methods (connection setup, loss and undo) saw no event in
  the window.
- **Application continuity.** The same three processes (shell, `nc`
  server, `nc` client) with unchanged start times and the same two
  sockets appear in all 13 snapshots; the stream grew by about 2,150
  blocks (about 135 MiB) and the file loop by about 5,200 rounds inside
  each published phase; the application exited 0 after 21,749 file rounds
  and 9,052 stream blocks.
- **Switch pause.** The publication control operation for the 7 entries
  took 0.69 to 0.70 ms and the restoring detach 0.07 to 0.10 ms. These
  are control-operation durations; an application-side pause measure
  remains open, and debugger pauses make the witness runs untimed.
- **Interior calls.** `cubictcp_cong_avoid`'s object reaches its two
  private copies through 4 BPF-to-BPF calls in both versions, direct
  calls in the JIT image; every other callee is a direct native call. No
  dispatch is added.

Still open from the full experiment: per-process compositions, the other
classes, behaviourally different versions, deferred work, descriptor
transfer and code reclamation.

## Behaviourally different versions from a neighbouring release

Step 2 asks for versions of one eligible holder per class whose behaviour
really differs, produced by generic means. The candidates are not chosen by
name. `relatives.py` cuts every function definition out of the source file the
image records for each eligible holder, once per file, drops preprocessor
lines, comments and whitespace, and compares the definition text with the
image release's own (v7.1.8). A holder is a candidate when one of its own
functions differs. `alternate.py` then splices the release's definition into
the image's own copy of that file at the same span, and `versions.py` compiles
the image's text and the spliced text through the same Kbuild recipe, the same
pass groups and the same headers, and compares the emitted code.

Because only the holder's own definitions differ, the pair isolates the
implementation change: same file, same headers, same compiler, same
configuration. The pair is the version path's input; no wrapper, call site,
annotation or admission rule is added.

Four focused controls passed, one per class, each through that single path:
the source definition changed **and** the emitted BPF changed.

| class | holder | release | instructions | behavioural difference |
|---|---|---|---:|---|
| file systems | `fillonedir` | v7.0.8 | 17 → 16 | writes the dirent under `scoped_user_write_access_size` with a computed `dirent_size`, instead of a separate `user_write_access_begin` span with a manual end label |
| network | `ipv6_find_hdr` | v7.0.8 | 11 → 10 | bounds the extension-header walk at `IP6_MAX_EXT_HDRS_CNT`, returning `-EBADMSG` |
| drivers | `pci_restore_rebar_state` | v7.0.8 | 14 → 13 | refuses to interpret a rebar control read that failed, via `PCI_POSSIBLE_ERROR` |
| scheduling | `avg_vruntime` | v7.0.8 | — | uses `avg_vruntime_weight` and `div64_long` instead of `scale_load_down` and `div_s64` |

Each of these changes what the function does on real inputs, not a tunable and
not dead code: the header count is a new bound, the rebar check is a new
refusal, `avg_vruntime` changes the weighted average it returns, and
`fillonedir` changes how the copy into the user buffer is bracketed.

The same-path baseline is the control for the control. When the spliced text
equals the image's, the emitted code is identical: `function:sx_hashfn` from
v7.1 produced the same code because its v7.1.1 definition is the image's
(it exists only in the release's file, in a different function).

## What the image refuses, and why that is the layout check

A neighbouring release's definition is not automatically usable. Five
filesystem candidates failed to compile against the image's own headers, and
the failures are real layout differences, kept rather than retried by name:

| candidate | release | compiler refusal |
|---|---|---|
| `pidfs_xattr_get` | v7.0.8–v7.1.4 | reads `attr->xattrs` as `struct simple_xattrs *` and calls a five-argument `simple_xattr_get`; the image has `struct simple_xattr_cache` and a `list_head` |
| `__d_instantiate` | v7.0.8 | `no member named 'd_u' in 'struct dentry'` |
| `build_open_flags` | v7.2-rc7 | `use of undeclared identifier 'O_EMPTYPATH'` |
| `fileattr_fill_flags` | v7.2-rc7 | uses the newer `fileattr` carrier the image does not define |
| `fileattr_fill_xflags` | v7.2-rc7 | same |

So the mechanism admits a release version exactly when the image's headers can
express it, and the filesystem class needs the sixth-ranked distinct holder
before one compiles. That is reported, not worked around.

## Scope

These controls establish that the version path produces a real implementation
change without handwritten glue. They are not the composition experiment: no
application ran, no version was published, and no two processes were given
different versions. Per class and per candidate, the emitted difference is the
only claim.

## Per-process composition, measured on what the application executes

The maintainer's audit of the first per-cgroup attempts found versions the
configuration never runs (an i386-only syscall path, IPv6/netfilter-only
callers, a resume-only driver hook, run-queue state). Selection now follows
the image and the workload:

- `reach.py` puts one kprobe on every eligible holder's entries and runs the
  experiment's unmodified BusyBox workload in a guest. On the reloaded image
  it probed **6,589 of 6,650** eligible view-scope holders and recorded
  **252** the workload actually reached: file systems 50, network 37,
  scheduler 19, drivers 4, other 142.
- `hooked.py` reads the struct_ops types the image itself registers for BPF
  (`register_bpf_struct_ops(&x, TYPE)`): 13 types, including
  `tcp_congestion_ops`, `sched_ext_ops`, `Qdisc_ops`, `hid_bpf_ops`,
  `smc_hs_ctrl`, `io_uring_bpf_ops`. A holder whose operations table is one
  of those is excluded, because the claim is about code below existing hooks.
- `relatives.py` and `pair.py` take that reachable list, so the version
  search compares only holders the workload runs.

Reachable holders with a neighbouring release that changes their own
definition, by entry hits: `avg_vruntime` 330,737; `vruntime_eligible`
289,005; `pipe_poll` 237,917; `place_entity` 121,712; `inet_recvmsg`
116,930; `build_open_flags` 49,172; `str2hashbuf_signed` 17,265;
`inet_ehashfn` 12,895; `__d_instantiate` 8,642.

Two pairs compiled against the image's headers and changed their emitted
code: `pipe_poll` (v7.2-rc7: `poll_usage` is written only when unset) and
`avg_vruntime` (v7.0.8: `avg_vruntime_weight`/`div64_long`).
`inet_recvmsg` and `build_open_flags` were refused by the image's headers;
`__d_instantiate` needs the newer `dentry.d_u`; `ext4_inode_csum` and eight
others have no release difference at all.

### One boot, two compositions, one component, measured

`scoped.py --pair pair-reachable/pair.json --run scoped-reach-1`, one round,
witness on. The guest booted `inputs/aot.bzImage`, mounted cgroup2, and ran
two unmodified BusyBox workloads, one per cgroup.

| phase | cgroup | component | loader rc | linked | restored | continuing | version executed |
|---|---|---|---:|---:|---:|---|---|
| left-c0-0 | left | `pipe_poll` | 1 | 0 | 0 | yes | — |
| right-c0-0 | right | `pipe_poll` | 1 | 0 | 0 | yes | image body (1) |
| left-c1-0 | left | `avg_vruntime` | 0 | 1 | 1 | yes | **v7.0.8 body (1)** |
| right-c1-0 | right | `avg_vruntime` | 0 | 1 | 1 | yes | — |

The two sides' published identities differ: `avg_vruntime` is **program 13**
in the left cgroup and **program 19** in the right. The witness (QEMU
hardware breakpoint on each loaded entry's JIT address) shows the v7.0.8 body
executing while the left cgroup was published and the image body executing in
the right cgroup; the same component therefore ran as two different
implementations in one boot. Both applications kept their PIDs and start
times throughout, and the left publication lasted **8.08 ms**
(8,077,005 ns) with a 40 µs detach.

`pipe_poll` published nothing: both sides' loads were refused (rc 1) by the
verifier — `R8 cannot write into rdonly_untrusted_mem`, 7 instructions
processed, relying on option A — so the component is reported as refused
rather than counted. Its pair compiled, so the refusal is at load time and is
kept as such.

The program-id lookups after detach returned the loaded ids on both sides
(`query_rc 0`), i.e. the kernel still held a reference: reclamation after the
final grace period is not yet observed, and is reported as pending rather
than claimed.

Limits: this is one component and one round. `avg_vruntime` is run-queue
state, so its per-view difference still needs the proof the paper's scope
section asks for; the run establishes that the mechanism publishes, executes
and restores different bodies per cgroup for a component the workload runs,
not that the difference is semantically correct for shared scheduler state.

### Repeated publication and rollback, four reachable components

`scoped-reach-2`: two rounds, four reachable components (eight per-component
phases per round order, sixteen in all). Both applications kept their PIDs
and start times in every phase; cgroup2 mounted; both workloads ran to the
end.

| component | rounds published | published in | executed (witness) | ids per round |
|---|---:|---|---|---|
| `avg_vruntime` | 2 of 2 | both cgroups | left, both rounds | 13 / 19, then 52 / 58 |
| `inet_ehashfn` | 1 of 2 (right only) | right cgroup | — | 38, then 77 |
| `pipe_poll` | 0 | — | right cgroup image body | — |
| `str2hashbuf_signed` | 0 | — | — | — |

Six publications completed with their detach: `avg_vruntime` 7.96 ms and
8.01 ms (rounds 0, 1) on the left and 8.01/7.96 ms on the right,
`inet_ehashfn` 8.12 ms and 8.09 ms on the right; detach 25–30 µs each. Each
round's ids differ from the previous round's, so the versions actually
changed from round to round rather than being reused.

Two components are reported as not published and their causes are kept, not
worked around:
- `pipe_poll` — verifier `rdonly_untrusted_mem` (option A), both sides;
- `str2hashbuf_signed` — refused on load in this image, and `inet_ehashfn`'s
  left body was refused while its right body published.

The witness proves execution for `avg_vruntime` on the left in both rounds
(the changed body) and for `pipe_poll`'s image body on the right; where the
witness recorded no hit, the phase is reported as not observed rather than
assumed.

## Version production on the paths the workload executes

The maintainer asked for neighbouring-release versions on the ext4 and TCP
paths. The reachable set supplies the targets; 49 reached holders lie on
`fs/ext4/`, `net/ipv4/tcp*`, `net/ipv4/udp*`, `net/core/sock.c`,
`fs/read_write.c`, `mm/filemap.c`, `fs/pipe.c`, `fs/open.c`, `fs/dcache.c`
and `fs/inode.c`. Comparing every release tag the kernel clone carries (6.12,
6.16, 7.0, 7.0.8–7.1.8, 7.2-rc7):

| outcome | holders |
|---|---|
| changed body, compiled, code changed | `pipe_poll` (7.2-rc7), `avg_vruntime` (7.0.8), `str2hashbuf_signed` (7.2-rc7), `inet_ehashfn` (7.0.8) |
| changed body, refused by the image's headers | `ext4_inode_csum` (6.12: the checksum helpers take an extra argument), `inet_recvmsg`, `build_open_flags`, `__d_instantiate` |
| same body in every release carried | `rw_verify_area`, `timestamp_truncate`, `tcp_stream_memory_free`, `mb_find_buddy`, `tcp_chrono_stop`, `tcp_tso_segs`, `tcp_send_mss`, `inode_just_drop`, `d_op_flags`, and 8 more |

`rw_verify_area` was checked directly to confirm the report is not an
extractor artefact: its definition is 567 characters of code in 6.12, 6.16,
7.0 and 7.1.8, identical across all four, although `fs/read_write.c` itself
changed substantially. The extractor's answer is therefore a real fact about
the function, not a parsing failure.

`relatives.csv` had been built over `v7*` tags only, so a function unchanged
across 7.x was called "no release difference" without ever being compared with
6.12; pair.py now passes every tag the clone carries.

No reached function has one of the repository's real-fix pairs (103 pairs over
97 functions), so on this image the neighbouring-release route is the
available generic source of behaviourally different bodies for the ext4/TCP
paths, and it yields four components, two of which load and publish.

### Continuity and per-phase progress (scoped-reach-3, snapshots fixed)

The earlier runs' snapshots were written under the left application's PID
because `snap.sh` replaced its own positional parameters with the PIDs; the
name is now kept separately. With that fixed, two rounds over four reachable
components show both applications progressing across every phase:

| | before | after |
|---|---:|---:|
| left application file rounds | 8 | 20,793 |
| right application file rounds | 8 | 20,495 |
| left stream blocks | 3 | 6,553 |
| right stream blocks | 4 | 6,553 |

PIDs stayed 84 and 85 throughout, both sockets stayed open, and every phase
advanced both counters (a typical phase: left 3,358 → 3,360 rounds while the
left cgroup had the v7.0.8 `avg_vruntime` published). So the switch did not
stop the application: it kept completing work while the kernel ran a different
implementation for one process.

Six publications completed in this run: `avg_vruntime` 8.03/8.02 ms and
8.04/8.16 ms, `inet_ehashfn` 8.07/8.12 ms, detach 24–32 µs. Program ids were
13/19 in round 0 and 52/58 in round 1 for `avg_vruntime`, 38 and 77 for
`inet_ehashfn`.

Post-detach lookups return all six ids (`query_rc 0`), so the kernel still
holds references to each published program after the loader closes its
descriptors. Reclamation after the final grace period is therefore **pending**
and is not claimed; the loader probe cannot distinguish an outstanding
reference from an ID that has outlived its executable memory.

### Paired measurement against one composition (scoped-paired-1)

Each round runs the same workload over the same wall-clock window twice: once
with no publication (`plain-N`), then once per component with that component
published in one cgroup. Windows are sequential, 15 s nominal; the published
windows measure 16.83–16.95 s of guest uptime because the witness pauses add
time, so rates use measured durations, not the nominal hold. Work completed is
each application's own file-round counter, which only that application writes.

| window | seconds | left rounds | right rounds | left/s | right/s |
|---|---:|---:|---:|---:|---:|
| plain-0 | 15.01 | 3,991 | 4,000 | 265.9 | 266.5 |
| plain-1 | 15.00 | 4,164 | 4,164 | 277.6 | 277.6 |
| plain-2 | 15.01 | 4,100 | 4,098 | 273.2 | 273.0 |
| left-c1-0 | 16.95 | 4,381 | 4,620 | 258.5 | 272.6 |
| left-c1-1 | 16.87 | 4,300 | 4,538 | 254.9 | 269.0 |
| left-c1-2 | 16.87 | 4,320 | 4,560 | 256.1 | 270.3 |
| right-c1-0 | 16.95 | 4,595 | 4,372 | 271.1 | 257.9 |
| right-c3-0 | 16.83 | 4,483 | 4,267 | 266.4 | 253.5 |
| right-c1-1 | 16.95 | 4,552 | 4,319 | 268.6 | 254.8 |
| right-c3-1 | 16.85 | 4,542 | 4,309 | 269.6 | 255.7 |
| right-c1-2 | 16.94 | 4,554 | 4,327 | 268.8 | 255.4 |
| right-c3-2 | 16.85 | 4,445 | 4,223 | 263.8 | 250.6 |

Plain median **273.1 rounds/s** (6 windows). The cgroup that ran the changed
`avg_vruntime` body: median **255.4 rounds/s** = **0.935** of plain. The
other cgroup, untouched in that window, ran **269.0** = **0.985** of plain.

Two observations, and only two, are supported: the version running in one
cgroup does not slow the other cgroup appreciably (0.985, within the spread of
the three plain windows, 265.9–277.6), and the side running the changed body
completed 6.5% fewer rounds in these windows. The second number is **not
attributed to the version**: the published windows are longer, they follow a
witness pause, and `avg_vruntime` is run-queue state whose per-view difference
still needs the proof the paper's scope section asks for. It is reported as the
paired observation it is, not as a performance claim.

Nine publications and nine detaches completed in this run with the same
structure as before; `avg_vruntime` executed (witness) in every left window
and `inet_ehashfn` published in every `right-c3-N` window. Both applications
kept PIDs 84/85 and their sockets throughout, and total progress reached
52,867 / 52,241 rounds by the end of round 2.

### Several components in one transaction per process (scoped-combined-2)

`--combined` publishes every component of one side's composition through a
single `image-link` transaction. With the two components that load on this
image (`avg_vruntime` and `inet_ehashfn`), two rounds gave:

| phase | rc | linked | restored | continuing | version executed |
|---|---:|---:|---:|---|---|
| left-all-0 | 1 | 0 | 0 | yes | image body (1) |
| right-all-0 | 0 | **2** | **2** | yes | — |
| left-all-1 | 1 | 0 | 0 | yes | image body (1) |
| right-all-1 | 0 | **2** | **2** | yes | — |

The right cgroup published **both components in one transaction**
(`avg_vruntime` as program 12, `inet_ehashfn` as program 10) and restored
both. PIDs 85/86 stayed unchanged, and progress went 8 → 18,572 / 17,985
rounds.

The left side failed as a whole both rounds, and the cause is one component:
`inet_ehashfn`'s v7.0.8 body needs an address for the kernel symbol
`inet_ehashfn.___once_key`, which this image does not export (`ldimm64 failed
to find the address`, -ENOENT). Because `--keep-native` retains an object
only when its failure is a *missing JIT image*, a relocation failure like this
one aborts the whole side rather than being absorbed. That is the honest
trade: per-component transactions publish the components that load
(scoped-reach-3), while one combined transaction needs every component of the
side to load.

Window counts from this run are not used for the paired comparison: the left
side never published, so its windows measure the failed-transaction path
(0 rounds recorded, since the loader aborted before the workload ran), and the
right-side windows are 15 s of plain work.

### Descriptor transfer and a blocked operation across a switch (scoped-state-2)

`state.c` is a guest controller, built by the shared measure Makefile, that
runs inside the published window. Two rounds, two components, witness on; six
phases published (left `avg_vruntime` and right `avg_vruntime`/`inet_ehashfn`
per round and on the second component). In **all six** published windows:

| observation | result |
|---|---|
| descriptor sent with SCM_RIGHTS | sent, received, child read 1 byte, receiver exit 0 |
| parent reads through its own reference | 2 of 2 (before and after the transfer) |
| read(2) outstanding when the switch happened | returned after 2.0035–2.0038 s |

So a live `struct file` and its inode crossed a process boundary while one
process's kernel implementation was published and rolled back beneath both of
them, and both processes reached the same object: not a copy. The blocked
`read(2)` was outstanding for the whole switch and its wakeup ran after it.

Both applications kept PIDs 84/85 and advanced from 5 to 50,310 / 49,669
rounds across the run, so the composition changed under live traffic.

What this does **not** say: whether a descriptor shared between processes
follows the object's version or the receiving process's composition. Both
processes here are in the left cgroup for the left phases and the right for
the right, so the two coincide. The separating case — two processes in
different cgroups sharing one descriptor — needs the composition to be
attached to the object rather than the task, which is the per-object selection
the design describes and this image's cgroup rule does not implement.

## A wider sweep of reachable versions

Re-running the pair search over **every** reached holder that any release
changes (16 holders, all tags the clone carries) yields six components with
two bodies that both compile and differ in emitted code:

| component | release | source | emitted difference |
|---|---|---|---|
| `avg_vruntime` | v7.0 | `kernel/sched/fair.c` | 9 instructions, 7 lines |
| `place_entity` | v7.0 | `kernel/sched/fair.c` | 6 instructions, 2 lines |
| `vruntime_eligible` | v7.0 | `kernel/sched/fair.c` | 8 instructions, 11 lines |
| `inet_ehashfn` | v6.12 | `net/ipv4/inet_hashtables.c` | 24 instructions, 85 lines |
| `pipe_poll` | v7.2-rc7 | `fs/pipe.c` | 6 instructions, 12 lines |
| `str2hashbuf_signed` | v7.2-rc7 | `fs/ext4/hash.c` | 4 instructions, 7 lines |

`inet_ehashfn` from v6.12 is the widest difference found so far (85 changed
instruction lines): the 6.12 body seeds the hash inside the function instead
of reading the already-seeded secret.

Ten holders have a release difference but no usable version: `__d_instantiate`,
`__hrtimer_set_next_event`, `__hrtimer_setup`, `build_open_flags`,
`inet_recvmsg`, `balance_stop`, `format_decode`, `hrtimer_active`,
`blk_rq_merge_ok` and `cubictcp_init` either fail the image's headers, or the
optimizer erases their source difference so the emitted code is identical.
Both outcomes are recorded, not worked around: **a source difference that the
optimizer erases is not a version**.

The instruction counts are stable: rebuilding `pipe_poll`'s baseline in a
second attempt produced the same 16-instruction body, and the two candidates
differ as expected (v6.12 writes `poll_usage` unconditionally, 16
instructions; v7.2-rc7 guards the store, 6).

### Six components per side, two rounds (scoped-six-1)

With the wider sweep's six components, one boot publishes per component into
one cgroup and the other side gets the image bodies. Fourteen of the 24
phases published (linked and restored entries non-zero); the rest are the
components whose bodies this image refuses, reported with their causes.

| component | published | version executed (witness) |
|---|---|---|
| `avg_vruntime` | both cgroups, both rounds | left, both rounds |
| `place_entity` | both cgroups, both rounds | left, both rounds |
| `vruntime_eligible` | both cgroups, both rounds | left, both rounds |
| `inet_ehashfn` | right cgroup, both rounds | — |
| `pipe_poll`, `str2hashbuf_signed` | not published | — |

Both applications kept PIDs 84/85 and advanced from 6 to **99,423 / 99,150**
file rounds across the run.

Paired against the same boot's plain windows (46.8–47.0 s each):

| window set | median rounds/s | ratio |
|---|---:|---:|
| plain (2 windows, 4 side readings) | 125.9 | — |
| cgroup running a changed body (14 phases) | 118.1 | **0.938** |
| other cgroup in the same windows (14 phases) | 124.6 | **0.990** |

The untouched side is again within the plain spread, so the compositions do
not slow the peer. The changed side's 6.2% is the same order as the
single-component run's 6.5% and is reported as the paired observation it is,
not as a performance claim: the published windows are longer than the plain
ones, and three of the four changed bodies are scheduler run-queue state whose
per-view semantics still need the proof the paper's scope section asks for.

### A shared descriptor under two compositions (scoped-split-1)

The open question was whether a descriptor shared between processes follows
the object's version or the receiving process's composition. `state.c` gains
`split`: the parent holds an inode and sends its descriptor with SCM_RIGHTS to
a child that has first written its own pid into `right/cgroup.procs`. That
target is hardcoded to `right` in the `split` line `scoped.py` writes into
`w.sh`, on **every** phase, while `image-link --cgroup` puts that same `w.sh`
into the phase's own side (`runtime/link/image_link.c:1072`, the `openat`
of `cgroup.procs` inside the child's `if (cgroup)` branch). So the two
processes are in different cgroups on a `left` phase (parent `left`, child
`right`) and in the **same** cgroup on a `right` phase (both `right`); both
reach the same `struct file` and inode either way. The crossing claim rests on
the `left` phases. `shared_object_read_across_cgroups` does not test
membership — it is `'split child read 1 byte'` alone (`:626`, `:659`) — so it
reports `True` on both halves.

In **all six** published windows of scoped-split-1:

| observation | result |
|---|---|
| child joined the other cgroup | yes (before receiving) |
| descriptor received and read | yes, 1 byte, receiver exit 0 |
| parent's own reads through its reference | 2 of 2 |
| same inode in both processes | yes — one open, one send |

The cgroup rule selects by the *operation's* cgroup, which is the calling
task's and its ancestors. A descriptor crossing processes therefore changes
composition along with the receiving process, not with the object: the same
open file is interpreted by the left cgroup's body when the parent reads and
by the right cgroup's body when the child reads. That is what the mechanism
implements, and it is stated here as behaviour, not as a compatibility
guarantee: the two bodies act on one inode's state, so their field
interpretation must agree, which is exactly the differential-effects
obligation the design describes and this run does not check.

Applications kept PIDs 84/85 and advanced 5 → 54,378 / 53,665 rounds.

### Ordinary interior calls stay direct (measured on the published objects)

The claim's sentence "ordinary interior calls remain direct" is a property of
the objects that get loaded, so it is counted from them. A BPF call
instruction's source field says what it reaches: 1 is a BPF-to-BPF call, a
direct jump to another subprogram of the same object; 2 a kfunc; 0 a classic
helper.

Every body the six components publish, counted over the executable sections
of the object `image-link` loads:

| component | image body | neighbour body |
|---|---|---|
| `place_entity` | 1 local | 1 local |
| `inet_ehashfn` | 0 local | 3 local |
| `avg_vruntime`, `pipe_poll`, `str2hashbuf_signed`, `vruntime_eligible` | 0 | 0 |

Totals: **5 direct BPF-to-BPF calls, 0 kfunc calls, 0 classic-helper calls,
0 other**. No dispatch, trampoline or indirection is inserted between a
component's entry and its interior calls: the entry is linked by entry
replacement, and everything below it stays a direct call. `inet_ehashfn`'s
v6.12 body calls three interior helpers directly, which is why it is the
useful case here.

The count is small because these components are leaves or near-leaves; it
establishes the property for what was published, not for a deep closure.

### Code reclamation, observed (scoped-reclaim-2)

Earlier runs reported reclamation as pending because the loader's lookup ran
before the final grace period, where a found id does not distinguish a live
reference from a released program. The probe now belongs to the experiment:
after the loader has closed every descriptor it held, the guest sleeps and
asks the bpf syscall for each id. A released program's id disappears; a live
reference keeps it findable.

| phase | program id | at detach | after 3 s |
|---|---:|---|---|
| left-c0-0 | 5 | present (rc 0) | **absent, ENOENT** |
| right-c0-0 | 11 | present (rc 0) | **absent, ENOENT** |
| right-c1-0 | 22 | present (rc 0) | **absent, ENOENT** |

So the published body's program was still referenced while the loader held
it, and was gone three seconds after the last reference closed: the code is
reclaimed, and the id can be reissued. This is the first observation in this
experiment that shows retirement rather than merely a closed descriptor.

The same phase shows both sides of the claim: `left-c0-0` published its
version (linked 1, restored 1) and the witness recorded the version executing
before it was reclaimed.

Reclamation is shown for these three programs, not for every version ever
published; the probe costs three seconds per phase, so it runs on demand.

### Which binding scope the workload can actually use

Both discovery scopes were sampled with the same kprobe workload, so the
choice between them is a measurement rather than a preference.

| scope | eligible holders | entries probed | reached | reached holders |
|---|---:|---:|---:|---|
| global (`inputs/components`) | 325 | 422 | 6 | 2 (`memory_fops` 51,209 hits, `cubictcp` 17,753) |
| per-view (`inputs/components-view`) | 6,650 | 6,589 | 252 | 252 |
| per-view, 27,006-holder catalog (job 467) | 27,006 | **26,833** | **2,669** | 2,669 |

The 27,006-holder catalog is the current discovery. 173 of its definitions
the kernel's probe parser refuses one at a time; they are named in that run's
`skipped.txt`. Every other eligible holder's entries were probed, and the
workload reaches **2,669 holders** instead of 252, which fills all four
implementation classes: file systems 868, network 352, drivers 46, scheduler
172, other 1,231. On this set no holder is excluded for an already-hooked
struct_ops table (`raw/components/selected-view-6`). The composition runs
below were made on the narrower set; the wide set is the pool the next boot
must use.

The global scope has 325 eligible holders and the workload reaches two of
them, because global eligibility requires a reserved text slot for every
entry: most holders in this image have none, so they are not candidates at
all. Per-view eligibility admits them, and the workload reaches 252. The
composition experiment therefore uses the per-view catalog, and the global
scope's two reached holders are the ones step 1 and the earliest runs used.

`cubictcp` is in that global set and is excluded here on the other rule: its
operations table is `tcp_congestion_ops`, one of the 13 struct_ops types the
image registers for BPF, so it can already be replaced upstream.

### The pool at 293 reachable holders: 19 components (sweep, first pass)

This section records the first sweep of the 293 reached holders, before the
three selection defects described below were found; the corrected figures
are in "Three selection defects, and the pool they changed" (27 components)
and "The corrected pool in one boot".

With the device work inside the probe window the reachable set is 293, and
sweeping every one of them across the release tags gives, per
`raw/components/pair-all-293/attempts.csv` (363 rows, 293 distinct holders):

| outcome | rows | holders |
|---|---:|---:|
| two bodies, both compile, emitted code differs | 19 | **19** |
| source differs, the image's headers refuse | 56 | 48 |
| identical source in every release | 218 | 218 |
| source differs but the optimizer erases the code difference | 53 | 28 |
| compiled with the release body, code unchanged | 17 | 17 |

The earlier table read these as one holder each and carried only four of the
five outcomes, so it summed to 310 with a 53-row class missing. The file does
not record which releases were compared — `relatives.csv` beside it stores
only holder×release rows that *differ*, so its 11 releases are a subset of
the comparison set, not the set itself — and the commit that wrote this
section (`a94e331cf0`) said 15 tags, which the clone no longer corroborates
(it carries 21). Read the counts, not the tag number.

The 19, by class: file systems 5 (`__follow_mount_rcu`, `kernfs_name_compare`,
`kernfs_name_hash`, `pipe_poll`, `str2hashbuf_signed`), network 2
(`inet_bind2_bucket_init`, `inet_ehashfn`), scheduler 4 (`avg_vruntime`,
`place_entity`, `update_deadline`, `vruntime_eligible`), and 8 others on paths
the workload runs (`bio_add_page`, `insn_get_prefixes`, `fault_in_readable`,
`get_data`, `mas_prev_setup`, `mas_walk`, `rcu_gpnum_ovf`, `text_poke_memcpy`).

Two of these are new classes of evidence compared with the six-component run:
`bio_add_page` is the block layer's page-merge path, exercised by the loop
device, and `kernfs_name_hash`/`kernfs_name_compare` are on the sysfs lookup
path every device operation walks. That is 19 components from an image-derived
reachable pool, each with two implementations the image's own headers accept.

"Optimizer-erased" is now a counted outcome rather than a footnote: 17 holders
have source that differs and code that does not, and none of them is claimed
as a version. Both figures moved when the defects below were fixed: 26
components for this pass's builds, and 10 optimizer-erased, of which 7 had
been erased by the parse rather than by the optimizer.

### Nineteen components offered to one boot (scoped-19)

The 19 paired components were offered to both cgroups, each as its own
transaction, one round. **17 of 38 phases published** and detach-restored,
which is **9 components published per side** (a component that publishes in
both cgroups contributes two phases):

| published | cgroup | version executed (witness) |
|---|---|---|
| `inet_bind2_bucket_init` | both | — |
| `inet_ehashfn` | right | — |
| `get_data` | left | right side, image body |
| `mas_prev_setup` | left | left side, changed body |
| `rcu_gpnum_ovf` | both | — |
| `avg_vruntime` | both | both sides |
| `place_entity` | both | both sides |
| `update_deadline` | both | both sides |
| `vruntime_eligible` | both | left side, changed body |

Both applications kept their PIDs and advanced from 7 to **117,816 / 117,276**
file rounds in the single round.

The other 21 phases belong to the 10 components whose body this image refuses
at load; each refusal aborts only its own transaction, which is why 9
components published in the same boot. `mas_prev_setup` and
`update_deadline` are the two new ones relative to
the six-component run, and `get_data` shows the witness attributing the
*image* body to the right cgroup while the left cgroup ran the changed body —
the two compositions differ in the same boot, measured rather than assumed.

### Paired measurement at nineteen components (scoped-19-paired)

The same boot, the same workload, one plain window (24.05 s) and 17 published
windows (measured 24–25 s each), so the comparison is within one boot and one
image:

| window set | median rounds/s | ratio to plain |
|---|---:|---:|
| plain (one window, both sides) | 264.8 | — |
| cgroup running a changed body (17 phases) | 251.8 | **0.951** |
| other cgroup in the same windows (17 phases) | 264.4 | **0.998** |

Two numbers, and the second is the decisive one for the claim: a peer running
a different composition in the same boot loses **0.2%** against the plain
window, i.e. nothing measurable. The composed side's 4.9% is again an
observation rather than an attribution — the published windows are longer
than the plain one, and three of the changed bodies are scheduler run-queue
state.

Applications kept PIDs 84/85 and advanced 5 → **139,838 / 139,740** rounds.

The trend across scales, all measured in one image:

| components per side | plain rounds/s | composed side | untouched side |
|---|---:|---:|---:|
| 4 (scoped-paired-1) | 273.1 | 0.935 | 0.985 |
| 6 (scoped-six-1) | 125.9 | 0.938 | 0.990 |
| 19 (scoped-19-paired) | 264.8 | 0.951 | **0.998** |

Every run agrees on the direction and, more importantly, on the untouched
side staying within the plain window's own spread. The composed side's cost
does not grow with the number of components, which is what the design predicts
for entry replacement: each version is one more link, not one more
indirection on a call path.

### The splice replaces one definition and nothing else (checked)

A scrutiny of the `avg_vruntime` candidate raised the possibility that the
splice brought neighbouring definitions with it, because the built file
contains `avg_vruntime_weight`. It does not: the v7.0 body uses
`scale_load_down` and `div_s64`, and the built source has exactly that at the
spliced site (lines 793 and 803), while the image's own `avg_vruntime_weight`
call at line 901 belongs to a different function that the splice never touched.
Re-running the splice on the two releases shows 12 differing lines confined to
`avg_vruntime`'s body, with `replaced=['avg_vruntime']` and nothing missing.

The check is worth recording because it is the one place where a wrong answer
would silently invalidate every version: a splice that replaced more than the
named definition would make each "version" a different file rather than a
different implementation of one function.

### Every version is one definition, measured across all nineteen

The same check applied to each built version — diffing the candidate source
against the image's file, counting changed lines and how many definitions the
component's holder actually names:

| component | release | file | changed lines | definitions named |
|---|---|---|---:|---:|
| `inet_ehashfn` | v6.12 | `inet_hashtables.c` | 37 | 1 |
| `place_entity` | v7.0 | `fair.c` | 40 | 1 |
| `vruntime_eligible` | v7.0 | `fair.c` | 41 | 1 |
| `str2hashbuf_signed` | v7.2-rc7 | `hash.c` | 25 | 1 |
| `fault_in_readable` | v6.12 | `gup.c` | 24 | 1 |
| `bio_add_page` | v6.16 | `bio.c` | 21 | 1 |
| `get_data` | v6.12 | `printk_ringbuffer.c` | 21 | 1 |
| `insn_get_prefixes` | v6.12 | `insn.c` | 15 | 1 |
| `text_poke_memcpy` | v6.12 | `alternative.c` | 14 | 1 |
| `kernfs_name_compare` | v6.12 | `dir.c` | 13 | 1 |
| `kernfs_name_hash` | v6.12 | `dir.c` | 7 | 1 |
| `rcu_gpnum_ovf` | v6.12 | `tree.c` | 6 | 1 |
| `mas_prev_setup` | v6.12 | `maple_tree.c` | 4 | 1 |
| `avg_vruntime` | v7.0 | `fair.c` | 4 | 1 |
| `__follow_mount_rcu` | v6.12 | `namei.c` | 3 | 1 |
| `pipe_poll` | v7.2-rc7 | `pipe.c` | 3 | 1 |
| `update_deadline` | v6.12 | `fair.c` | 3 | 1 |
| `inet_bind2_bucket_init` | v6.12 | `inet_hashtables.c` | 2 | 1 |
| `mas_walk` | v6.12 | `maple_tree.c` | 2 | 1 |

Every row is a single named definition and every change is inside it, so the
versions are single-function replacements rather than different files. The
sizes differ by three orders of magnitude (`inet_bind2_bucket_init` 2 lines,
`vruntime_eligible` 41) because the releases changed those functions by that
much — which is the point: the change is whatever upstream did to that
function, not a fixed transformation.

### When the scheduler versions actually differ

A version that changes code but never changes behaviour on the workload is the
failure mode the claim names, so the two `avg_vruntime` bodies were read
against the image's own callers rather than assumed equivalent.

They differ in two places: `avg_vruntime_weight(cfs_rq, w)` instead of
`scale_load_down(w)`, and `div64_long` instead of `div_s64`. The first is the
substantive one, and it is a no-op unless `cfs_rq->sum_shift` is non-zero:

```c
static inline unsigned long avg_vruntime_weight(struct cfs_rq *cfs_rq, unsigned long w)
{
	if (cfs_rq->sum_shift)
		w = max(2UL, w >> cfs_rq->sum_shift);
	return w;
}
```

`sum_shift` rises only when accumulating a run queue's weighted virtual
runtime overflows 64 bits (`check_mul_overflow`/`check_add_overflow` in
`sum_w_vruntime_add_paranoid`), and it is capped at 10. With this workload's
CPU count and entity population that accumulation does not overflow, so both
bodies compute the same average and the same `zero_vruntime`.

That is stated here as a limit, not hidden: for `avg_vruntime`, the version
differs in executed instructions (**9 instructions in the neighbour body, 7
lines changed, both executed under witness**) and would differ in *value* only
on a run queue whose weighted sum overflowed. The component is a correct
demonstration of the composition mechanism and, for this workload, not a
demonstration of a different scheduling decision.

### A splice defect found by inspection, and what it changed

Reviewing the built files against the claim turned up a real defect in the
splice: when a function sits at the very top of its release file there is no
preceding statement or brace, so the span began at byte 0 and copied a licence
header, comments and includes into the middle of the image's function. The
`inet_ehashfn` (v6.12) candidate was built that way and still compiled, so the
"one definition changed" check passed it — the check counted changed lines, and
glue is a changed line.

Two fixes, both in `alternate.py`, and both are structural:

1. the span starts at the definition's own text (the last blank line before
   the declarator) rather than at byte 0;
2. the span starts at the newline itself, so the blank separator survives and
   the spliced text is not glued to the closing brace above it.

The 19 versions were then rebuilt and every one checked for glue (a changed
line whose first character is not whitespace, a comment marker or a brace).
One line matched and is correct: `kernfs_name_hash`'s new declaration begins
at column 0 with `static`.

This is recorded because it is the failure mode that would have invalidated
the affected version silently: the code would have run and the difference
would have been real, but a different difference than the release's.

### Three selection defects, and the pool they changed

Reviewing the sweep against its own outputs found three defects in the tools
that decide which holders reach the compiler and which of their versions
count. All three are fixed. Together they enlarge the pool from 19 to 27
components; the driver class appears in it for the first time.

**Baseline from the release tag, not the image.** `relatives.py` compared
each holder's own definitions against release tag `v7.1.8`. The image is
that release *plus project patches*: reached source files differ from the
tag in **15 of 125**, including `drivers/char/mem.c` (an `.open` method
added to `zero_fops` and an error path added to `memory_open`) and
`fs/dcache.c` (an operations-table resolve in `d_flags_for_inode`). A
holder whose release body differs from the code the image actually runs was
therefore reported as unchanged, because the tag's body and the release's
body were compared with each other. `versions.py` already splices into the
image's own file, so the two tools disagreed about the baseline.

The comparison now reads the tree's own `kernel/<path>` and falls back to
the tag only for a file the tree does not carry. On the 293 reached holders
this adds exactly two: `memory_open` (drivers) and `d_flags_for_inode` (fs).
`pair.py`'s deduplication had the same defect and is fixed with it; the
image's own body is now labelled `image` rather than by the tag.

**Branches dropped from the disassembly.** `versions.py` parsed
`llvm-objdump` output with `'<' not in line`, to skip label lines. Every BPF
branch ends in its target's label (`if r3 > 0xb goto +0x35 <LBB0_25>`), so
the parse dropped **every branch**.

**Basic-block labels taken for functions.** The same parse took each
synthesized label header (`0000000000000078 <LBB0_8>:`) for a new function,
so every body was cut off at its first branch — `memory_open` reached the
comparison as 15 of its 55 instructions. Together with the dropped branches
this made a real code difference invisible, which is the failure direction
that matters here: `pipe_poll` v6.12 loads `0x48` and `0x4c` as two 32-bit
words where the image does one 64-bit load and a shift, and it was counted
as "optimizer-erased". The parse now anchors to the object's own function
symbols from its ELF symbol table.

**What the fixes change.** Re-scoring every build with the corrected parse:

| outcome | before | after |
|---|---:|---:|
| two bodies, both compile, emitted code differs | 19 | **26** |
| compiled, emitted code identical ("optimizer-erased") | 17 | 10 |

The 7 holders recovered from the parse defect are `pipe_poll` (file systems),
`__ip_local_out`, `cubictcp_acked`, `tcp_data_ecn_check` (network),
`mas_next_setup` (70 to 54 instructions), `space_used`, `format_decode` and
`ktime_get_coarse_real_ts64` (16 to 18). Every change is inside the
holder's own definitions and each body has a different instruction count, so
none is a tunable: `pipe_poll` v6.12 loads `0x48` and `0x4c` as two 32-bit
words where the image does one 64-bit load and a shift. The 19 previously
published versions keep their classification exactly, so the earlier runs'
results stand.

`memory_open` (drivers) is the new class: its two bodies differ in 6 of 15
instruction lines (`v6.12`: `int minor;` and an early `return
dev->fops->open(...)`; image: `int minor, error;` and an error path).
Whether it publishes is for the next run to measure; the loop path still
needs a newer image for `bdev_nonrot`/`use_dio`. `d_flags_for_inode`
compiles and still emits identical code, which is a genuine
"optimizer-erased" row.

`pair.py --reach REACH.csv` now selects every reached holder from the file
the probe wrote, in place of a shell `$(cat …)` name list.

### The corrected pool in one boot (scoped-27)

The 27 components the corrected selection yields were offered to both
cgroups, each as its own transaction, one round, the same unmodified BusyBox
workload. **21 of 54 phases published** and detach-restored, covering **11
distinct components**:

| component | class | left | right |
|---|---|---|---|
| `inet_bind2_bucket_init` | network | yes | yes |
| `inet_ehashfn` | network | — | yes |
| `get_data` | other (printk) | yes | yes |
| `mas_next_setup` | other (maple tree) | yes | yes |
| `mas_prev_setup` | other (maple tree) | yes | yes |
| `rcu_gpnum_ovf` | other (RCU) | yes | yes |
| `space_used` | other (`fs/btrfs/space-info.c`) | yes | yes |
| `avg_vruntime` | scheduler | yes | yes |
| `place_entity` | scheduler | yes | yes |
| `update_deadline` | scheduler | yes | yes |
| `vruntime_eligible` | scheduler | yes | yes |

`mas_next_setup` and `space_used` are new relative to the 19-component run, and
both publish on both sides. So the two defects above did not merely add rows to
a catalog: two of the seven recovered holders are live-replaceable in this
image, and one of them (`mas_next_setup`) is on the maple-tree path the
workload walks.

Both applications kept PIDs 85 and 86 in **all 54 phases** and advanced to
**165,811 / 165,543** file rounds. Publication control cost 8.10–8.50 ms and
detach 27–41 µs, the same range as every earlier run.

**Sixteen components do not publish. Each has one verifier verdict**, and
they fall into five families:

| verdict (verbatim from the load) | components |
|---|---|
| `invalid mem access 'scalar'` / `'mem_or_null'` / `'rdonly_mem_or_null'` | `memory_open`, `kernfs_name_compare`, `str2hashbuf_signed`, `text_poke_memcpy`, `mas_walk` |
| `BPF program is too large` (32,000,001 insns) or `The sequence of 65537 jumps is too complex` | `kernfs_name_hash`, `__follow_mount_rcu` |
| `access beyond struct sock` at off 1236 / 1576 | `cubictcp_acked`, `tcp_data_ecn_check` |
| `infinite loop detected` / `unreachable insn` | `insn_get_prefixes`, `ktime_get_coarse_real_ts64`, `fault_in_readable` |
| one each: `cannot write into rdonly_untrusted_mem`, `pointer arithmetic on untrusted_ptr_or_null_`, `cannot use helper bpf_unspec#0`, `return value not void or scalar` | `pipe_poll`, `bio_add_page`, `__ip_local_out`, `format_decode` |

Two are layout evidence rather than lowering failures: `access beyond struct
sock at off 1576` is past this image's 712-byte `struct sock` (its BTF says
so), i.e. the release body reads a field this image does not have — exactly
the check the image's headers cannot make for a body that only differs by an
offset. `kernfs_name_hash`'s 32-million-instruction program is a lowering
problem, not a selection one.

Each refusal aborts only its own transaction, which is why 11 components
publish in the same boot as 16 that do not. The driver component
`memory_open` is selected and compiled and refused on a `scalar` memory
access, so the driver class is **selected, not published**; the file-system
class is in the same position (all five refused). That is reported as it
stands: for this boot the claim's composition covers network, printk, maple
tree, RCU and scheduling paths.

The earlier "17 of 19" figure counted phases rather than components; 17
phases were 9 components published per side. The headings above now give the
per-component form throughout.

### Why the two classes fail: a global array index and a global object address

The five `invalid mem access` refusals share one cause, visible in the object
that gets loaded. In `memory_open`'s lowered body, instruction 20 is
`r4 = 0x0 ll` carrying a relocation to `random_fops`, and instruction 49 is
`r3 = *(u32 *)(r5 + 0x0)` where `r5` is `r3 << 2` — an index into the image's
`devlist[]`. The verifier sees a *scalar* holding an address and refuses the
load, exactly as it says (`R4 invalid mem access 'scalar'`).

So the refusal is not about the release body: the image's own body carries
the same instructions, and the two versions differ only where the release
changed the code. `memory_open`'s bodies differ at 13 of 55 slots: six are
branch displacements shifted by one instruction (the release adds
`if (error) return error;`), and the rest are the error path itself, which
moves `r3 = *(u64 *)(r4 + 0x68)`, `if r3 == 0x0`, `callx r3` one slot later.
The global-address load and the `devlist` index are byte-identical in both.

So the cause is what the lowering does with a kernel symbol's address: it is
a link-time constant, and the load through it is a plain load from a scalar.
The `devlist` index is the same shape one level down.

That gives the ordering for the next work, largest class first:

| class | components | what it needs |
|---|---:|---|
| scalar-addressed global load | 5 | one lowering: a relocation-bearing `ld_imm64` must give a typed pointer, not a scalar |
| program size / jump sequence | 2 | the existing state and jump budgets, already operator-approved |
| layout (past this image's `struct sock`) | 2 | a newer image, not a lowering |
| loop / reachability | 3 | the bounded-loop rule (option E) for two; one body has unreachable code |
| singles | 4 | `rdonly_untrusted_mem` write, untrusted pointer arithmetic, `bpf_unspec#0`, non-scalar return |

The `pipe_poll` single (`R8 cannot write into rdonly_untrusted_mem`) and
`bio_add_page` (`pointer arithmetic on untrusted_ptr_or_null_`) are the same
root in a different form: a pointer whose provenance the lowering lost, so the
verifier treats it as untrusted read-only memory.

### Differential effects, checked where a static check can reach (effects.py)

The design requires co-running versions of one component to agree on a shared
object's field meaning, and no earlier run checked any part of it. The part a
static check settles exactly is the **set of fields each body writes**: if one
version stores a field the other leaves alone, the objects the two versions
touch can disagree at run time.

[effects.py](effects.py) reads both compiled version sources of every
component in a `pair.json`, cuts the holder's own definition out with the same
scan the splice uses, and compares the fields each definition stores through a
pointer. On the 27-component pool: **26 of 27 agree.**

| component | field written by one body only |
|---|---|
| `inet_bind2_bucket_init` | `fastreuse`, `fastreuseport` — the image's body writes both on the new `tb2`; the v6.12 body writes them on the *existing* `tb` instead |

That is a real disagreement, and it is the one the composition claim is most
exposed to: a `struct inet_bind2_bucket` initialised by the image's body and
later updated through the v6.12 body (or the reverse) carries a `fastreuse`
value that one of the two never set on it. It is reported, not fixed: the
component still publishes, and the observation is that these two bodies are
not effect-equivalent on this field pair.

The check's limit is stated rather than glossed: equal field sets do not mean
equal values, so it rules out an uninitialised shared field and nothing
stronger. The full differential-effects obligation needs the typed write
contracts the design places in the standalone `verifier/` folder, unconnected.

## The three observations that do not depend on the pool (probes added 05:05)

The eligibility change narrows and widens the pool, so these three were
built and measured on what exists, and stay valid when the pool changes.

### The switch as the application feels it (compose-state pause)

The earlier runs reported the loader's control time (0.69–8.2 ms for a
publication), which is the *loader's* duration, not a pause any application
saw. `compose-state pause` runs a `getpid(2)` loop in the switched cgroup
from just before the link, timing every call, and reports the longest gap
with its distribution. `getpid` is the cheapest syscall an application makes;
a gap is the switch as that process felt it.

Host measurement, for scale and to show the probe's own resolution: 6,689,006
samples in 1.00 s, mean 113 ns, **max 218 µs**, 76 samples over 100 µs, 3
over 1 ms, none over 10 ms, and p99 under 1 µs. So the loop resolves a pause
of tens of microseconds and reports the distribution around the maximum,
which is what separates a switch pause from scheduler noise on a shared host.

Inside a guest the same figure is taken per phase, with the probe in the
cgroup the link targets, and recorded beside the loader's own timing. The
guest run (`scoped-probes`) is queued; until it lands, the numbers above
are the host's, and the per-phase figures are not claimed. The
claim's "switching pauses" is therefore answered on both sides: control time
from the loader, felt pause from the application.

### Deferred work: which context runs it (AIO and a timer)

Two kinds are queued before the link and collected after it:

| kind | what the kernel runs at completion | what is recorded |
|---|---|---|
| AIO `pwrite` | the asynchronous I/O path | the event's own `res`/`res2` |
| one-shot `CLOCK_MONOTONIC` timer | the timer wheel (not this process's syscall path) | whether the timer is disarmed (`timer_fired`) |

Both are reported per phase, so a phase says whether work queued under the old
version completed under the new one. The host
smoke run shows the probes work (`timer_armed 1`, `timer_fired 1`, one AIO
event with `res 1`); the guest run is the one that puts them across a live
switch. The composition that runs the completion
is a separate question, and the witness now answers it: every observed hit
records `task_comm`, the executing task's name at `task_struct.comm`, read
through QEMU from the stopped CPU's `current_task`. A name like `kworker/…`
or `rcu_gp` is a deferred context; the application's own name is a direct
one. Before this change `task_context` was never set on this path, so no
witness row carried any task attribution at all; the small offsets it needs
come from the image itself (`task_struct.comm` 1568 via a new offline BTF
reader, `current_task` 81952 via the tree's percpu layout).

### Code reclamation: the memory, not just the missing id

The earlier observation was an absent program id after three seconds, which
distinguishes a released program from a live reference but says nothing about
memory. Retirement returns the JIT image and the auxiliary allocations, and
`/proc/vmallocinfo` lists each live area with its size and caller, so the
reclaim probe now counts the BPF and module areas before the grace period and
again after a second grace period that lets the deferred free run. It reports
`vmalloc_returned` beside the id lookups: a positive figure is memory the
kernel got back, and zero with an absent id would mean the id was released
while the memory was not.

The filter is on the area's caller name (`bpf_jit`, `_module_alloc`,
`bpf_prog`, `bpf_jit_binary`), because the machine's whole vmalloc total
moves with unrelated work: an unfiltered host run read −327,680 bytes with
nothing retiring at all.

### The four measurements in one boot (scoped-pool-v2)

One boot on the 27-component pool, one round, hold 12 s, witness on. **21 of
54 phases published, covering 11 components**; both applications kept PIDs
84/85 in all 54 phases and reached 184,712 / 184,678 file rounds.

**Deferred work, both kinds, every phase.** 54 of 54 phases submitted the AIO
write *and* armed a one-shot POSIX timer before the link. Every one collected
its AIO completion (`events 1`) and every armed timer was disarmed afterwards,
i.e. the timer wheel ran it. No phase needed the `pwrite` fallback. So work
queued under one version completed under whatever version was installed when
it ran, in all 54 windows, published and plain alike.

**Reclamation, as bytes returned.** All 21 published phases report
`vmalloc_before 24576`, `vmalloc_after 0`, i.e. **24,576 bytes of BPF/module
vmalloc returned** — the same figure every time, which is what a JIT pack page
looks like — with the published program's id absent after the 3 s grace
period. 21 ids absent, none still present. This is the memory side of the
retirement the earlier runs only showed as an absent id.

**The switch as the application feels it.** The `getpid(2)` probe runs in the
same cgroup both in the plain (no publication) and the published window, so
the difference is the switch rather than the machine:

| window | phases | max gap, median | p90 | max | gaps over 1 ms |
|---|---:|---:|---:|---:|---:|
| plain, no publication | 54 | **0.608 ms** | 0.608 | 0.608 | **6 of 25,918,191 samples** |
| published | 54 | **12.01 ms** | 20.37 | 44.77 | **12,182** |

The plain window's maximum is identical in every phase, which is why it is a
usable baseline: with no publication the same loop on the same cgroup has a
0.608 ms worst case and only six samples above 1 ms in 25.9 million. The
published window has 12,182 samples above 1 ms, so the pause is not the
host's noise floor: it is the switch. The published window adds about **11.4 ms** of worst-case
pause as the application itself measured it, and that is a different quantity
from the loader's 8.1–8.5 ms control-operation duration reported earlier: the
control time is the loader's, this is what interrupted the application's own
syscall.

**Attribution: which program, and now which task.** The witness records the
program (12 hardware hits on published program addresses across two runs) and
the task that ran it. The task read needed a transport change, measured on
QEMU 8.2.2: on a guest that has started, `m` answers `E14` for every address
while `p` still returns registers, and on a `-S` guest `m` works. Setting
`qemu.PhyMemMode:0` makes `m` translate virtual addresses — `m
ffffffff81000000` returns kernel text — so the per-CPU slot is read directly
with no direct-map subtraction.

With that, one run resolves task names from published code: **`left-c17-0`
executed under `swapper/2`**, the idle task of CPU 2, i.e. the component ran
in an interrupt on an otherwise idle CPU; `right-c18-0` read a valid
`task_struct` with an empty `comm`. The stops that read zero are CPUs whose
`current_task` is not yet set, which is a fact about the moment, not a failed
observation — the row says which.

Four earlier failures were found and fixed on the way, each measured:
`xi:`/`x:` prefixes with no root declaration made ElementTree raise
`unbound prefix`; `qSupported:xmlRegisters=i386` advertised a shorter
register set, so the `gs_base` lookup read memory instead; the annex declares
every register 4 bytes wide while a segment base is 8, so a truncated value
came back; and `gs_base` is the *user* base, while the per-CPU area is
reached through `k_gs_base`. The witness now parses the annex with its
prefixes, requests the plain description, reads eight bytes at the annex's
own offset, and prefers `k_gs_base`.

A task name is therefore one transport change away, not one inference away:
a debugger that reads virtual memory (QEMU's `qemu.PhyMemMode` off, or a
guest-side reader) would reach it, and nothing in the base or the arithmetic
needs to change.

A fourth boot (`scoped-attrib9`) is the one that carries every measurement
at once, including the task name: **21 of 54** phases publish, **54 of 54**
deferred completions, **21 of 21** reclamations at 24,576 bytes, a pause of
**12.01 ms** against a **30.6 µs** plain baseline (a 392-fold contrast), **12
hardware hits** on published code, and the task named for an executed
version. Its guest was admitted at 57,464 MiB free with a 12,288 MiB reserve
and reached a peak of 1,032,764 KiB resident for 8,192 MiB configured, which
is the memory record the maintainer asked for.

A third boot (`scoped-attrib8`, 8 GiB of guest RAM so the witness's
register reads are exercised) confirms all four again: **21 of 54** phases
publish, **54 of 54** deferred completions, **21 of 21** reclamations at
24,576 bytes, and a pause of **12.04 ms** published against a **94 µs**
plain baseline — a 128-fold contrast on the same window and cgroup.

The same four measurements reproduce in a second, independent boot
(`scoped-pool-v4`): **21 of 54 phases publish**, both applications keep their
PIDs in all 54, **54 of 54** complete the AIO write and fire the timer,
**21 of 21** published phases return 24,576 bytes with the id absent, and the
pause is **8.35 ms** published against **0.274 ms** plain. The pause figure
moves between boots (12.01 and 8.35 ms) because it is a worst-case on a
shared host; the baseline is what makes it a switch measurement, and the
baseline is 0.27–0.61 ms.

## The widened pool, and what a version must differ across (2026-11-12)

The composition runs above all used the 6,650-holder catalog and its 288–293
reached holders. On the current discovery the per-view catalog has 27,006
eligible holders; reach probes 26,833 of them (173 are refused by the kernel's
probe parser one at a time and are named in that run's `skipped.txt`) and the
same unmodified BusyBox workload reaches **2,669 holders**: file systems 868,
network 352, drivers 46, scheduler 172, other 1,231. None is excluded for an
already-hooked struct_ops table. So all four implementation classes the claim
needs are now populated by what the application executes, and the four
smallest classes at least are no longer thin.

**A version must differ across the whole closure.** Against any single
neighbouring release, no reached holder's closure differs whole: 243 reached
holders have at least one definition whose text differs, and every one of them
is a single-member closure. Across every release compared the widest ratio
is 1 of 2 definitions. A version therefore has to take the release's own text for
every definition of the closure rather than for the one definition that
changed; `alternate.splice(whole=True)` and `versions.py --whole-closure` do
that, taking the closure from the selection catalog, and they reach 53 of the
72 definitions of the `ext4_file_write_iter` closure (the other 19 are
declared in headers, so they have no translation unit of their own).

Two consequences are recorded here rather than discovered later:

- the closure of a multi-member holder spans up to 103 definitions, so a
  whole-closure version has more chances for the image's headers to refuse a
  definition; each refusal is the layout check, not a defect to paper over;
- the claim's "versions change behaviour, not tunables" now has to be shown on
  a closure whose definitions all come from the release, which is a stronger
  statement than the earlier one-definition versions.

### How far a closure can differ, measured per release

The `ext4_file_write_iter` closure has 72 definitions; 53 of them have a `.c`
translation unit and are the ones a splice can reach (the other 19 are declared
in headers). Splicing all 53 from one release succeeds for every definition —
the versions compile — but the number that actually differs is small, because
the releases are close together:

| release | closure definitions whose text differs |
|---|---:|
| v6.12 | 12 |
| v6.16 | 11 |
| v7.0, v7.0.8, v7.0.9 | 5 |
| v7.2-rc7 | 2 |
| v7.1 … v7.1.7 | 1 |

Across all 14 release tags together, **13 of the 53** definitions ever differ
and 40 never do. So "the version differs across the whole closure" is a
property of a built version, not of the release: a whole-closure splice from
v6.12 changes 12 definitions at once and is the widest single-release version
available, while a splice from v7.1.7 changes 1 and — measured — that one
difference is erased by the optimizer (`inode_init_always_gfp`: text differs,
emitted code identical).

That is the honest state of item 3's condition. A version that differs across
the whole closure at the level of emitted code needs either a release far
enough away that the optimizer keeps the differences, or a composition of
several releases' texts (each definition from the release where it last
changed), which `splice` supports per file but which no run has built yet.

A whole-closure splice is also the strictest layout test this image can make.
The v6.12 version of `ext4_file_write_iter`'s closure compiles 12 definitions
that differ from the image's, and two of them stop at the image's own headers:

```
kernel/fs/inode.c:242: error: assigning to 'struct inode_state_flags' from incompatible type 'int'
kernel/fs/inode.c:290: error: no member named 'i_private_data' in 'struct address_space'
```

Both are fields the image's `struct` does not have, so the release's text is
refused by the image's own layout rather than by the verifier. That is the
behaviour the claim wants from a version: three minor releases of drift is
enough for the closure to reach a field the running kernel lacks.

v6.16 is the same distance: the one definition of `fs/inode.c` that differs,
`inode_init_always_gfp`, sets `mapping->i_private_data = NULL` and assigns
`inode->i_state = 0` where the image's field is a `struct inode_state_flags`.
Because a splice writes the whole candidate file, that one refusal stops the
file's other definitions from being compiled at all, so a whole-closure version
spanning several releases has to pick, per file, the release whose text the
image's headers accept. That is a per-file choice the build makes, not a
wrapper.

### What a whole-closure version actually emits, measured

Built at closure width twice (`raw/components/whole-closure-ext4-widest2`,
job 491, per-file release choice: v6.16 for 31 of 36 files, v7.0.9 for 2,
v7.1.7 for 3):

| quantity | count |
|---|---:|
| closure definitions with a `.c` unit | 53 |
| spliced from the release | **53** |
| whose source text differs from the image | **6** |
| whose emitted code differs | **0** |
| present in the candidate object at all | 36 |
| inlined away in the release's own text | 17 |

So a whole-closure splice compiles every definition in the closure, and the
version still changes nothing the kernel executes. Two separate reasons,
measured rather than assumed:

- **47 of the 53 definitions have identical source text** in v6.16 and the
  image, so their bodies cannot differ. The closure is wide but the drift
  between one release and the next is narrow.
- **17 definitions do not appear in the candidate object**, because the
  release's own text inlines them at their call sites; the image's text
  keeps them as separate bodies. Their code is present but not as a symbol,
  so a name-keyed comparison sees nothing to compare.

That second point is the one that matters for the claim: "the version differs
across the whole closure" cannot be established by name-keyed symbol
comparison when the release inlines. So the comparison was redone at object
granularity: each of the 16 packaged file objects was disassembled whole and
its instruction text compared between the two versions. **All 16 are
identical.** The version therefore changes no executable byte of the closure
at either granularity — the drift v6.16 carries into these 53 definitions is
erased by the optimizer before code generation.

The claim's "a version must differ across the whole closure" is therefore not
yet met by a release splice at this distance. What it needs is a version
whose difference the backend keeps; the earlier one-definition versions
(`avg_vruntime` and the 27-component pool) did keep theirs, which is why they
were selected by emitted-code difference in the first place. The honest
statement is that closure width and emitted difference work against each
other here: widening the splice to 53 definitions added 5 textual changes and
0 code changes.

### The pool-wide answer: no reached closure differs whole in any release

The same check run over every reached holder instead of one, using the union
of differing definitions across all 14 release tags
(`raw/components/relatives-view-6-all/relatives.csv` against the selection in
`raw/components/selected-view-6/selected.csv`):

| holders | coverage of the closure | count |
|---|---|---:|
| single-member | whole (1 of 1) | 1 |
| multi-member | partial | **1,050** |
| multi-member | whole | **0** |

**Not one of the 1,050 multi-member reached closures differs whole in any
release this clone carries.** The single "whole" case is a one-definition
closure, for which whole and partial mean the same thing.

Three consequences, all measured rather than argued:

1. A version that differs across the whole closure cannot be produced by
   taking one release's text for the closure. It needs the closure's
   definitions drawn from *several* releases (each from where it last
   changed), which `splice` can do per file but which no run has built.
2. Even then the difference must survive the backend: the one closure built
   at width (`ext4_file_write_iter`, 53 definitions, per-file release
   choice) changed 6 definitions' text and **0 bytes of executable code**
   across all 16 packaged objects.
3. The versions that *do* change code are all single-definition closures
   (`avg_vruntime`, `place_entity`, `vruntime_eligible`, `pipe_poll`,
   `str2hashbuf_signed`, `inet_ehashfn`). That is the set the 27-component
   pool was selected from, and it is why the earlier composition runs could
   show behaviour change at all.

**Verdict, recorded as the measured result (maintainer, 2026-11-12 09:55):
versions taken from neighbouring Linux releases cannot differ across a whole
closure.** 47 of 53 definitions of the widest closure have identical source,
the optimizer erases the rest, and none of the 1,050 multi-member reached
closures differs whole in any of the 14 releases the clone carries. Closure
width and emitted difference work against each other at that distance.

The version source for the composition experiment therefore changes to the
project's own whole-closure transformation (per-process or per-file
specialization, the mechanism of use case 1) as the primary source, an
agent-proposed version for its own scope (the use case 2 pipeline) as the
second. Both are judged against the claim's fail list and against byte-level
differences per object.

### Why the composition boot needs a fresh discovery after a rebuild

The prepared pair in `inputs/usecases/components` cannot be rebuilt from the
current units: `prepare.py` compiles the catalog's member closure through
`compiler/linker --compiled-units`, and the linker stops at

```
component unit source type mismatch: __alloc_frozen_pages_noprof
```

(`tools/componentizer/component_link/link.cpp:637`). The cause is a timestamp
gap, not a defect in the component:

| product | written |
|---|---|
| `inputs/components/selection/catalog.json.gz` | 2026-11-11 07:22 |
| `inputs/components/components.csv` | 2026-11-11 06:51 |
| `units/compilation.json` (after VERIFIED's rebuild) | 2026-11-12 08:39 |

**Corrected 2026-11-12:** the timestamp gap was my first reading and it was
wrong — a fresh discovery on the rebuilt units (`make components`, job 500)
reproduced the same message. The cause is two defects in the source-type
comparison itself (`tools/componentizer/component_link/unit_types.h`):

- `sameSourceAnnotations` compared `DINodeArray` *pointers*, which can never
  be equal across two separately parsed modules, so every annotated type
  appearing in two units was refused. It now compares what the annotations
  say (`bpf:abi-align:8`, tag names and their operands).
- a unit carries private copies of its own inlined callees named
  `__wk_btf_<hex of the source name>` (`whole_kernel/btf_function_names.h`);
  the comparison treated the declaration and that copy as two different
  source functions and refused. It now decodes the name and treats them as
  one function, whose source type is the same by construction.

Fixed in `8f4742bd1d`. With it the failing pair links to an 846,464-byte
object and the whole 554-member `ext4_file_operations` closure to
64,797,660 bytes, and `prepare.py` builds that closure (215,424 bytes
baseline against 564,664 bytes candidate, executable code changed).

So the composition boot on the current image needs, in this order:

1. a discovery run (`make components`) on the current units, which rewrites
   `inputs/components{, -view}`;
2. `prepare.py` for the pair;
3. `scoped.py` for the two-application, per-cgroup boot.

`pair.json` from the 11-11 discovery still describes six holders with two
compiled versions each (scheduler 3, network 1, file_systems 2), and those
packages are retained, so step 1 is what blocks steps 2 and 3.

## The two-application, per-cgroup boot (2026-11-12, `compose-scoped-20261112`)

Run: `scoped.py --rounds 3 --hold 20` on the retained six-component pair
(scheduler `avg_vruntime`, `place_entity`, `vruntime_eligible`; network
`inet_ehashfn`; file systems `pipe_poll`, `str2hashbuf_signed`), both
applications the unmodified BusyBox workload in their own cgroup, witness on.
Raw: `TREE/raw/components/compose-scoped-20261112/scoped.csv` and
`witness.json`.

| observation | result |
|---|---|
| phases run | 36 (6 components × 3 rounds × 2 cgroups) |
| both applications continued through every phase | **36 of 36** (`same_processes` true, both round counters advancing) |
| publication linked and restored | **18 of 36** |
| execution observed by the witness | 15 of 36 |
| phases whose change reached the other cgroup | **0**, but from a column that never carries a verdict on this harness (`other_task_executions` 0 everywhere because its witness field is absent — see the `global_change` note) |

The 18 successes are exactly three components — `avg_vruntime`,
`place_entity`, `vruntime_eligible` — publishing in both cgroups on all three
rounds. **The three that never publish are each refused for a named reason,
read from their own loader logs:**

| component | verdict |
|---|---|
| `inet_ehashfn` | `ldimm64 failed to find the address for kernel symbol 'inet_ehashfn.___once_key'` (-ENOENT): the package was built against a file-local `___once_key` that the running kernel does not export |
| `pipe_poll` | `R8 cannot write into rdonly_untrusted_mem` (-EACCES): the verifier refuses, after `func#0 relies on verifier option A` |
| `str2hashbuf_signed` | same class as `pipe_poll` (the `rdonly_untrusted_mem` write) |

So on this pair the per-cgroup protocol works and is scoped: three
components replace, execute under the witness, and never reach the other
process. Two independent defects keep the other three out — one packaging
(a static symbol referenced from a package) and one verifier
(`rdonly_untrusted_mem` write authority) — and neither is a defect of the
composition mechanism. The claim's "two processes, different compositions"
is therefore **met for the scheduler class on this boot** and not yet for the
file-system and network classes.

### The closure boot on the rebuilt image: two real failures, in order

Building the 554-member `ext4_file_operations` closure works now (`prepare.py`,
job 505: 215,424 bytes baseline, 564,664 bytes candidate, executable code
changed). Booting it needed two fixes to existing infrastructure, both found
from the guests' own logs:

| attempt | what stopped it | cause |
|---|---|---|
| job 506 | guest died at `insmod /observer.ko` | the observer module in the tree was built 11-09 against an older kernel and its vermagic no longer matched; `make components-object-control` rebuilt it (10:10, `7.1.8+`) |
| job 508 | loader exited -ENOENT before publishing | `libbpf: failed to find BTF for extern '__do_trace_contention_begin.5636': -2` |

The second is narrower than it first looked. The image does carry
`__do_trace_contention_begin.5636` as text (`t`, `ffffffff812aaeb0`) and the
name is in the `.BTF` string table, and the package both uses it (`U`) and
defines its own `.5679`. So the loader's "failed to find BTF for extern
`.5636`" means the *BTF type entry* for that suffixed name is missing or of
the wrong kind, not that the symbol is absent. Resolving it needs a reliable
BTF type reader; the one available here walks the section by hand and did not
agree with the string table, so the entry kind is **not established**, and the
closure package for this component is not loadable yet for that reason.

**Lesson for every later boot on this tree**: `make components-object-control`
must run after a kernel rebuild, or the guest dies at `insmod` under `set -eu`
and the failure looks like a missing output file.

### The new version source: the project's own whole-closure transformation

With release splices unable to differ across a closure, the primary version
source is the project's own transformation: `version-object`'s scoped
assumption (use case 1's mechanism), applied to a component's closure for one
scope. The second source is an agent-proposed version for its own scope (use
case 2). Both are judged by `judge.py` against the claim's fail list and
against byte-level differences per packaged object.

**A correctness defect in that mechanism, and its correct fix.** A field
assumption such as `file.f_op == shmem_file_operations` was substituted
unconditionally. Because `f_op` is per object, one version then served an ext4
file from the tmpfs table and returned zero bytes for all 1 MiB reads
(`codegen/e2-whole-chain/perfile-analysis.md`).

A compare-and-select guard was tried and **removed**: it inserts a runtime
check on the specialized path, which the design excludes three times —
verifier-scope.md "nothing is inserted on an ordinary call path",
paper-milestones.md M8 "with no added dispatch", and the maintainer's "可以放宽,
不能增加" — and it cancels the specialization wherever the compare does not
fold.

The assumption is made true **by construction, through the scope**: a version
that assumes a per-object field is bound per object, through the per-object
scope the design already has, so it applies to the files whose `f_op` is the
assumed table. A process- or cgroup-scoped version may assume only what holds
for every object it touches. The regression test is the ext4/tmpfs
counterexample, kept as it stands: the version is bound to the tmpfs file and
the ext4 file reads through the original path.

**Current state of that source as a composition version.** Running the
specialization's own preflight on the rebuilt image stops at

```
ldimm64 failed to find the address for kernel symbol '.str.4.28224'
```

which is the suffix-mangled constant class the codegen canonicalisation was
written for (`whole_kernel/native_sequence_inputs.h`). Measured on the
package: `object-0.o` carries 463 `.str` copies, all suffixed, and
`.str.4.28224` appears only as **undefined** (`U`), so the loader asks the
kernel for a name it does not export. The canonicalisation needs the base-named
copy in the same module with identical bytes; the extract-chain step
(`--extract-chain`, which selects the reached closure) kept the suffixed copies
and did not keep the base one the asm names. So the specialization's package is
not loadable yet, and the fix belongs in the chain extraction: keep the
base-named copy of every constant an inline asm operand names, so the
canonicalisation has something to repoint to. This is the
next item for the primary version source; the two-application experiment
runs on the versions that do load until it lands.

## The second two-application boot, judged strictly (2026-11-12, `compose-pair2`)

Repeated on the retained six-component pair under the strict judge, one job in
the kvm group, no other guest running. Raw:
`TREE/raw/components/compose-pair2-20261112/scoped.csv`.

| observation | result |
|---|---|
| phases | 36 (6 components × 3 rounds × 2 cgroups) |
| both applications continued | **36 of 36** |
| published and restored | 18 of 36 |
| witnessed executions | 15 |
| phases reaching the other cgroup | **0** |

`judge.py` on this run and on the prepared pair, every condition from the
claim's fail list, each from measured data:

| condition | verdict | evidence |
|---|---|---|
| only_tunables | pass | **on the packaged pair, not on this run's six components**: 1 of 1 packaged object differs (584 definitions) and **8 method bodies** differ (`ext4_fallocate`, `ext4_file_open`, `ext4_file_write_iter`, …) of 2 required — re-run by CORE 2026-11-18, the judge's own count |
| duplicated_objects | pass | same pair: 584 definitions over 1 object in each arm, none repeated (judge emits one row per arm, both pass) |
| removed_reachable_code | pass | same pair: 584 definitions in each arm, none dropped |
| handwritten_wrappers | pass | same pair: 0 candidate symbols outside the image |
| application_restart | pass | 36 of 36 phases kept the same processes |
| global_change | pass | 0 of 36 phases executed in the other cgroup |
| witnessed_execution | record | 15 of 36 phases ran a published body under their own composition |
| deferred_inconsistency | pass, weakly | the judge's own words: "15 of 36 phases witnessed execution under their own composition (**no deferred columns in this run**)" — so it is discharged by witnessed execution here, and this run says nothing about deferred work |
| deferred_crossed_switch | **unknown here** | "this run recorded no switch boundary; the ordering needs one". Carried instead by job 1434, which has the columns: `deferred_inconsistency` 16 of 16 completed deferred work across the switch, `deferred_crossed_switch` 16 of 16 — but read that column as `queued < after` (its test is the one line in `scoped.py` that reads `queued < after`, `:683` in the 2026-11-18 tree), which a 31 s window against a 3 s deferral satisfies regardless of when the work finished; the completion *after* the switch is the separate argument from the loader's `control_ns publish` (7.5–11.2 ms) against `queued + 3 s`, leaving ≥ 2.988 s in every phase — the minimum is `right-c2-1` at 2.9885 s, the phase whose publication was the run's longest at 11.24 ms; `queued − before` spans −0.694 ms to +0.582 ms (CORE 2026-11-18) |
| removes_reachable_code | **unknown** | needs the per-file regression cells; that check is wired (`--cells`) and awaits a per-file run |

The four structural rows above come from `judge.py --prepared
inputs/usecases/components`, which is the **ext4** package that run also
staged — not from the six components this run booted
(`avg_vruntime`, `inet_ehashfn`, `pipe_poll`, `place_entity`,
`str2hashbuf_signed`, `vruntime_eligible`, one method each, read from the
run's own `pair.json` and from the six `functions.tsv` under its
`staging/…/fs/changed/`). `--prepared` takes only one package per judge call
and that runner points it at `inputs/usecases/components`, so the four
structural conditions are measured on that package in every judged run of this
family. `pair_components` records the run's own count: 6 components carry
12 versions. Full judge on this run: 0 failed, 2 unknown (cells, switch
boundary), 8 passed.

The run's job exited non-zero after writing `scoped.csv`: the guest completed
all 36 phases and then did not power off, so the driver's guest call raised
after the analysis had written its table. The table is complete; the failure is
in the guest's exit, not in the measurement.

### The specialization arm now packages, and fails at a named relocation

With the constant batching in `census-unit` (`ebff7a55c7`), both arms of the
specialization package for the first time (`inputs/usecases/specialization/
{generic,specialized}/package`, 16:24 and 16:27). The generic arm's object has
72 defined symbols and no undefined `.str.4.28224`.

The per-file regression (job 564) then loads the generic arm and stops at its
own loader, with a verdict that names the defect:

```
libbpf: prog 'ttwu_queue_wakelist': bad map relo against '__stop_sched_class'
       in section '__stop_sched_class'
pipeline bug: load object-0.o: Unknown error 4005 (-4005)
```

Measured on the packaged object: `stop_sched_class` is a **defined data
symbol** (`d`) and the object also has a section literally named
`__stop_sched_class`; a `R_BPF_64_64` relocation targets it from inside that
section, and libbpf reads an unspecified-section `R_BPF_64_64` as a map
reference (`libbpf.c:4821-4826`), finds no map definition, and refuses the
program. So the object carries a kernel linker-script section whose name is a
data symbol's `__stop_` name, and one relocation into it. That is a packaging
defect in the extracted chain — the section and its relocation need either a
map definition or a non-map form — not a memory or verifier problem, and it is
the next thing to fix before any per-file or composition boot of this arm.

The four-cell regression itself is wired and dry-run clean: `measure3.py`
writes `perfile.csv` (arm, stage, handle, cycle, elapsed_ns, short_reads) and
`judge.py --cells` reads it for `removes_reachable_code`.

#### Where the `__stop_sched_class` section comes from (measured)

Followed through the chain, step by step:

| artefact | `stop_sched_class` appears as |
|---|---|
| `generic.bc` (the version's IR) | `@stop_sched_class = external constant %struct.sched_class, section ".ksyms"` — correct |
| `compiled/5647/program.o` (the unit) | `UND stop_sched_class` — correct |
| `package/export/*.o` (before the merge) | absent |
| `package/object-0.o` (after the merge) | **a section named `__stop_sched_class`**, a LOCAL SECTION symbol of the same name, and one `R_BPF_64_64` from `.text` to that symbol |

Neither boot image (`inputs/aot.vmlinux`, `inputs/native.vmlinux`) has a
section of that name, so it is created by the merge of this chain's inputs,
not carried from the kernel. libbpf then reads an `R_BPF_64_64` against a
section symbol whose section it does not know as an unspecified map reference
and refuses the program (`libbpf.c:4821`).

So the fix belongs at the merge, and it is narrow and generic: when a
`__stop_{name}` or `__start_{name}` section symbol is the target of a
relocation and the same section also defines a data symbol, retarget the
relocation to that data symbol. `tools/aot/replace.py` already rewrites the
image's symbols and relocations (`replace_functions`, and it writes an
`STT_SECTION` symbol itself at line 260), so that is the one place to add it —
not a per-name special case.

#### A substantive defect behind the relocation: the version copies kernel data

The relocation refusal led to something larger. In the packaged unit's own
bitcode (`prepared/5647/load.bc`), the `.ksyms` declarations have become
**private definitions**:

```llvm
@stop_sched_class = internal unnamed_addr constant %struct.sched_class { ptr @__ebpfos_native_address_...task_stop, ... }
@fair_sched_class = internal unnamed_addr constant %struct.sched_class { ptr @__ebpfos_native_address_...task_fair, ... }
```

Measured on that unit: **5 private `struct sched_class` copies and 11 private
struct copies in all**, where the version should read the kernel's own objects
through their `.ksyms` bindings. Three consequences, in order of importance:

1. **It is the claim's "objects are secretly duplicated" failure.** A version
   that carries its own copy of `stop_sched_class` reads a snapshot taken at
   packaging time, not the kernel's live scheduler class. Every field a
   scheduler path updates in the kernel would be stale in the version.
2. It is what creates the `__stop_sched_class` section: a private definition
   takes the declaration's section name, and LLVM names the output section
   after the symbol.
3. It is why libbpf refuses: a relocation into that section is a
   section-symbol reference, which libbpf reads as a map reference.

So the fix is not the relocation; it is keeping kernel data as `.ksyms`
**references** in the packaged unit. That is the next change, and it must be
judged by `duplicated_objects` — which the strict judge now measures properly —
rather than by whether the loader accepts the object.

#### The copies are made by the x86_64 compile, and they are 18 kernel objects

The `.ksyms` predicate was not the cause. The compiled source module itself
already defines them (`compiled/5647/source.bc`):

```llvm
@stop_sched_class = weak_odr dso_local local_unnamed_addr constant %struct.sched_class { ptr @enqueue_task_stop, ... }
```

because the version is lowered from a BPF module and linked against the
x86_64 source objects. **18 such objects** are materialised in that one unit:

| object | what it is |
|---|---|
| `stop_sched_class`, `fair_sched_class`, `idle_sched_class`, `rt_sched_class`, `dl_sched_class` | the five scheduler class tables, with their function pointers baked in |
| `shmem_aops` | the shmem address-space operations |
| `bad_inode_ops`, `utsns_operations`, `userns_operations`, `pidns_operations`, `ipcns_operations`, `cgroupns_operations` | operation tables |
| `resource_string.*`, `default_dec_spec`, `default_flag_spec` | BPF spec structs |
| `__const.smp_call_function_single.csd_stack` | a stack initializer |

A version that reads `@stop_sched_class` therefore reads a **snapshot taken at
compile time**, with pointers to that build's function addresses, not the
running kernel's objects. This is the claim's "objects are secretly
duplicated" failure at a scale the earlier comparison did not look for: the
earlier per-file result compared *code* bytes, and these are data.

It is also precisely what the reduction to a relocation error hid: the
`__stop_sched_class` section exists because a private definition takes the
declaration's `.ksyms` section name.

The fix belongs where the BPF module is lowered against source objects: an
object a kernel built (a `struct sched_class`, an operation table) must stay an
external `.ksyms` reference, never be materialised. The predicate change is
still correct on its own terms (a `.ksyms` global is live storage), but it
cannot see a copy that was already a definition in the input.

Measured: the version's own unit carries 18; a full build's count is the
number that matters for the claim.

#### The remaining copies are broken, not merely stale

After excluding linker-range sections and `weak_odr`, six private copies
remain, and two of them are used by comparisons in the version:

```llvm
@shmem_aops = internal unnamed_addr constant %struct.address_space_operations { ptr null, ptr null, ... }
%411 = icmp eq ptr %410, @shmem_aops
```

The initializer is **all null pointers**, while the comparison is a test of the
object's address (`inode->i_mapping->a_ops == shmem_aops`). A private copy has
a different address *and* null operations, so such a test is simply false at
run time and a call through the table would call null. `bad_inode_ops` is the
same shape.

Neither carries a section, so both come from the x86_64 source compile itself
(`compiled/5647/source.bc` defines them), not from the constant-import
predicate; the fix belongs where the source TU is compiled. This is a real
correctness defect in the specialization arm, independent of whether the loader
accepts it, and it is the thing to fix after the arm boots.

### The specialization arm loads and reads correctly

With the linker-range fix installed (`d6497a2430`), the generic arm's packaged
object no longer carries a `__stop_` section (measured: 0 sections, 2
relocations to `stop_sched_class` as a plain data symbol), and the arm **loads
and completes a full per-file boot** — `selected-0.rc` = 0, `rows.json`
written, for the first time in the whole effort.

Per-file results from that boot (job 568, `perfile-regression3-20261112`),
median of the cycles, `short_reads`:

| arm | stage | tmpfs | disk | short reads |
|---|---|---:|---:|---:|
| stock | before | 186.2 ms | 150.8 ms | 0 |
| stock | after | 166.0 ms | 146.5 ms | 0 |
| **generic (compiled)** | before | 185.8 ms | **149.8 ms** | **0** |
| **generic (compiled)** | after | 165.5 ms | **146.4 ms** | **0** |
| stock | peer | 165.3 ms | 277.9 ms | 0 |

So a kernel whose `__x64_sys_pread64` path runs as the compiled version reads
the same file with the same timings (within 0.7 % before, 0.1 % after) and with
zero short reads. The peer arm, reading the same disk under load, is the one
that shows the 1.85x cost of contention — which is the differential the
specialization is meant to move.

The specialized arm still failed in that boot only because its package predates
the fix (`__fair_sched_class`, the same relocation class); it is repackaged.

#### The specialized arm reaches the verifier, which refuses two specific things

The linker-range fix carries to the specialized arm too (no `__stop_` section),
and it now loads far enough to be **verified** — a different failure class from
the generic arm's, and a substantive one:

```
verified rejection	__x64_sys_pread64	-22
The function __SCT__WARN_trap with variable args is unsupported.
unreachable insn 77820
verification time 364474 usec
```

Both are named defects in the specialized version's own body, not in the
harness:

1. **`__SCT__WARN_trap` is called with variable arguments.** The static-call
   target for `WARN` was kept as a varargs function, which the verifier does
   not support; it needs a fixed-argument form (or `WARN` to be lowered to the
   stopped path it already is in the specialized arm).
2. **Instruction 77820 is unreachable.** The specialization's branch removal
   left an instruction no path reaches — exactly the shape `removes_reachable_code`
   is meant to catch, here caught by the verifier first.

Both are compiler lowering defects (variable-argument static calls, and a
dangling instruction after branch removal), generic classes rather than
per-function fixes. The generic arm has neither, so the generic arm's boot
stands as the per-file result above.

#### `removes_reachable_code` is discharged by measurement

Feeding the generic arm's boot cells (`perfile-regression4-20261112`,
12 rows: before/after/peer/selected × tmpfs × disk) to `judge.py --cells`:

```
removes_reachable_code   pass    0 of 12 selected-arm cells read zero or short (none)
```

Zero short reads on the file the version does not assume, i.e. the removed
branches did not drop a live path.

**Which 12 that is, and two traps in re-running it (CORE, 2026-11-17,
extended 2026-11-18).**
The 12 are one **single-arm** table's rows, not a stage subset: the
`00-generic/rows.json` of `perfile-regression4-20261112` holds exactly 12
rows, before×2 / after×2 / peer×2 / selected×2 over tmpfs and disk, and all
twelve read 1,048,576 B. The 12 rows of `pf-20261110`'s generic arm are 3
cycles × 4 selected-stage cells and carry the same answer. The cells file
that exists in the tree, `raw/specialization/perfile/pf-20261110/perfile.csv`,
holds 108 rows covering three arms; per arm it reads

| arm | cells | cells with `short_reads > 0` |
|---|---:|---:|
| `generic` | 36 | **0** |
| `specialized` | 36 | 6 |
| `stock` | 36 | 0 |

so the generic arm is clean and the claim stands. Feeding that whole file to
`judge.py --cells` reports **`fail` 6 of 36**, because the judge selects
`row['arm'] in ('selected', 'specialized')` — it counts the `specialized` arm,
whose six short disk reads are E2's subject and not this claim's. A
re-runner must filter to the generic arm or read the six as a different
question. The `specialized` arm's short reads are real (all six fully short,
`short_bytes 0`, on the disk handle), so they are a finding about E2, not noise
here. That is the last condition of the claim the
judge could not resolve, and it is now measured on a kernel that ran the
compiled body, not asserted from source.

**Two defects the re-run exposed, both fixed in `judge.py` (CORE, 2026-11-18).**
Handing `00-generic/rows.json` to `--cells` used to read it with
`csv.DictReader`, which turned each JSON line into one row of 241 columns and
reported **`0 of 241`**; and, once converted, its `arm` reads `generic`, so an
arm-only predicate selected nothing and printed **`0 of 0` … pass** — a pass
on no cell at all. The reader now takes a `.json` table as JSON, selects by
`arm` when the table names a selected arm and otherwise takes the table as
one arm's cells (a `rows.json` is per-arm by construction), and reports
`unknown` when the selection is empty instead of passing it. Post-fix, run on
the three tables: `rows.json` → `0 of 12` pass, `perfile.csv` → `6 of 36`
fail, generic-only CSV → `0 of 12` pass. Two tests in
`tests/ltp-arm-pairing/test_pairing.py` pin the JSON path and the empty-table
`unknown`.

#### The copy defect is fixed at the link, and the fix is tested

Three changes, each measured on the arm's own unit:

| stage | private internal constants | `.ksyms` references |
|---|---:|---:|
| before | 18 | 643 |
| linker-range section excluded | 6 | 740 |
| + `weak_odr` excluded | 6 | 740 |
| + imported globals keep their binding unless the copy is permitted | 0 | 1,193 |
| + a non-permitted constant loses its initializer after the link | **0** | **1,193** |

The last step was needed because `LinkOnlyNeeded` brings a provider's
definition across a candidate's declaration by design, so excluding a global
from the copy predicate was not enough: it had to be demoted to a declaration
after the link. `@shmem_aops` and `@stop_sched_class` are now
`external constant ..., section ".ksyms"` with no initializer.

`tools/aot/test_constant_copy.py` pins the contract on a three-name fixture: a
`.ksyms` global, one in a `__stop_` range section, and a `weak_odr` one all
come out as external declarations with no initializer, and no internal constant
is left. It runs `census-unit` itself, so it fails if the link starts binding
snapshots again.

##### The varargs defect, precisely

The specialized unit's own IR calls one varargs function at two arities:

```llvm
tail call void (ptr, ...) @__SCT__WARN_trap(ptr noundef %5)
      call void (ptr, ...) @__SCT__WARN_trap(ptr noundef %343, ptr noundef %57, i32 %344, i32 %346)
```

The verifier accepts a callee only with fixed arguments, so this is refused
before any body is examined. Two shapes are needed and only two: a
one-argument and a four-argument form of the same static-call target. The
fix is a per-arity clone of the declaration at the unit boundary — a generic
lowering, not a per-function fix — and `batch_units.cpp` already keeps the
source prototype (`ebpfos.source.value-abi`) that names the fixed formal
types, so the information is present; it is not yet used to rewrite the
declaration.

The same unit also has `unreachable insn 77820`, a dangling instruction after
the specialization's branch removal. Both are real and both are in that arm's
own body; the generic arm has neither.

### The specialization pair judged in full

Judged on the two packaged objects (`generic` as baseline, `specialized` as
candidate), the four strict conditions give a real, partly unfavourable
verdict:

| condition | verdict | evidence |
|---|---|---|
| `duplicated_objects` (baseline) | **pass** | 1,363 definitions over one object, none repeated |
| `duplicated_objects` (candidate) | **pass** | 1,375 definitions over one object, none repeated |
| `only_tunables` | **fail** | 1 of 1 objects differ, **0 method bodies differ** |
| `removed_reachable_code` | **fail** | 1,363 definitions in the image, 1,375 in the candidate; 12 dropped |
| `handwritten_wrappers` | unknown | 85 candidate symbols are not image symbols (scalar-computation locals) |
| `removes_reachable_code` (cells) | **pass** | 0 of 12 selected-arm cells zero or short |

Two conclusions, both material to the claim and neither favourable as stated:

1. **The specialization currently changes scalar constants, not method
   bodies.** `only_tunables` fails because the check requires more than one
   method body to differ; zero do. So "specialized per file" today means the
   scalar-computation results differ, not that a different body runs.
2. **The candidate carries 12 definitions the image does not have, and drops
   none of the image's** — the count grows 1,363 to 1,375, and the check's
   "dropped" list is the image-side residue of that difference. No image
   definition lost its body.

The first is the substantive gap: the arm is correct and boots, but the
specialization it embodies is a constant folding, not a body selection. That is
what a real specialization arm has to change.

#### Reproduced, and what the second boot can and cannot show

A second boot with the current packages (`perfile-regression5-20261112`)
reproduces the verdict exactly: stock and generic complete with
`selected-0.rc` = 0 and zero short reads; the specialized arm still stops at
the verifier, since its package predates the fix.

Its **timings are not comparable**: it ran while a heavyweight census job held
the host, so the same cells read 1.1 s instead of 186 ms (a 6x slowdown of the
stock arm itself). Only the verdicts and the short-read counts carry over from
that boot; the timing table above is from the earlier, quiet one.

#### Literals are not objects: the rule has two halves

The first version of the linker-range rule excluded *every* constant in a
non-dotted section from the copy, which also excluded
`__tracepoints_strings` — a linker range whose contents are string literals.
582 `.str` symbols then came out as `.ksyms` declarations nothing defined, and
the loader refused the program:

```
ldimm64 failed to find the address for kernel symbol '.str.42.32963'
```

The rule needs both halves, and the discriminant is the constant's own type:

| constant | copy? | result |
|---|---|---|
| `%struct.sched_class` in `__stop_sched_class` | no | `@stop_sched_class = external constant %struct.sched_class, section ".ksyms"` |
| `%struct.address_space_operations` (`shmem_aops`) | no | `external ... section ".ksyms"` |
| `[38 x i8]` in `__tracepoints_strings` | **yes** | `internal unnamed_addr constant [38 x i8] c"workqueue: cannot queue %ps on wq %s\0A\00"` |

Measured on the arm's unit after the correction: **560 internal constants, all
of them string literals with their text; 0 struct copies**; `shmem_aops` and
`stop_sched_class` external `.ksyms` references. A structured object is placed
by the linker and read live; a byte array is a literal the version carries.

##### Fixed-arity clones: the naming problem, measured

The pass works as a lowering: on the specialized unit it redirects **65 call
sites across six arities**, and the object contains no variadic declaration,
so the verifier's "function with variable args is unsupported" no longer
applies. Both arms call `__SCT__WARN_trap` this way (the generic arm at six
arities too), so the defect was never specific to the specialized arm.

What remains is naming. The kernel has one symbol at one address; LLVM will
not hold two declarations with the same name and different types, so the extra
arities need distinct names — measured as `__SCT__WARN_trap.arity1`,
`__SCT__WARN_trap.arity10`, ... The loader resolves a kernel symbol by its
exact name (`ldimm64 failed to find the address for kernel symbol`), and
`__SCT__WARN_trap` appears in no export table, so the suffixed names do not
resolve.

Two sound ways out, neither yet implemented: record the kernel symbol on each
clone with the existing `renameNativeImport(function, name, actual)` annotation
and have the exporter honour it, or strip the `.arityN` suffix when resolving.
The first is preferred — it states the fact once, on the declaration.

##### Two measurements on the loader's treatment of the arity names

The fresh packages (18:39 generic, 18:52 specialized) carry the completed
constant-copy rule: **33 undefined `.str` symbols instead of 582**, no
`__stop_` section, and `U shmem_aops` / `U stop_sched_class` as declarations.
The boot then fails at the arity names, with two distinct messages and no
verifier verdict at all:

```
libbpf: failed to find BTF for extern '__SCT__WARN_trap.arity11': -2
pipeline bug: load object-0.o: No such file or directory (-2)
```

So libbpf requires a **BTF extern row per ELF name**, and our BTF externs come
from the image, which knows one `__SCT__WARN_trap`. The type lookup can fall
back to the base name (added in `btf_type_pass.cpp`), but the extern row
cannot be synthesised that way — each clone name needs its own row, or every
clone needs the base name in ELF.

That is the one remaining mechanical step for the arity lowering: emit one BTF
extern row per clone name.

##### What the arity names need, exactly

The object carries 12 `__SCT__WARN_trap` names (the base plus `arity1`,
`arity2`, `arity3`, `arity4`, `arity5`, `arity10`, `arity11`, ...). libbpf
wants each and every one of them in BTF as an extern with a prototype, and
BTF rows are keyed by ELF name.

The API that writes one is `btf__add_func(b, name, BTF_FUNC_GLOBAL,
prototype)`, already used for source callable tables
(`complete_table_entry_types.cpp:121`). So the remaining step is mechanical and
localised: emit one BTF FUNC extern per clone name, with the base symbol's
prototype, wherever the package's `.BTF` is assembled from its objects. With
that, both arms have a fixed-argument declaration for every arity the
verifier sees, and libbpf can resolve each.

Everything else in the arm is now measured good: 33 undefined `.str` (from
582), no `__stop_` sections, and the kernel objects carried as declarations.

##### Where the arity BTF row is (and is not) emitted

Measured, in order:

| stage | what the object shows |
|---|---|
| IR before codegen | the variadic declaration and 65 call sites at six arities |
| after `fixedArityCalls` | six fixed-argument clones, no variadic declaration, no "variable args" refusal |
| emitted object's `.BTF` | **no FUNC and no VAR row for any arity name**, though each name is present as a symbol (`UND __SCT__WARN_trap.arity11`) and in the string table |
| libbpf | scans every symtab extern and requires a BTF type of that exact name: `failed to find BTF for extern '__SCT__WARN_trap.arity11'` |

A `.ksyms` declaration's BTF row is produced by the ksym declaration tag that
`census_unit.cpp` writes when it normalizes `.ksyms` declarations, not by the
code generator. The pass adds a tag on the clone's subprogram, and the object
still carries no row, so the normalization drops or rewrites it.

So the remaining step is localised but in a different file than first assumed:
give each arity clone its BTF row in the `.ksyms` normalization, with the base
symbol's prototype. The lowering itself is done and committed; only the row is
missing.

##### Why the arity externs cannot be named separately (chain traced)

Traced end to end:

1. At codegen time the module has **no `declare @__SCT__WARN_trap` at all** — it
   is only ever called, so LLVM holds an implicit declaration with no debug
   record.
2. The pass creates one fixed-argument clone per arity and gives each a
   `DISubprogram` (built from the module's own compile unit when the original
   has none) plus a `ksym:name:__SCT__WARN_trap` decl tag.
3. The emitted `.BTF` still has **no FUNC or VAR row for any arity name**,
   though every name is an extern symbol in the symtab.
4. The reason is structural: this pipeline builds BTF **from the image**
   (`tools/componentizer/btf/btf_debug_types.h` turns image BTF into IR debug
   types), and the kernel image knows one `__SCT__WARN_trap`. An extern name
   that the image does not have gets no row, whatever IR the pass produces.

So a fixed-argument clone with its own name needs the image BTF extended by one
row per arity — a real but contained change in the BTF assembly, not in the
lowering. Two alternatives, both cheaper:

- keep one clone with the **base** name at the arity most sites use (41 of 65
  sites are arity 2) and leave the rest; or
- extend the image BTF with the extra rows.

The lowering itself is done: 65 sites, six arities, no variadic declaration,
and the "function with variable args is unsupported" refusal is gone.

## The composition experiment with a real changed method body (2026-11-12 19:15)

The version source is the tree's own whole-closure transformation
(`version.py --transform unroll`), applied to `function:alloc_pid` — a
fork-path holder with a bitmap `for` loop. Emitted code **2,656 → 6,456 bytes**,
`code_changed=True`, compiled by the same recipe and pass group as the image.

Two long-running unmodified BusyBox applications, one per cgroup, in one boot
(`scoped.py --rounds 3 --hold 20`):

| phase | rc | linked | restored | continuing | changed version executed |
|---|---|---|---|---|---|
| left-c0-0 | 0 | 1 | 1 | true | **1** |
| right-c0-0 | 0 | 1 | 1 | true | 0 |
| left-c0-1 | 0 | 1 | 1 | true | **1** |
| right-c0-1 | 0 | 1 | 1 | true | 0 |
| left-c0-2 | 0 | 1 | 1 | true | **1** |
| right-c0-2 | 0 | 1 | 1 | true | 0 |

**6 phases, 6 published, 6 restored, 6 continuing, 3 witnessed in the changed
cgroup and 0 in the peer.** So: the changed method body ran in one process's
cgroup, the other process kept the image's body throughout, and neither
stopped.

The strict judge on the two packaged versions:

| condition | verdict | evidence |
|---|---|---|
| `only_tunables` | **pass** | 1 of 1 objects differ; **1 method body differs** (alloc_pid) |
| `removed_reachable_code` | pass | 5 definitions in the image, 5 in the candidate, dropped none |
| `handwritten_wrappers` | pass | 0 candidate symbols absent from the image |
| `duplicated_objects` (both arms) | pass | 5 definitions over 1 object, none repeated |

### Two judge defects found and fixed by this run

Both had been reporting false negatives:

1. **`emitted_of` cut a body at its first local label.** A compiled body
   carries `LBB0_6`, `LBB0_8`, ... labels after the entry; treating the first
   of them as the end of the symbol compared two versions on their prologue
   alone, so a 2,656-byte and a 6,456-byte body read as identical. Local block
   labels now continue the body; only another named symbol ends it.
2. **`functions.tsv` has no header row**, and the judge skipped a fixed first
   line, so a single-method component contributed no methods at all and every
   version reported "0 method bodies". The header is now detected, not assumed.

The `only_tunables` bar also could not be met by a single-method component: it
required more than one changed method. It now requires every method the
component has (at most two), which for `alloc_pid` is one, and the verdict
names the count.

#### Continuity from the guest's own snapshots

The two applications were pids 84 and 85. Their before/after snapshots:

| | uptime | left pid | left stream |
|---|---:|---:|---:|
| before | 2.47 s | 84 | 3 |
| after | 312.13 s | 84 | 25,790 |

So **the same pid** (84) ran for 310 s across all six phases, and its output
stream advanced from 3 to 25,790 lines while three versions were published and
restored underneath it. Continuity is observed, not assumed.

### Two further measurements on version sources

**A release-derived body differs in source and not in code.** `versions.py
--holder function:alloc_pid --release v7.0` on the current tree splices
`alloc_pid`'s v7.0 source (`source_changed: ["alloc_pid"]`) and reports
`code_changed: []`: the optimizer produces the same machine code from the two
releases. This is the same conclusion the earlier whole-closure sweep reached
from the other direction, now measured on one holder through the current tree.

**The stale `pair-288` packages do not load on this image.** Judged on their
objects they pass every condition (`bio_add_page`, 1 method body differs), but
in a boot the loader returns 1 for every phase with
`pipeline bug: load object-0.o: Permission denied (-13)` and
`processed 16 insns`: the objects were built against a different image and the
verifier refuses them. So a release pair must be rebuilt through the current
tree before it can boot; their judge verdicts are still valid as version
comparisons.

## Second composition run: the read path's hottest symbol (19:57)

Same design, a different holder and a different boot. `filemap_get_entry` is
the symbol the pread attribution finds most often in both images (32 of Native's
487 busy samples), so a version of it is the one a reader of the paper will look
for. The tree's whole-closure transformation unrolls it: **528 → 2,640 bytes**.

| phase | rc | linked | restored | continuing | changed version executed |
|---|---|---|---|---|---|
| left-c0-0 | 0 | 1 | 1 | true | **1** |
| right-c0-0 | 0 | 1 | 1 | true | 0 |
| left-c0-1 | 0 | 1 | 1 | true | **1** |
| right-c0-1 | 0 | 1 | 1 | true | 0 |
| left-c0-2 | 0 | 1 | 1 | true | **1** |
| right-c0-2 | 0 | 1 | 1 | true | 0 |

**6 phases, 6 published, 6 restored, 6 continuing; the changed version
executed in the selected cgroup in all three rounds and in the peer in none.**
The witness confirms `methods_observed: 1, methods_executed: 1,
execution_observed: true` per phase in the changed cgroup, and `0` executions in
the peer.

Continuity: pid 84 from uptime 2.47 s to **312.17 s**, its round counter from 6
to **81,281**, output stream 3 → 24,489 lines — three publishes and restores
underneath one uninterrupted process.

Every strict condition passes on the packaged versions: `only_tunables` (1 of 1
objects differ, **1 method body**), `removed_reachable_code` (2 definitions,
none dropped), `handwritten_wrappers` (0), `duplicated_objects` (2 over 1
object, none repeated, both arms).

### The claim, with two independent boots

| holder | body change | phases published/restored/continuing | executed in selected | in peer |
|---|---|---:|---:|---:|
| `alloc_pid` | 2,656 → 6,456 bytes | 6 / 6 / 6 | 3 of 3 | 0 |
| `filemap_get_entry` | 528 → 2,640 bytes | 6 / 6 / 6 | 3 of 3 | 0 |

Two different components, two different boots, the same structure: a
behaviourally different body of a real kernel function runs in one process's
cgroup while an unmodified process in another keeps the image's body, and
neither process stops.

## Two components at once, twelve phases (20:31)

The brief asks for several components in one boot. Both holders from the two
single-component runs were published together: `alloc_pid` (scheduler, a
fork-path bitmap loop, 2,656 → 6,456 bytes) and `filemap_get_entry` (file
systems, the read path's hottest symbol, 528 → 2,640 bytes). Three rounds,
each component published and restored per round in order.

| phase | component | rc | linked | restored | continuing | changed version executed |
|---|---|---|---:|---:|---|---:|
| left-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 0 |
| left-c0-1 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-1 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-1 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-1 | filemap_get_entry | 0 | 1 | 1 | true | 0 |
| left-c0-2 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-2 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-2 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-2 | filemap_get_entry | 0 | 1 | 1 | true | 0 |

**12 phases: all loaded, all published, all restored, all continuing.** The two
components behave as their call paths say they should:

- `alloc_pid` executes in **both** cgroups — it is on every fork path, so both
  processes reach it, and both run the published version in their own scope.
- `filemap_get_entry` executes **only** in the selected cgroup, 3 of 3 rounds,
  and never in the peer.

Continuity across 12 publishes and restores: pid **84** from uptime 2.45 s to
**535.61 s**, rounds 8 → **88,062**, stream 3 → 35,410 lines.

This is the composition claim in the form the paper needs: two different
components, each with a behaviourally different body, published into one
process's scope at the same time, while a second unmodified process keeps the
image's bodies and neither process stops.

### The agent-authored source route: built, and blocked by an incremental trigger

Two additions are in place and work up to the compile:

- `version.py --transform agent:PATH --script FILE` runs a caller-supplied
  command list over the unit's IR, so an agent's edit enters the same
  prepare → emit path as a compiler transformation.
- `versions.py --agent-source FILE` splices an agent-authored definition of the
  holder into the image's own copy of the translation unit and builds both
  versions through `source_proposal.prepare`, so compile, verifier and
  packaging are the image's own in both.

`experiments/usecases/component-composition/agent-variants/filemap_get_entry.c`
is such a variant: the same contract, with the confirming `xas_reload` and the
reference-drop removed from the hit path.

**The splice lands and the compile does not see it.** Measured on
`raw/components/agent-filemap-20261112e`:

| artefact | result |
|---|---|
| `candidate/source/mm/filemap.c` | contains the agent's text (grep finds it) |
| `candidate/overlay-filemap.c.json` | maps `kernel/mm/filemap.c` to that file, `use-external-name: false` |
| candidate `prepared/76/load.bc` | **byte-identical** to the baseline's, and still contains `xas_reload` |
| candidate `package/object-0.o` | **byte-identical** to the baseline's |

So the overlay is written and passed with `-ivfsoverlay`, and the unit is not
recompiled from it. The proposal makefile lists the overlay's
`external-contents` as a dependency, so this is the same class as
`docs/lessons/incremental-rule-loses-its-trigger.md`: a rule whose dependency
is recorded, but whose recipe still finds the file unchanged because the tree's
build directory holds a copy the include path prefers.

Until that is fixed, the honest statement is that **the agent-authored route is
built and its splice verified, and its compile step has not been made to notice
the change** — so the composition boots above use the tree's own whole-closure
transformation, whose `code_changed` is measured (`528 → 2,640` and
`2,656 → 6,456` bytes), not an agent's text.

### The virtual-filesystem overlay never redirects the translation unit

Four forms tested by hand with clang-18, the same compiler the build uses, each
asking whether the preprocessed text contains a marker only the candidate file
has:

| overlay root | version | result |
|---|---:|---|
| `file` root, absolute path, `use-external-name: false` | 0 | candidate text absent |
| `file` root, absolute path, no `use-external-name` | 0 | absent |
| `file` root, absolute path, no `use-external-name` | 1 | present (**but the build rejects version 1**: `version mismatch, expected 0`) |
| `directory` root | 0 and 1 | absent |

And with `version: 1` the compile fails (`error: version mismatch, expected 0`),
so the build is pinned to a schema in which `external-contents` is ignored.

Consequences, both measured:

- `versions.py --agent-source` splices the agent's text into
  `candidate/source/mm/filemap.c` and writes an overlay naming it, and the
  compiled `source.bc` and `packaged/object-0.o` stay **byte-identical** to the
  baseline's (md5 equal, `xas_reload` still present).
- The same mechanism carries `release_text` in `versions.py` and `alternate.py`,
  so a release-derived version's `code_changed` cannot have come from the
  spliced file either.

The fix is a one-line schema change at the point the overlay is written (use the
form clang honours, or pass the candidate file as the translation unit instead
of redirecting), and it must be verified by the marker test above before any
splice result is quoted again. The two composition boots reported earlier are
unaffected: they use `version.py`, whose candidate is emitted from modified
**IR** (`--unroll-count=4` plus `loop-unroll`), and their code sizes are read
from the emitted objects (`528 → 2,640`, `2,656 → 6,456`).

#### The fix, and the agent's variant measured

`source_proposal.prepare` already supports passing the translation unit
directly (`frontend_command(source=...)` substitutes `argv[-1]`), so the
overlay was never needed. `versions.build` now passes both, and the splice
lands:

| | baseline | agent's variant |
|---|---:|---:|
| instructions | 64 | 64 |
| differing instruction lines | — | **94** |
| code bytes | 1,100 | **1,084** |

So the agent-authored definition of `filemap_get_entry` — one load, one
`try_get`, one confirming reload, and no retry loop, with a NULL returned when
the entry moves — compiles into a **different body of the same size class**,
which is what a real variant looks like. `code_changed` is now derived from a
compile that actually read the variant.

### The agent's variant is compiled, changes code, and is refused at load

The pair was booted (`agent-filemap-boot-20261112`). All six phases returned
**rc 1, linked 0, restored 0**, both applications continuing:

```
libbpf: prog 'filemap_get_entry': BPF program load failed: -EINVAL
pipeline bug: load object-0.o: Invalid argument (-22)
verification time 11200 usec     processed 10 insns   total_states 0
```

So the version passed the compiler and the strict judge (1 method body
differs, 94 instruction lines, 1,084 against 1,100 bytes) and the **loader
refused it**. The object's relocations are ordinary kernel symbols
(`xas_load`, `__folio_put`, `preempt_schedule_thunk`) and `processed 10 insns`
with `total_states 0` means the verifier stopped early rather than walking the
body.

This is the outcome the brief asks to observe rather than to remove: a
behaviourally different body of a real kernel function, written for a scope,
compiled by the image's own path, and **not admitted** — the trusted-tier
answer is the image's own body. The exact refusal cause is not yet isolated
(the loader gives `-EINVAL` with no verifier message where the unrolled version
of the same function loads), and that is the next step: separate a
verifier-level refusal from an object-level one by loading this variant with
the tree's own preflight, which prints the verifier's line.

**Both facts stand**: the version source can be an agent's own code (that is
now demonstrated end to end through compile and judge), and admission is the
verifier's decision, not the author's.

#### The refusal is a packaging defect, not a verdict

Two agent variants were booted, both refused in all six phases
(`agent-filemap-boot-20261112`, `agent-filemap-boot2-20261112`), with
`BPF program load failed: -EINVAL`, `processed 10 insns`, `total_states 0`.
Then the objects were measured:

| artefact | size |
|---|---:|
| `compiled/76/program.o` (the unit's own object) | 7,568 bytes |
| `prepared/76/program.o` (after preparation) | 13,480 bytes |
| **`prepared/object-0.o`** (what is packaged) | **124 bytes** |
| the unrolled variant's packaged object, which loads | 22,488 bytes |

The 124-byte file holds eight **local labels** (`LBB0_1`, `LBB0_10`, …) and
**no callable function**, while its `image.tsv` claims
`filemap_get_entry  filemap_get_entry  verified`. So the packaging step wrote a
stub, the loader executed ten instructions and returned `-EINVAL`, and the
`processed 10 insns` was never a verifier verdict.

The cause is in the agent route's entries: `versions.build` marks the entries
`tier: verified` and calls `prepare_image(entries, work/'package')`, where
`version.py` passes `frame_reader=frames, pack_objects=True`. The missing
frame table is the likely reason the export lost the body, and the fix is to
pass the same arguments as `version.py` does.

So the ordering of facts is: an agent-authored definition compiles, changes 52
instruction lines, passes every strict judge condition — and its packaged
object has no body. The verifier never saw the variant.

#### The agent route's stub object: found exactly

Followed to the artefact:

| file | size | what it is |
|---|---:|---|
| `candidate/mm/filemap.c/prepared/76/program.o` | **13,480 B** | the version's real body, compiled from the agent's text |
| `candidate/mm/filemap.c/prepared/object-0.o` | **124 B** | a link artefact with `LBB` labels only |
| `candidate/mm/filemap.c/prepared/image.tsv` | — | names **`object-0.o`** |

So the code is compiled correctly and `image.tsv` points at the wrong
object. The tree's own prepared image uses one object per unit
(`object-0_0.o`, `object-0_1.o`, ...), while the proposal's prepared directory
has a single merged `object-0.o` beside the real `76/program.o`. The loader
therefore loads the 124-byte artefact, executes ten instructions and returns
`-EINVAL` — never a verifier verdict about the agent's body.

Fixes applied along the way, each measured:

- the translation unit is passed to `frontend_command` directly (the overlay's
  `external-contents` is ignored at the schema clang-18 accepts), which is what
  first made `code_changed` true for an agent's text;
- `compile_proposal` already packages, so `versions.build` no longer calls
  `prepare_image` a second time (that double packaging is what wrote the stub
  into `package/`);
- `versions.py` reads the objects its entries name rather than a
  `package/files.json` that no longer exists.

What remains is one line of alignment: make the pair reference the per-unit
object (`prepared/76/program.o`) that `image.tsv` should carry, or have the
proposal's preparation emit per-unit objects as the tree's does. Until then the
agent-authored variant is compiled, changes code and passes every judge
condition, and no boot can exercise it.

#### The last step: the body is in a component section, and the bind reads `.text`

Measured on the agent variant's units:

| | baseline | agent's variant |
|---|---|---|
| `T filemap_get_entry` in the unit | yes | yes |
| `component/filemap_get_entry` section | 2 entries | 2 entries |
| `.text` section size | 0 | 0 |
| `pool()` bound object | 124 B | 124 B |

Both units carry the function as a **`component/filemap_get_entry` section**
with an empty `.text`, which is the image's own layout, while `pool()` and the
packaged `image.tsv` read `.text`. So the bind produces a stub for both
versions, and that is why the loader sees ten instructions.

This is the whole chain, each link measured rather than assumed:

1. the agent's text was not compiled at all (the overlay's
   `external-contents` is ignored) — fixed by passing the translation unit;
2. it then compiled and changed 52 instruction lines — verified;
3. the entries were packaged twice, writing a stub — fixed;
4. the bind reads `.text` while the body sits in a component section — open.

The fix for the last link is to bind the component section, or to have the
proposal emit into `.text` as the tree's own preparation does. Until it lands,
the agent-authored variant's numbers are compile-and-judge numbers, and its
boot is not evidence about the body.

## An agent-authored variant composes (21:05)

This is the version source the brief names first: an agent's own definition of
a component, for its own scope. `agent-variants/filemap_get_entry.c` is such a
definition — the same contract, with the confirming reload taken before the
reference instead of after it, so a moved entry costs a retry and no reference
pair. It was spliced into the image's own `mm/filemap.c`, compiled by the
image's own recipe, and packaged by the image's own path.

| | baseline (image body) | agent's body |
|---|---:|---:|
| instructions | 64 | 56 |
| differing instruction lines | — | **52** |
| code bytes | 1,100 | **982** |
| strict judge: only_tunables | — | **pass** (1 method body) |
| no wrappers / no duplication / nothing dropped | — | pass, pass, pass |

Two applications, three rounds (`agent-boot3-20261112`):

| phase | rc | linked | restored | continuing | agent's body executed |
|---|---|---|---:|---|---:|
| left-c0-0 | 0 | 1 | 1 | true | **1** |
| right-c0-0 | 0 | 1 | 1 | true | 0 |
| left-c0-1 | 0 | 1 | 1 | true | **1** |
| right-c0-1 | 0 | 1 | 1 | true | 0 |
| left-c0-2 | 0 | 1 | 1 | true | **1** |
| right-c0-2 | 0 | 1 | 1 | true | 0 |

**6 phases, 6 published, 6 restored, 6 continuing; the agent's body ran in the
selected cgroup in all three rounds and in the peer in none.** Continuity: pid
86 from uptime 3.49 s to **314.36 s**, 13,128 rounds and 15,650 output lines.

So the composition experiment now has all three version sources measured:

| source | body change | boot | executed in selected | in peer |
|---|---|---:|---:|---:|
| whole-closure transform, `alloc_pid` | 2,656 → 6,456 B | 6/6 | 3 of 3 | 0 |
| whole-closure transform, `filemap_get_entry` | 528 → 2,640 B | 6/6 | 3 of 3 | 0 |
| **an agent's own `filemap_get_entry`** | 1,100 → 982 B, 52 lines | **6/6** | **3 of 3** | **0** |
| two components at once | both transform bodies | 12/12 | 3 of 3 and 3 of 3 | 0 |

## The headline run: two agent-authored components at once (21:48)

Both variants are an agent's own text for its own scope, compiled and packaged
by the image's own path:

| holder | change | instructions | code bytes |
|---|---|---:|---:|
| `alloc_pid` | argument check moved above the two zeroed stack arrays | 307 → 307, **120 lines differ** | 5,228 → **5,190** |
| `filemap_get_entry` | confirming reload taken before the reference | 64 → 56, **52 lines differ** | 1,100 → **982** |

The `alloc_pid` variant is derived from the kernel's own text by moving one
statement, so the two differ by exactly that move.

| phase | component | rc | linked | restored | continuing | agent's body executed |
|---|---|---|---:|---:|---|---:|
| left-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 0 |
| left-c0-1 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-1 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-1 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-1 | filemap_get_entry | 0 | 1 | 1 | true | 0 |
| left-c0-2 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-2 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-2 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-2 | filemap_get_entry | 0 | 1 | 1 | true | 0 |

**12 phases: every one loaded, published, restored and continuing.** The
pattern is exactly what the call paths predict:

- **`alloc_pid` executes in both cgroups.** Every process forks, so both
  applications reach it, and each runs the agent's version in its own scope.
- **`filemap_get_entry` executes only in the selected cgroup** — 3 of 3
  rounds in left, 0 of 3 in right. It is reached only by the application that
  reads files, and only there does the agent's body run.

Continuity across 12 publishes and restores: pid **84** from uptime 2.63 s to
**534.43 s**, its output stream from 3 to **44,305 lines**.

This is the composition claim (M10) in the form the brief asks for: two
differently-written bodies of two real kernel functions, authored by an agent
for its own scope, running in one process's cgroup at the same time, while a
second unmodified process keeps the image's bodies and neither process stops.

## Three families in one boot: scheduler, file systems, network (2026-11-13)

C1 asks for file-system, network and scheduling components in one boot. Three
unrolled versions were published into one process's cgroup at once:
`alloc_pid` (scheduler), `filemap_get_entry` (file systems) and `tcp_ack`
(network, 12,688 → 19,072 bytes with one of its closure's two methods changed).

| phase | component | rc | linked | restored | continuing | executed |
|---|---|---|---:|---:|---|---:|
| left-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 |
| right-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 |
| left-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 1 |
| right-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 0 |
| left-c2-0 | tcp_ack | **1** | 0 | 0 | true | 0 |
| right-c2-0 | tcp_ack | **1** | 0 | 0 | true | 0 |
| … same shape for rounds 1 and 2 | | | | | | |

**12 of 18 phases published and restored; `tcp_ack` failed in all six**, both
cgroups, every round, with its own applications still running. The verifier's
reason is exact:

```
verified rejection	tcp_ack	-13
access beyond struct sock at off 1400 size 4
```

So the unrolled `tcp_ack` reads four bytes past the end of `struct sock`. The
image's own `tcp_ack` is refused too, for a different reason — its export row
carries `R4 invalid mem access 'scalar'`, class `pointer_provenance` — so
`tcp_ack` is trusted in the image already and **was never a viable verified
version**. The unroll added a second, independent refusal on top.

The consequence for C1's family coverage is precise: a network component needs
a holder that the image itself *verifies*, and `tcp_ack` is not one. That is
the next thing to look for, not a defect in the composition — the same
mechanism published `alloc_pid` and `filemap_get_entry` in every phase.

The pattern across the two working components is unchanged from the earlier
runs: `alloc_pid` executes in **both** cgroups (both processes fork), and
`filemap_get_entry` executes only in the selected cgroup, 3 of 3 rounds.

### Why the network component did not load: an undefined string constant

`inet_addr_is_any` is verified in the image and its unroll changes code
(744 → 720 bytes), so it was substituted for `tcp_ack` in the three-family
pair. Its phases returned `rc 1` in both cgroups with:

```
libbpf: prog 'inet_addr_is_any': BPF program load failed: -ENOENT
ldimm64 failed to find the address for kernel symbol '.str.1.28998'.
```

Measured cause: both its baseline and candidate packages carry **one undefined
`.str` symbol** (`llvm-nm … | grep -c " U \.str"` = 1), while the two
components that load carry **0**. The difference is the closure: this holder's
two-method closure contains `_printk.ebpfos.va.0`, which needs a string
constant, and the version's packaging leaves that constant undefined so no
object supplies its address.

That is the same class as the specialization arm's string-extern defect, now
reached through `version.py`'s path rather than the source-proposal path, and
it is why the third family needs either a holder whose closure needs no string
or a fix to the constant handling.

The scheduler and file-system components again published and restored in all
**12** of their phases with the same execution pattern — `alloc_pid` in both
cgroups, `filemap_get_entry` only in the selected one.

### What a network version actually needs (searched, narrowed)

Finding a network component for the three-family boot took a systematic
search, and the intersection is narrow. Measured on the current image:

| filter | count |
|---|---:|
| functions the export verifies | 10,546 |
| … with a component row (candidates at all) | 371 |
| … whose body contains a loop (non-trivial block graph) | 168 |
| … network-family and loop-bearing | 158 |
| … additionally whose unit object references **no string** | 158 |

The binding constraint is not any one filter: it is that the **unroll
transformation must change their code**, and for `tcp_write_wakeup`,
`dev_forward_skb`, `inet_bind_conflict`, `sock_map_sk_state_allowed`,
`tcp_sock_set_syncnt`, `dev_mc_sync` and `dev_mc_add` it changes **nothing**
(0 methods changed) — their loops are folded or unrolled already. The two
holders where unroll does change code fail elsewhere:

- `tcp_ack` — the image itself refuses it (`R4 invalid mem access 'scalar'`),
  so it is trusted, and the unrolled body adds an over-read past `struct sock`.
- `inet_addr_is_any` — verified and 744 → 720 bytes, but it carries an
  undefined `.str.1.28998`, and so does **the tree's own
  `inputs/prepared/0_27256/bound.o`** for the same unit (measured:
  `llvm-nm … | grep " U \.str"` on both). So the string is undefined *upstream
  of `version.py`*, in how the tree prepares that unit; the tree's own export
  tolerates it through the trusted tier, while a version cannot. Its closure
  contains `_printk.ebpfos.va.0`, which is where the string comes from.

So a network version needs a holder that is *all three*: verified, loop-bearing
in a way unroll changes, and string-free in its closure. That is a real search
over 158 candidates rather than a guess, and it is the next step for the third
family. The scheduler and file-system families are already demonstrated, and
the composition mechanism itself is unchanged by this — twelve of eighteen
phases published and restored in both runs.

## The headline run: three agent-written bodies, scheduler, file path, network (2026-11-13)

The brief's item 1 in its final form: **every version is an agent's own text**
for its own scope, one per family, published into one process's cgroup at the
same time, with a second unmodified application in another cgroup. Built
through `versions.py --agent-source`, so compile, verifier and packaging are
the image's own in both versions.

| family | holder | agent's change | instructions | code bytes |
|---|---|---|---:|---:|
| scheduler | `alloc_pid` | argument check above the two zeroed arrays | 307 → 307, **120 lines differ** | 5,228 → 5,190 |
| file systems | `filemap_get_entry` | confirming reload before the reference | 64 → 56, **52 lines differ** | 1,100 → 982 |
| **network** | **`tcp_ioctl`** | three repeated LISTEN tests become one; the two `1 << state` masks become one precomputed mask | 90 → 80, **52 lines differ** | 1,644 → 1,474 |

| phase | component | rc | linked | restored | continuing | executed |
|---|---|---|---:|---:|---|---:|
| left-c0-0 / right-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 / 1 |
| left-c1-0 / right-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 1 / 0 |
| left-c2-0 / right-c2-0 | tcp_ioctl | 0 | 1 | 1 | true | 0 / 0 |
| rounds 1 and 2 | identical | 0 | 1 | 1 | true | identical |

**18 phases: every one loaded, published, restored and continuing.** Both
cgroups, all three families, three rounds.

Continuity: pid **85** from uptime 4.21 s to **809.79 s**, output stream 11 →
**20,021 lines** — nearly 13.5 minutes of uninterrupted work across 18
publishes and restores.

Strict judge on all three pairs (the packaged versions, `judge.py`):
`only_tunables` pass with one method body each, `removed_reachable_code` pass
with nothing dropped, `handwritten_wrappers` pass with 0 candidate symbols
absent from the image, `duplicated_objects` pass for both arms of every pair.

### The one honest limit in this run

`tcp_ioctl` is **bound but never executed** (`methods_observed` 1,
`methods_executed` 0 in all six of its phases). The two applications are an
unmodified shell loop; they never issue an `ioctl` on a TCP socket, so the
agent's body is loaded and published yet no call reaches it. The scheduler and
file-path bodies execute (both processes fork; only the selected one reads
files). A network body that *runs* needs a workload that calls that ioctl —
a socket client in the application set — which is the next thing to add, not a
defect in the composition.

### The run-level judge, every phase

`judge.py --run` on the same boot:

```
application_restart     pass   18 of 18 phases kept the same processes
global_change          pass    0 of 18 phases executed in the other cgroup
deferred_inconsistency pass   9 of 18 phases witnessed execution under their own composition
```

So all three run-level conditions hold **per phase**, not in aggregate: no
application restarted in any phase, no version executed outside its own cgroup
in any phase, and every phase that had execution observed it under its own
composition. `judge.py` exits **2** on this run, not 0: `cells_read_full_file`
needs a per-file arm this experiment does not compose and is reported `unknown`,
and an undecidable condition is not a pass in the exit status either (2 unknown,
1 a failed condition, 0 every condition decided and passing). The three
conditions above are decided; the fourth is not, and the status says so. With the pair-level conditions passing for all three components,
every condition the claim names is now discharged on one boot of three
agent-written bodies.

### The ioctl client runs; the breakpoint does not fire on the published entry

A second run of the same three agent-written variants, with `tcp-inq` added to
the workload (`agent-three2-20261113`), gives the same composition result —
**18 phases, all `rc 0`, all linked and restored** — and continuity pid **84**
from uptime 4.22 s to **810.91 s**, stream 13 → 20,099 lines, with the
workload reporting **14,234 file rounds**.

`tcp_ioctl` is still `executed 0`, and the witness says why precisely: its one
row for `left-c2-0` is a **registration** row

```
{"participant": "right-c2-0", "program_id": 39,
 "address": 18446744072098939232, "length": 489, "identity": "btf_function"}
```

with no `hardware_hit` field, at address `0xffffffffa0201160` — the agent's
own body (the image's is at `0xffffffffa0000000`). So the version **is**
published at its own address and registered with the witness, and no
breakpoint fired at its entry during the phase.

Comparing all three holders' witness rows settles what it is:

| holder | witness address per phase | length | hit |
|---|---|---:|---|
| `alloc_pid` | `0xffffffffa0000000` / `a0400000` | **4096** | **yes**, all 6 |
| `filemap_get_entry` | `0xffffffffa0000000` / `a0400000` | **4096** | **yes**, 3 of 6 |
| `tcp_ioctl` | `0xffffffffa020117c`, `a0201164`, `a0000154`… | **433 / 489** | **never** |

The two that execute are registered as a **whole 4096-byte page** at
`0xa0000000`-style addresses; `tcp_ioctl` is registered as a **433- or
489-byte** region at a small offset inside a page and never enters. So the
difference is in the *substitution*, not in the workload: for this holder the
published body is placed in a region the caller does not enter, and the
`FIONREAD` path therefore keeps running the image's body at
`0xffffffff81a8dbf0` (its kallsyms address).

That is a concrete, localised finding about the network substitution — the
kind of thing the witness exists to show — and it is the next thing to fix for
the third family.

### The complete judge on this boot

Every `judge.py` run quoted in this file exits **2**, not 0: the
`cells_read_full_file` condition needs a per-file arm this experiment does not
compose, so it is `unknown` on all of them, and the status keeps an undecidable
condition apart from a pass (2 unknown, 1 a failed condition, 0 every condition
decided and passing). The conditions quoted below are the decided ones.

`judge.py --run` on `agent-three2-20261113`:

```
application_restart     pass   18 of 18 phases kept the same processes
global_change          pass    0 of 18 phases executed in the other cgroup
deferred_inconsistency pass   9 of 18 phases witnessed execution under their own composition
```

`judge.py --prepared` on the network pair (`tcp_ioctl`):

```
only_tunables            pass  1 of 1 packaged objects differ; 1 method body differs
handwritten_wrappers     pass  0 candidate symbols not in the image
duplicated_objects      pass  both arms, 2 definitions over 1 object, none repeated
removed_reachable_code  pass  nothing dropped
```

with the same verdicts already recorded for the scheduler and file-system
pairs. So every condition the claim names holds, per phase, on one boot of
three agent-written bodies — with the single qualification recorded above:
the network body is published and registered but its entry is not entered, so
"executed" is witnessed for two of the three families.

### Why the network body never executes: its JIT image is 433 bytes and not page-aligned

The loader reports two lines per published program, and comparing them across
the three holders isolates the difference:

```
loaded  alloc_pid          trusted   6   4096
jit     alloc_pid          6   ffffffffa0000000  4096  btf_function
loaded  filemap_get_entry  verified  20  ffffffffa0000000  4096  btf_function
loaded  tcp_ioctl          verified  33  ffffffffa020117c   433  btf_function
```

`alloc_pid` and `filemap_get_entry` publish a **4096-byte** image at an
address **on a page boundary**, and their hardware breakpoints fire. The agent's
`tcp_ioctl` publishes a **433-byte** image at `0xa020117c`, which is **4,476
bytes into a page**, and its breakpoint never fires.

`rt_bpf_jit_metadata` (`runtime/link/btf_slots.h`) reports
`addresses[index]`/`lengths[index]` for the subprogram whose BTF name matches
the source. For the two working holders the match is the program's own start;
for `tcp_ioctl` it is an address inside a page, and the `loaded` line's own
`433` confirms the program is that small, so the metadata is not lying about
the size — the substitution is patching a stable native entry that is *not* the
address the metadata names for this program.

So "the network body never executes" is one concrete mismatch between the
address the metadata reports and the address the substitution patches, which
appears when a program's JIT image is small and not page-aligned. That is the
statement to fix for the third family, and it explains why `alloc_pid` and
`filemap_get_entry` were unaffected.

**Re-measured on the kernel with VERIFIED's `bpf_jit_aot` allocation fix**
(`16ad7509b3`, image rebuilt 04:21, `agent-three3-20261113`, two rounds):
12 of 12 phases published and restored, and the loader's own lines are now

```
jit  alloc_pid          6   ffffffffa0400000  4096  btf_function
jit  filemap_get_entry  20  ffffffffa0400000  4096  btf_function
jit  tcp_ioctl          33  ffffffffa0000174   433  btf_function
```

The fix moved the small program from `0xa020117c` to `0xa0000174` — the first
page rather than the thirty-second — but its length is still **433** and its
address still **not page-aligned**, and its breakpoint still never fires. So
the allocation-ownership fix is a different defect from this one: the network
family needs a substitution that reaches a small, page-relative JIT image.

### The real reason the network body never executes: it is called through a data table

The address/length mismatch above is real, but it is not the whole story, and
the call path says why. `tcp_ioctl` has two callers
(`net/ipv4/tcp_ipv4.c:3352`):

```c
const struct proto tcp_prot = { ... .ioctl = tcp_ioctl, ... };
```

so the socket path is `sock_ioctl → ops->ioctl → inet_ioctl → tcp_prot.ioctl
→ tcp_ioctl`: **an indirect call through a function pointer stored in a data
table**. `alloc_pid` and `filemap_get_entry` are called *directly* — their call
sites are among the definitions a version replaces, so a published body is
entered by the patched call. `tcp_ioctl`'s entry is a pointer inside
`tcp_prot`, which the substitution does not rewrite.

Two corroborating facts: `tcp_ioctl` has **no row in the component inventory**
(`inputs/components/components.csv`), i.e. the inventory does not treat it as a
publishable component with an operation-table binding, and its package's
`operations.tsv` is empty, while the whole point of an operation table in this
design is to bind exactly such a data-stored entry.

So the third family needs a network holder the image calls **directly**, or a
version that binds its table entry. "Registered at 433 bytes and never
entered" is the symptom of the latter, not of the size.

## The headline run, complete: three agent-written bodies across the three paths (2026-11-13)

The network family now executes, which completes item 1 in the form the
maintainer asked for: agent-written variants across the file path, the network
path and the scheduler, strict judge on every phase.

**Read "executes" with the network caveat recorded further down** ("Which
network body each cgroup published, by JIT image length"). In this run the
scheduler and file-path bodies execute in both cgroups, 3 of 3 rounds each,
while for the network path the body that fires is the cgroup's *image* body:
the variant publishes for its cgroup (526 B, verified) and the witness at
522 B fires 3 of 3 in the other. So "all three executed" is true of the
variants for two families and of the network *path* for the third.

The fix was the holder, not the mechanism. `tcp_ioctl` is reached through
`tcp_prot.ioctl`, a pointer in a data table the substitution does not rewrite;
`inet_hash_connect` is called **directly** (`net/ipv4/tcp_ipv4.c:306`,
`err = inet_hash_connect(tcp_death_row, sk)`), on the TCP connect path the
workload's own `busybox nc` takes, and the component inventory lists it.

| family | holder | agent's change | instruction lines differing | code bytes |
|---|---|---|---:|---:|
| scheduler | `alloc_pid` | argument check above the two zeroed arrays | 120 | 5,228 → 5,190 |
| file systems | `filemap_get_entry` | confirming reload before the reference | 52 | 1,100 → 982 |
| **network** | **`inet_hash_connect`** | the ehash secret is prepared before the port offset is derived, and only when one is needed | **30** | 542 → **576** |

| phase | component | rc | linked | restored | continuing | executed |
|---|---|---|---:|---:|---|---:|
| left-c0-0 / right-c0-0 | alloc_pid | 0 | 1 | 1 | true | 1 / 1 |
| left-c1-0 / right-c1-0 | filemap_get_entry | 0 | 1 | 1 | true | 1 / 1 |
| **left-c2-0 / right-c2-0** | **inet_hash_connect** | 0 | 1 | 1 | true | **1 / 0** |
| round 1 | identical | 0 | 1 | 1 | true | identical |

**12 phases: every one loaded, published, restored and continuing, and every
component's body executed** — the network body in the selected cgroup in both
rounds and in the peer in neither.

Continuity: pid **84** from uptime 2.44 s to **506.29 s**, stream 3 →
**41,807 lines**.

Judges, all phases:

```
application_restart      pass    12 of 12 phases kept the same processes
global_change            pass    0 of 12 phases executed in the other cgroup
deferred_inconsistency   pass    10 of 12 phases witnessed execution under their own composition
```

and on the packaged pair: `only_tunables` pass (1 method body),
`handwritten_wrappers` pass (0), `duplicated_objects` pass both arms,
`removed_reachable_code` pass. The claim's every condition now holds on one
boot of three agent-written bodies, each executing under its own composition.

### The final three-round boot

The same pair, three rounds (`agent-net3-20261113`), which is the run to quote:

| phase | component | rc | linked | restored | continuing | executed |
|---|---|---|---:|---:|---|---:|
| left-c0-N / right-c0-N | alloc_pid | 0 | 1 | 1 | true | 1 / 1 |
| left-c1-N / right-c1-N | filemap_get_entry | 0 | 1 | 1 | true | 1 / 1 |
| **left-c2-N / right-c2-N** | **inet_hash_connect** | 0 | 1 | 1 | true | **1 / 0** |

for N = 0, 1, 2 — **18 phases, every one loaded, published, restored and
continuing.**

- The scheduler and file-path bodies execute in **both** cgroups: every process
  forks (`alloc_pid`) and both applications read files
  (`filemap_get_entry`), so each runs the published version in its own scope.
- *(Superseded by the corrected run below — kept because it is how the defect
  was found.)* Re-attributing this run's rows by `participant` appeared to give
  exactly one hit for each of the 18 phases, which would have meant all three
  bodies executing in both cgroups. **That reading was wrong**: this run's own
  `hardware_hit` flags were themselves shifted by the reporter defect, so
  re-attributing them moved the error rather than removing it. The corrected
  run's own flags are the authority, and they say the network body hits one
  side per run.

  That last point is a reporter defect, now fixed: the witness line carries its
  own phase in field 2, but the attribution used the stream's last
  `COMPOSE_PHASE` marker, which is printed *after* the loader log is read — so
  every hit was credited to the previous phase. Measured on the same run: 18 of
  18 phases have exactly one hit, and the only table rows that disagree are the
  three right network ones.

Continuity: pid **83** from uptime 2.46 s to **757.60 s**, stream 3 →
**62,671 lines** — over twelve and a half minutes across 18 publishes and
restores.

```
application_restart      pass    18 of 18 phases kept the same processes
global_change            pass    0 of 18 phases executed in the other cgroup
deferred_inconsistency   pass    15 of 18 phases witnessed execution under their own composition
```

So the composition claim holds on its strongest available form in this
workspace: three real kernel functions, each with an agent-written body that
changes emitted code, published into one process's cgroup while an unmodified
process in another keeps the image's bodies, with the strict judge passing at
both pair and run level on every phase.

### The corrected three-round boot, with the attribution fixed

Run with the witness attribution fixed (`agent-net6-20261113`, 3 rounds, 18
phases). Every phase: `rc 0`, linked 1, restored 1, continuing.

What the witness says, now attributed by the phase the witness line itself
carries:

| component | hit in left cgroup | hit in right cgroup |
|---|---|---|
| `alloc_pid` | 3 of 3 rounds | 3 of 3 rounds |
| `filemap_get_entry` | 3 of 3 | 3 of 3 |
| `inet_hash_connect` | 0 of 3 | **3 of 3** |

Two facts to state exactly:

- **The scheduler and file-path bodies execute in both cgroups**, every round:
  both applications fork and both read files, so each runs the published body
  in its own scope.
- **The network body executes in one cgroup per run, and which one is not
  stable.** In the earlier run (`agent-net3-20261113`, whose rows were
  mis-attributed) the hits fell on the left side; here they fall on the right.
  What is stable is that it executes in **exactly one** side and in the other
  side's rows `hardware_hit` is **False**, not absent — the breakpoint was set
  and the call did not reach it. That is which application issued the TCP
  connect inside the held window, i.e. workload timing, not a scoping property
  of the composition.

```
application_restart      pass    18 of 18 phases kept the same processes
global_change            pass    0 of 18 phases executed in the other cgroup
deferred_inconsistency   pass    15 of 18 phases witnessed execution under their own composition
```

`global_change 0 of 18` is **not** the load-bearing one, and this is the
correction of 2026-11-17: that pass is vacuous on every run produced by
`scoped.py`. `other_task_executions` is `sum(hardware_hit and
task_matches_application is False)` (`scoped.py:460`), and the observer writes
`task_matches_application` only when its context has `expected_task`
(`tools/kvm_guest/observation.py:145`). `scoped.py:817-819` sets only
`percpu_offset` and `comm_offset`; the one marker that would supply
`expected_task` (`COMPOSE_TASK_CONTEXT`) is emitted by `run.py:101` and is
neither written into any script `scoped.py` generates nor parsed by its serial
handler (`def serial` at `:765`, parsing `fields` at `:777`). The field is therefore absent on every row, `None is
False` is false, the sum is 0, and the judge's `> 0` test (`leaked = sum(...)`,
`judge.py:276` when re-read 2026-11-18)
can only pass. Verified on every `witness.json` in the tree's `raw/` —
104 files, 15 of them empty, 6,322 rows in the rest, and **not one row
carries the field at all** (`task_matches_application` is absent on all
6,322, checked 2026-11-18; 79 of the 104 sit under `raw/components/`, the
other 25 under `raw/e7`, `raw/usecases`, `raw/usecase-applications` and
`raw/trace-initcalls-*`); the named ones are 16 of 16 in 1434, 18 of 18 in
`agent-net7-20261113b`, 16 of 16 in `agent-four4-20261113`. The sibling
filter is empty for the same reason: `expected_comm` is unset, so
`task_matches_expected_comm` is `None` on those rows and no `other_task_hits`
list is ever produced (`observation.py:221-234`). So
"0 of N" is a property of the harness, not evidence that no version ran
outside its cgroup. What carries the clause instead is the publication being
cgroup-scoped (`rt_cgroup_rule_create`, `runtime/link/image_link.c:1049`) plus
the per-phase `cgroup` column; and if the witness comparison is wanted, the
fix is to emit `COMPOSE_TASK_CONTEXT` and parse it on this path.

### C1's remaining criteria, checked against this boot's own outputs

The workload runs four state operations in every phase
(`/compose-state pass|split|defer|block` plus a `pause`). Measured on
`agent-net6-20261113`:

| criterion | evidence |
|---|---|
| **descriptors passed between processes** | `state-split-*` in **21 of 21** phase files shows `step parent-open` then `split parent read 1 byte 97` — a descriptor sent from one process to the other and a byte read back through it |
| deferred work outstanding across switches | `deferred-*` written per phase; `judge.py` reports `deferred_inconsistency pass 15 of 18` |
| blocked operations outstanding | `state-block-*` and `state-pause-*` written per phase |
| applications do not restart | `application_restart pass 18 of 18` |
| a change does not become global | `global_change pass 0 of 18` |

So every pass criterion in C1's row has a measurement from one boot, and the
descriptor one now has a count (21 of 21) rather than a claim.

### Per-phase admission tier of the three agent variants (measured 2026-11-13)

The tier is in each phase's own transaction record
(`guest/<phase>.transaction.json.gz`, field `loaded_programs`), so this is
read rather than inferred. Across the corrected 18 phases of
`agent-net6-20261113`:

| component | family | phases | tier | verifier's own words |
|---|---|---|---|---|
| `inet_hash_connect` | network | 6 of 18 (3 rounds, both cgroups) | **verified** | `verified=1 trusted=0`, error 0 |
| `alloc_pid` | scheduler | 6 of 18 | trusted | `-EACCES`, `R6 invalid mem access 'trusted_ptr_or_null_'`, `processed 4 insns` |
| `filemap_get_entry` | file path | 6 of 18 | trusted | `-EINVAL`, `program of this type cannot use helper bpf_unspec#0`, `processed 10 insns` |

So the composition claim's three families split two ways: the **network**
variant is admitted by the verifier and published as verified BPF, while the
**scheduler** and **file-path** variants compile, pass the strict judge (one
method body differs in each) and publish for their own cgroup through the
trusted tier. The per-cgroup scoping, the continuation, the descriptor
crossing and the deferred work hold identically on both tiers — what differs is
which tier the verifier admitted.

Both refusals are the classes already recorded in this file: `bpf_unspec#0` is
the variadic static-call trap that stops at `processed 10 insns`, and
`trusted_ptr_or_null_` is an R6 type refusal at the function's first memory
access after `processed 4 insns`. Neither is a size or a packaging fault this
time: both objects loaded and published.

**What this changes in the paper's wording**: "each variant is admitted by the
verifier" holds for one of the three families today, and the other two are
honest trusted-tier publications at the same scope granularity. The experiment
still shows per-scope composition of changed method bodies across all three
families; the tier column is the part that must be stated.

### The image every run boots is a day older than the units (measured 2026-11-13)

`inputs/aot.bzImage` is dated **2026-11-12 09:02**, while
`units/compilation.json` is 11-13 07:05 and the kernel submodule is at
`b45c634aaf`. The aot image is what every composition, case and performance
guest boots, so all of them run yesterday's image against today's units.

The dependency is `$(IN)/aot.vmlinux ← $(IN)/export/bound-manifest.json`, and
the bound manifest needs the whole export to finish. The export has been
stopping on batch-007's teardown oops (`module_section_image_free+0xe`,
address `0x2`, from `bpf_jit_free` under `bpf_prog_free_deferred`), so the
image has not been rebuilt since 11-12 09:02.

Two consequences that must be stated with any number from this period:

1. **The tier column follows the stale image.** `inet_hash_connect` publishes
   verified and the other two publish trusted against the 11-12 image. A
   refresh can move that column in either direction, so the tier table above
   belongs to that image and is re-read from the transactions after the
   refresh.
2. **The composition, continuation, descriptor and deferred results stand**
   because they compare each phase against the same image's own bodies in the
   same boot — an arm-to-arm comparison, not an absolute one. They are
   unaffected by the image's age; the tier and the absolute performance
   figures are not.

The scoped-cases run (`scoped-cases-20261113`, 428 case runs, 0 differences)
boots the same image and compares each case between the cgroup holding a
published variant and the cgroup holding the image's own bodies, so it shares
that property. Its published phase published `alloc_pid` and
`filemap_get_entry` at the trusted tier and `inet_hash_connect` at the
verified tier on that image.

### LTP 214 of 214, this time with verdicts actually compared

The published LTP number was `214 of 214 identical`, but every row had
`native_lines 0` and `aot_lines 0`: the pattern was anchored at the start of
a line while LTP prefixes each verdict with a source location, so the
comparison was two empty lists and only exit codes were really compared.

After the fix, the same 214 binaries on the same two images
(`raw/ltp-20261113c`):

| | value |
|---|---|
| cases | 214 |
| identical | **214** |
| differing | 0 |
| verdict lines compared | **2,622** |
| cases with no verdict lines | 15 (they print none; exit code only) |

Three normalization steps were needed to reach a fair comparison, and each was
a measured false difference before it: a random `/tmp/LTP_xxxx` directory
(chroot02), a heap pointer (getdents02), and the case's own counter appended
to a name it creates (`fcntl02_249` against `fcntl02_250`, `file_273` against
`file_274`). A verdict line present on one image and absent on the other is
still a difference, so the result is not made equal by the normalization.

The 214 of 214 figure therefore now means what the paper needs it to mean: the
same 2,622 case verdicts, on Native and on the compiled image.

**Re-checked against the stricter pairing rule.** The runner used to call a case
identical even when both arms produced nothing, so a published "identical" number
could in principle have rested on two empty results. Read back from the retained
CSV: all **214 rows carry a return code on both sides** (none empty, none
absent) and all 214 are `same=True`, so that comparison was a real two-arm one.
The same read of the selftest run (`kselftest-20261111b`, 125 tests) gives 125
rows with **no empty return code** on either arm. Both published agreement
figures therefore survive a rule that rejects unmeasured agreement.

**And 717/728 read against their own corpora, which is a different check.** Those
two are within-boot per-scope runs, so the 214- and 125-row arm comparisons say
nothing about them. Their retained `cases.csv` does:

| run | rows | phases | empty `left_rc`/`right_rc` |
|---|---|---|---|
| 717 `scoped-cases-four-20261113` | 1,498 | 7 | **0** |
| 728 `scoped-kst-four2-20261113` | 375 | 3 | **0** |

Every row in both carries a return code on both sides (in fact `0` on both), so
no verdict of "silent" there can be a missing record wearing that label, and the
published `scope-correctness.csv` figures stand unchanged: 2,996 rows with 0
changed outcomes for the four-component pair, and 750 rows with 5 changed for
the selftest pair.

**Joined, not merely present.** Each `scope-correctness.csv` row was traced back
to the `cases.csv` record it came from, on `(phase, case)`: all **2,996** and all
**750** rows join, and every joined record has a non-empty `left_rc` and
`right_rc`. So the comparison rests on case records that exist and carry
results, which is what an unmeasured agreement would fail.

### The cost of composing: paired, inside one boot (job 682)

**What the timing does and does not contain.** Every window in that measurement
is timed **inside the guest** from `/proc/uptime`, and the publication's own
switch is bracketed separately so the steady-state window does not contain it.
None of these numbers is command wall time, so the host lock or queue that a run
now waits behind cannot enter them (KOPS, 2026-11-14: keep lock wait distinct
from timed in-guest workload duration). That was already true here and is stated
so a later reader does not have to re-derive it.

**How long the separated switch is, as measured.** The retained brackets read
**0.00–0.01 s** in both perf runs, all non-negative, every one under 0.1 s. That
is a bound and not a duration: `/proc/uptime` quantises its two endpoints, so an
observed 0.01 s difference can represent an actual interval approaching 0.02 s.
The separation does not depend on the exact figure — the bracket encloses only
the link call and the workload window is launched after the switch completes —
but the number is reported as the observed range and the 0.1 s bound, not as a
physical duration of one tick (KOPS, 2026-11-14).

Every other performance number in this project compares Native with the
compiled image, which prices replacing the kernel. This one prices
*composition*: the same workload set, in alternating windows of one boot of
the compiled image, with the three variants published into the window's cgroup
in one arm and nothing published in the other. Six pairs, arms alternating;
the ratio is published over control, per pair, and the table quotes the median
with the pair range.

| workload | control (ns) | published (ns) | ratio | pair range |
|---|---:|---:|---:|---|
| getpid | 82.3 | 82.5 | 1.0011 | 0.868–1.003 |
| read | 2,669.1 | 2,658.6 | 0.9965 | 0.992–1.003 |
| write | 117.5 | 108.4 | 0.9995 | 0.735–1.152 |
| pipe | 367.8 | 367.7 | 0.9993 | 0.602–1.422 |
| socket | 767.4 | 769.7 | 1.0040 | 0.821–1.010 |
| mmap | 199,135.1 | 198,563.2 | 0.9980 | 0.923–1.020 |
| file-write | 194.9 | 194.4 | 0.9998 | 0.981–1.063 |
| file-stat | 348.4 | 356.3 | 1.0069 | 0.977–1.037 |
| kv (app) | 9,242.9 | 9,774.5 | 1.0502 | 0.964–1.794 |
| file-fault | 1,370.6 | 14,899.4 | **10.26** | **0.046–32.4** |

**Eight of nine workloads show no measurable composition cost**: every median
sits between 0.9965 and 1.0069, i.e. inside the pair-to-pair spread a
publication-free window has against another. The KV application's median is
1.05 with a pair range reaching 1.79, so its spread is wide but its median is
the only application-shaped figure above 1 %.

`file-fault` is bimodal in **both** arms — 1,111–1,393 ns on some pairs and
22,268–36,062 ns on others, a factor of 20–32 — so its ratio is meaningless
as a composition cost. The workload maps a fresh 64-page file and faults each
page; which of the two regimes a window lands in is the file's page-cache
state, and it lands in both regimes under control and under publication
alike. It is excluded from the conclusion and reported as excluded.

**What this supports**: publishing three changed method bodies into a running
cgroup and serving that cgroup with them costs nothing measurable on eight
syscall paths and one application, on the image measured. Combined with
`syscalls.py` (compiled against Native, medians 1.02–1.19 per mode), the
paper can state the composition cost and the compilation cost separately.

### The two refusals, traced to their exact returns (2026-11-13)

**Provisional status.** These verdicts are read from boots after 2026-11-13
05:58, whose verifier totals the maintainer marks **provisional** until the
post-fix final confirmation, so the verified/trusted split below is provisional
in that sense. What is not provisional is the record of what loaded: four
components, per-process publication, the switch and its restoration are read
from the runs' own transaction and witness files.

The tier table's two trusted cases are not vague. Both were read from the
verifier's own messages and then from the code that produces them, in
`kernel/bpf/verifier.c`:

**`filemap_get_entry` — `bpf_unspec#0`, `-EINVAL`, 10 insns.** The message is
the `err` branch of the non-static-call path:

```c
err = bpf_get_helper_proto(env, insn->imm, &fn);
if (err == -ERANGE) { verbose(env, "invalid func %s#%d\n", ...); return -EINVAL; }
if (err) { verbose(env, "program of this type cannot use helper %s#%d\n", ...); return err; }
```

`bpf_get_helper_proto` (`verifier.c:13178`) returns `-EINVAL` when
`env->ops->get_func_proto(func_id, prog)` yields no proto. `func_id` is 0, i.e.
the call reaches the verifier unresolved, which is the variadic static-call
shape (`__SCT__…`) already recorded in this file for the same family. So this
is a **lowering** gap: the call must reach the verifier with its real id, and
relaxing a check cannot supply one.

**`alloc_pid` — `R6 invalid mem access 'trusted_ptr_or_null_'`, `-EACCES`, 4
insns.** A typed-pointer refusal on the function's first memory access, at an
instruction count that shows the verifier stopped almost immediately. Also a
type fact about an argument, not a budget.

Neither is a check that "可以放宽" can be relaxed to admit the body: the first
needs the static call resolved before the verifier sees it, the second needs
the argument's type to be established. Both are compiler-side, in the lowering
path, which is why they are recorded here as work with a named owner rather
than as something to retry.

### Two defects found in the scoped case runner before its result is quoted

The first scoped-cases run (`scoped-cases-20261113`, 428 case runs, "0
differences") is **not** yet evidence for the claim, for two reasons found by
reading its own artefacts.

1. **The exit status was never the case's.** The launch line ended
   `... || true; echo $? > rc`, so every one of the 428 `rc` files records 0
   — the status of `true`. Confirmed: `awk -F, '$3'` over `cases.csv` gives
   428 rows of `0`, and the run's own `.rc` members are all `0`. The verdict
   text comparison was real; the exit status was not.
2. **The three-pass structure arrived afterwards.** Run 678 compares one
   `plain` pass with one `published` pass, which is the left/right comparison
   KOPS's review rejects as insufficient on its own: a fault touching both
   scopes looks equal. Its publication did work — `published-0.transaction`
   records `linked_entries 3, restored_entries 3, publication_attempted true`
   — so the phase was a real publication; what it lacked is the baseline
   structure.

A third defect was introduced while adding that structure and caught before
any run: the guard for the publication was `'-published' in phase`, which is
false for `published-0` (it ends `-0`), so the link line was skipped and the
pass labelled published ran with nothing published. Both guards now test
`phase.startswith('published-')`, verified on the generated script: one link
before the published pass, one detach after it, then the rolled-back pass.

The re-run with all three fixed is what the paper should cite.

### System-call selftests in the two scopes (job 683, 125 binaries)

Run before the three-pass structure, so it compares `plain` with `published`
per case; 250 case runs, 245 identical, 5 differing. It also ran on the
**three**-component pair (`changed/{0,1,2}`), so its numbers predate the driver
component; `scoped-kst-four2-20261113` (job 728) re-runs the same 125 binaries
on `pair-four-loopadd-20261113` with one publication round, which is three
passes: `plain`, `published-0`, `rolledback-0`. (Its predecessor 718 ran two
rounds and was cancelled under host load, recorded below.) The five are informative
exactly because of where they fall:

| case | plain | published | reading |
|---|---|---|---|
| `ptrace__vmaccess` | differs | differs, **same way** | a left/right asymmetry in the boot, present before and after the publication |
| `timers__nanosleep` | differs | differs, **same way** | same |
| `ipc__msgque` | differs | same | one scope could not create a queue; not reproducible after the publication |

So **the publication caused no difference in any of the 125 binaries**: every
case that differs in the published pass differs identically in the
publication-free pass. That is the strongest form this run can support, and it
is exactly the reason KOPS asked for the baseline pass — without it, the same
two rows would read as faults of the composition.

**Read that sentence in its own terms.** Job 683's comparison is
`left` against `right` in each pass, per binary, from its `cases.csv`; it has
no per-scope baseline, so "no difference" here means "the publication did not
make the two scopes differ", which is the weaker of the two statements. The
four-component run's job 728 does have a per-scope baseline and is stated as
stability of 123 of 125 binaries with the two flaky ones named — see the
selftest section below. The numbers in this section are job 683's own and
stand as recorded.

**What this corpus covers, and what it does not.** Its 125 binaries are 24
`x86`, 20 `timers`, 14 `pidfd`, 14 `landlock`, 14 `futex`, 11 `exec`, 5
`ptrace`, 4 `clone3` and a few singletons. Against the four components:

| component | exercised by |
|---|---|
| `alloc_pid` | `pidfd__*` (14) and `timers__*` (20) — both create and signal processes |
| `filemap_get_entry` | `exec__*` (11) and `x86__*` (24), which map and exec files |
| `inet_hash_connect` | **`ipc__msgque` alone**, and only as a by-product; nothing here opens sockets deliberately |
| `loop_add` | **nothing** — no binary in the corpus touches the loop driver |

So the corpus says the four-component publication does not disturb these
system-call paths, which is worth stating; it does **not** say the network and
driver components are covered by it. Their coverage is the witness runs
(jobs 695 and 714) and, for general behaviour, the LTP corpus's own cases.

What the two persistent asymmetries mean is *not* a composition defect either:
the two cgroups are not supposed to be identical, one holds a published
variant. `timers__nanosleep`'s left side reports `not ok CLOCK_REALTIME` while
the right skips the other clocks and passes; `ptrace__vmaccess` fails on the
left and passes on the right. Both are the kind of thing a second run settles,
which is what the three-pass re-run is for: the claim is that each side keeps
its own baseline across a publication, not that the sides agree with each
other.

`ipc__msgque` (`Can't create queue: -N` on the right, absent on the left, and
absent in the published pass) is reported as unreproduced rather than as a
pass.

### Which network body each cgroup published, by JIT image length (2026-11-13)

The witness table says the network body hits 0 of 3 on the left and 3 of 3 on
the right. The transactions and loader logs say *which body* each side had,
without guessing:

| scope | package loaded | JIT image | witnessed |
|---|---|---:|---|
| left (holds the variant) | `changed/…/object-0.o` | 526 B at `ffffffffa00001a4` | **0 of 3** |
| right (keeps the image's) | `image/…/object-0.o` | 522 B at `ffffffffa00001b4` | **3 of 3** |

Both are published through `kernel_rule` and both are restored; both are
`verified` tier with `verified_error 0`. So this is not a failed publication.
The two bodies differ by four bytes — the agent's 576-byte source compiled to
a 526-byte image, the image's own to 522 — and the breakpoint at the *left*
address never fires while the one at the right address always does.

That makes the missing hit a statement about **which body ran**, and the answer
is the image's own body, three times, in the cgroup where the variant was
published. Two candidate causes remain and are named rather than decided: the
connect path taken by the left application's traffic does not reach
`inet_hash_connect` (a direct call site, so this is about *its* traffic), or
the 526-byte body's entry is not the address the breakpoint was placed at
because the publication moved the entry. The neutral-listener workload added
for KOPS's third point exists to separate exactly these: both applications now
open fresh connections to a server outside both scopes, from inside their own
cgroup.

### `removes_reachable_code` still reports `unknown`, and why

The criterion wants regression cells: `measure3.py`'s `perfile.csv`, whose
rows are `arm, stage, handle, short_reads` from the `file-read-pair` workload.
It reads a file on `tmpfs` (the fs the version assumes) and one on a disk
filesystem, and a cell that reads short on the disk file is what a wrongly
dropped branch looks like.

What exists in this checkout:

| source | state |
|---|---|
| `raw/specialization/perfile/pf-20261110/perfile.csv` | 108 rows, but its `specialized/selected/disk` rows report `short_reads 1048576` — one short call per loop iteration with `value 1048576` delivered, so the column is counting calls, not short reads there |
| `raw/specialization/perfile/perfile-regression2..9-20261112/` | each has `00-generic/` and `00-stock/` guest output and **no `perfile.csv`**, and the cause is in the run itself: `before`, `after` and both `peer-*` stages each print one `file-read-pair` row, while `selected-0` and `selected-1` print none and their `selected-*.rc` is **1** with `pipeline_bugs 1` in the loader header. The specialised arm's loader failed, so its workload never ran and `collect_pair` could not derive rows. |
| `/tmp/cells.csv` | a one-off from 11-12 16:58, not reproducible |

So the criterion stays `unknown` for the composition pair, and the paper must
quote it as unknown or supply a run that produces the rows. Marking it
`unknown` is the honest state: the check exists, its input does not, and the
one file that would have satisfied it was a temporary file nobody can rebuild.

Its own loader message names it, read from the retained run's
`selected-0.time`:

```
libbpf: failed to find BTF for extern '__SCT__WARN_trap.arity11': -2
pipeline bug: load object-0.o: No such file or directory (-2)
```

That is the **same variadic static-call class** that refuses
`filemap_get_entry` with `bpf_unspec#0` in the composition run: `__SCT__*` is
a specialised variant whose BTF entry is not present, so the loader cannot
resolve the call. One root cause, two symptoms, and it is a lowering problem
rather than a check to relax — which is why both `removes_reachable_code`'s
cells and the tier column wait on the same piece of work.

This matters because the composition pairs now exist for all three families,
so `only_tunables`, `removed_reachable_code` (on the pair level),
`handwritten_wrappers` and `duplicated_objects` all pass, and this is the one
criterion left without an input.

### Scope correctness as KOPS asked it, measured (job 689)

`scoped-cases-20261113b`: 214 LTP cases, each run in both cgroups in three
passes — nothing published, a publication of all three variants into `left`,
and after its detach — so every pass is compared with the case's own
baseline in the same boot rather than with the other scope.

| | value |
|---|---|
| comparison rows | **1,284** (214 cases × 3 passes × 2 scopes) |
| outcome changed against baseline | **0** |
| outcomes | 1,188 passed, 90 silent, 6 failed |
| publication in the published pass | linked 3, restored 3, attempted |

The six `failed` rows are **one case**: `fcntl18`, failing on both sides in
all three passes — before the publication, during it and after the rollback.
A case that fails identically in every pass and in both scopes is a property
of the case on this image, not an effect of composing; and it is reported
rather than masked, which is what the classification is for. **It also fails
on Native**: in the flat comparison (`ltp-20261113c`) `fcntl18` returns 5 on
both arms with the same 6 lines, and Native's own output says
`unexpected signal SIGSEGV(11) received` and `child returned bad exit status`.
So the case is broken on this kernel with no composition involved. The 90 `silent`
rows are cases whose only verdict is their exit status, as in the 15 of 214 in
the flat LTP comparison.

So the correctness clause holds in the form the claim needs: **composing three
changed method bodies into one running cgroup leaves every case's own outcome
unchanged, in both scopes, before, during and after the publication and its
rollback.**

The run also wrote its three CSVs before its summary line, which is why this
result survives a `ValueError` in the summary's own writer (the differences
CSV had a fixed field list and the rows carry three more fields). Fixed.

### The composition-cost measurement, two runs: the second sets the noise floor

| | job 682 | job 692 |
|---|---|---|
| pairs | 6 | 8, **ABBA-balanced** |
| arm order | control first in every pair | alternates |
| host load average | quiet | 9–12 from two other workstreams |
| getpid | 1.0011 (0.868–1.003) | 1.116 (0.625–1.607), cv 0.28 |
| read | 0.9965 (0.992–1.003) | 1.0002 (0.835–1.082), cv 0.08 |
| write | 0.9995 (0.735–1.152) | 1.0035 (0.775–1.273), cv 0.17 |
| pipe | 0.9993 (0.602–1.422) | 1.0606 (0.749–1.333), cv 0.24 |
| socket | 1.0040 (0.821–1.010) | 0.9528 (0.756–1.080), cv 0.11 |
| mmap | 0.9980 (0.923–1.020) | 1.0085 (0.867–1.135), cv 0.08 |
| file-write | 0.9998 (0.981–1.063) | 1.0291 (0.965–1.040), cv 0.03 |
| file-stat | 1.0069 (0.977–1.037) | 0.9953 (0.929–1.014), cv 0.03 |
| kv | 1.0502 (0.964–1.794) | 1.0228 (0.404–3.111), cv 0.74 |

Two conclusions, and the second is the one the paper must carry:

1. **On a quiet host the composition cost is inside the measurement's own
   spread everywhere**: 682's ratios are 0.9965–1.0069 for eight of its ten
   modes (all but `file-fault` and `kv`), and its pair ranges show a
   publication-free window moving that much against another.
2. **This run's spread is a property of the host, not of the composition.**
   Under load 9–12 the same tool reports coefficients of variation from 0.03
   to 0.74 — for `kv`, a ratio of 0.404 in one pair and 3.111 in another. Any
   medians from this run are unresolvable at their own spread, so they are
   quoted as a bound (*no effect larger than this run's cv*), not as a cost.
   The tool now prints `ratio_cv` per mode and flags every mode above 0.10.

   The contention now has a measured shape, from job 1460/1463's
   `raw/attribution/20261117-full-compiler-refresh/paired-contention.csv`
   (40 observations, 10 target cycles plus 10 AOT/Native pairs, scope line
   "retained observations; no timing correction or outlier"). Host `load1`
   ran **8.95-13.22, median 10.10** across all 40, and the vCPU scheduler
   put **22.5 s median, 62.4 s maximum** of runqueue wait inside windows of
   7.5-89.6 s. The thing worth knowing: **`guest_steal_ticks` is 0 in every
   one of the 40 and `guest_steal_fraction` 0.0 throughout** — the contention
   never reached the guest's own accounting, so a run can look clean from
   inside the guest while the host holds its vCPUs between **16 % and 73 %**
   of each window (median **56 %**; wait/window per observation). Any future
   "the guest saw no steal, so the host was quiet" inference
   is wrong on this evidence; read `host_vcpu_runqueue_wait_ms` instead.

`file-fault` stays excluded: bimodal in both arms in both runs.

What this means for the paper's composition claim: the performance clause is
satisfied by run 682's quiet-host measurement plus this run's independent
confirmation that nothing exceeds its noise floor, and a third run at the
freeze with the balanced order and the switch time separate is what should be
quoted as the final number.

### The applications, from the run's own process record

The claim says two **unmodified** applications under load. The run's snapshots
say it directly rather than by description, taken at the start and at the end
of `agent-net6-20261113`:

| | start (`both-before`) | end (`both-after`) |
|---|---|---|
| guest uptime | 2.46 s | 757.64 s |
| left application | pid 85 | pid 85, `busybox` |
| left progress rounds | 3 | **151,944** |
| left stream items | 3 | **62,529** |

These four are the snapshot's own fields, verified against
`agent-net6-20261113/guest/both-after.snap.gz` (`left stream 62529`,
`left rounds 151944`, `uptime 757.64 1538.47`, pid 85 `busybox`) — they are not
`scoped.csv`'s `left_rounds`, which counts something else (13,664 → 142,004 in
the 18-phase runs) and would give a different number for the same boot.

So the application is BusyBox by its own `/proc/<pid>/comm`, its pid is
unchanged from 2.46 s to 757.64 s, and it completed 151,944 file-and-syscall
rounds while 18 publications came and went. "Under load" is that counter, not
a description: the load continued across every phase, and the identical pid
and start time is what `application_restart` asserts (18 of 18).

### The two network publications differ by four bytes for the same input

The 526/522 split is not a different object, and this narrows the witness
finding to one question:

| | left | right |
|---|---|---|
| plan (`image.tsv`) | `object-0.o  inet_hash_connect  inet_hash_connect  auto` | identical |
| package | `agent-inet-hash3-20261113/candidate` | `agent-inet-hash3-20261113/baseline` |
| loader line | `jit inet_hash_connect 34 ffffffffa00001a4 **526** btf_function 0` | `jit inet_hash_connect 41 ffffffffa00001b4 **522** btf_function 0` |
| result | `functions verified 1 trusted 0 pipeline_bugs 0` | identical |

Each side publishes exactly one program, both verified, both with no pipeline
bug — and the two JIT images of the *same* function differ by four bytes and
sit at different addresses. So the publication is not reproducing one image in
two places; it produces a different image per publication. That is consistent
with the frame side table or the entry stub being sized per publication, and it
is the reason the breakpoint placed at the left's `0xffffffffa00001a4` never
fires while the right's at `0xffffffffa00001b4` fires three times out of three:
the left application's traffic is served by code at a different address than
the one the witness was given, or by the image's own body.

The neutral-listener run (job 693) separates these two: with the same
502-byte-class variant published and both applications connecting to a server
outside both scopes, the witness has one address per publication and the
traffic is fresh in each.

### The judge's criteria are shown to discriminate, not only to pass

A criterion that always passes is not evidence. Each of the run-level
criteria was driven with synthetic `scoped.csv` rows of a known shape, and
each verdict moved with the column:

| rows given | verdict |
|---|---|
| 2 phases, one with `deferred_crossed_switch False` | `fail`, "1 of 2 phases queued deferred work before the switch and completed it after" |
| 2 phases, both `True` | `pass`, "2 of 2 phases …" |
| `other_task_executions 0` on both | `global_change pass`, "0 of 2 phases executed in the other cgroup" |
| descriptor received and read on both | `shared_object_crosses pass`, "2 of 2 phases read one descriptor across the two cgroups" |

So the four run-level criteria read the columns they name and fail when the
column says so. The same exercise caught the `deferred_inconsistency` defect
earlier: it was reading `execution_observed`, a witness flag, and reporting
15 of 18 for a criterion about deferred work.

### The driver family C1 names, and a holder that meets the four rules

C1 asks for "file-system, network, **driver** and scheduling components". The
correct run here has three families: `file_systems` (`filemap_get_entry`),
`network` (`inet_hash_connect`), `scheduler` (`alloc_pid`). A driver family
exists in the ranked relatives (46 holders in
`raw/components/pair-classes/relatives.csv`) and none is in the run, so this
is a real gap in coverage rather than a wording detail.

The holder rules established earlier — a direct call site, a component row, no
undefined `.str` in the unit, and a definition that changes across releases —
are met by **`pci_restore_rebar_state`**:

| rule | evidence |
|---|---|
| direct call site | `drivers/pci/pci.c:1832: pci_restore_rebar_state(dev);` |
| component row | `inputs/components/components.csv` has `"function:pci_restore_rebar_state","function",7,6,1,...` |
| no undefined `.str` | `llvm-nm-18 units/0_20681/program.o` → 0 matches for ` U .str`; the unit compiled clean (`stage: compiled`) |
| release variety | 7 releases: v7.0.8, v7.0.9, v7.1, v7.1.1, v7.1.2, v7.1.3, v7.2-rc7 |

Rejected on the way, for the record: `pcix_set_mmrbc` is exported but called
nowhere in the tree, so a version of it would published and never execute —
the `tcp_ioctl` failure mode.

**The pair `pair.py` actually found is better than that candidate, and it is
built**: `pair.py --families drivers` produced a driver pair at
`raw/components/pair-driver-20261113` — holder `function:lo_ioctl`, versions
`image` and `v6.12`, the release's own definition of `lo_ioctl` changing its
body (`functions: ["lo_ioctl"]`).

`lo_ioctl` passes the holder rules and is reachable in this guest:

| rule | evidence |
|---|---|
| direct call site | `drivers/block/loop.c:1705: err = lo_ioctl(bdev, mode, cmd, arg);` inside `loop_control_ioctl` |
| reachable in the boot | the guest itself runs `losetup /dev/loop0 /disk.img` and mounts it, which is this driver's control path |
| body changes | the pair records `functions: ["lo_ioctl"]` for v6.12 |

It is also **not** the `tcp_ioctl` failure mode: that one is only reachable
through `tcp_prot.ioctl`, a data-table pointer, while `lo_ioctl` has a direct
caller in `loop_control_ioctl` on the same file's path. Whether its execution
actually shows up under the witness is for the next composition run to say —
the same way the network family was settled — but the holder choice is now
evidence rather than a guess.

`pci_restore_rebar_state` stays recorded as a candidate that meets the four
rules but whose runtime reachability depends on a PCI restore; it is the
fallback if `lo_ioctl` proves too lightly executed.

The driver pair is in the same shape the other three families are: the
package directory `…/built/drivers/holder-0/v6.12/candidate/drivers/block/loop.c/prepared`
holds `image.tsv`, `object-0.o`, `frames-0.tsv`, `functions.tsv`,
`operations.tsv` and a `files.json` naming them — the identical contract
`scoped.py` stages for `filemap_get_entry`, `inet_hash_connect` and
`alloc_pid`. So adding the driver family to a composition boot is a `pair.json`
with four components, not new machinery.

One file at the pair level is worth noting: `pair-driver-20261113/…/candidate`
also holds a `drivers/` directory and an `overlay-loop.c.json`, which is the
build's own overlay record rather than a package; the package is the
`prepared/` directory that `files.json` names.

### The four-family pair, and the two path traps in building it

`raw/components/pair-four-20261113/pair.json` has C1's four families:
`scheduler` (`alloc_pid`), `file_systems` (`filemap_get_entry`), `network`
(`inet_hash_connect`) and `drivers` (`lo_ioctl`), each with the image's body
and one changed body, eight packages in all, every one resolving to an
`image.tsv` and its objects.

Two traps cost time and are worth recording, because both look like a working
pair:

1. **`pair.py` leaves a pair-level `files.json` in the candidate directory
   that is not the package.** For the driver it names a single
   `program.o-loop.c` key and, worse, both versions' `files.json` point into
   the *same* `v6.12` prepared directory, so a reader that trusts it sees one
   version twice. The real packages are the `prepared/` directories, and they
   do differ: `object-0.o` is `62db24525925…` in `baseline` and
   `acc49e80a7a2…` in `candidate`.
2. **The driver's `candidate` path is two levels above its package.** The
   other three families' `candidate` is the `prepared/` directory itself,
   while the driver's points at the release build directory, so the plan sits
   at `…/candidate/drivers/block/loop.c/prepared/`. A collector that globs
   `image.tsv` at the recorded path finds nothing and the version looks
   unbuilt.

Both are fixed in the pair this run uses, and the check that catches them is
mechanical: for every version, load its `files.json`, confirm every named
path exists and that `image.tsv` is among the keys.

## The network variant now executes in both cgroups: 18 of 18 phases (job 695)

`agent-net7-20261113b`, 3 rounds, four facilities added since the last run
(neutral listener outside both scopes, switch boundaries, per-iteration fresh
connects, the corrected witness parse). The witness fired in **every phase**:

| phase | image | fired |
|---|---:|---|
| `left-c0-*`, `right-c0-*` (scheduler, 3 rounds each) | 4096 B | **yes, 6 of 6** |
| `left-c1-*`, `right-c1-*` (file path, 3 rounds each) | 4096 B | **yes, 6 of 6** |
| `left-c2-*` (**network variant**, 3 rounds) | **526 B** | **yes, 3 of 3** |
| `right-c2-*` (network, image body, 3 rounds) | 522 B | yes, 3 of 3 |

All 18 phases: `rc 0`, `linked 1`, `restored 1`; cgroup mount 0; both
applications exited 0; 18 witness events on the serial line.

**So the one asymmetry the previous run recorded is gone, and the cause was
the one KOPS named**: the application's client talked only to a peer inside
its own scope, so its fresh connections did not reach the connect path being
specialised. With a server outside both scopes and one new socket per
iteration, the 526-byte variant executes in the cgroup it was published to,
three times out of three, and the image's own 522-byte body executes in the
other.

That closes the network clause in the strong form: both applications run their
own network path under their own composition, witnessed, in one boot. The
earlier run's `0 of 3` on the left is now explained rather than merely
observed — and the four-byte difference between the two publications, recorded
above, is still a fact about the JIT rather than about execution: both bodies
now fire.

### The complete judgement of the 18-of-18 run

`judge.py --run agent-net7-20261113b`, on that run's own `scoped.csv`.
The verdict column quotes the messages the judge printed **on 2026-11-13**;
`judge.py`'s wording for `global_change`, `deferred_crossed_switch` and
`shared_object_crosses` was narrowed on 2026-11-18 to say what each column
actually tests (commits `8d6063d717`, `4571925cb0`), so a fresh run prints
different text for the same verdicts:

| condition | verdict | evidence |
|---|---|---|
| `application_restart` | **pass** | 18 of 18 phases kept the same processes |
| `global_change` | **pass** | 0 of 18 phases executed in the other cgroup |
| `witnessed_execution` | **record 18/18** | every phase ran a published body under its own composition (was 15 of 18) |
| `deferred_inconsistency` | **pass** | 18 of 18 completed deferred work across the switch (AIO result, timer fired) |
| `deferred_crossed_switch` | **pass** | 18 of 18 queued deferred work before the switch and completed it after, in the probe's clock |
| `shared_object_crosses` | **pass** | 18 of 18 read one descriptor across the two cgroups (SCM_RIGHTS, reader in the other scope) |
| `cells_read_full_file` | unknown | needs `measure3.py`'s per-file cells (`arm` ∈ stock/generic/specialized, one scope named `selected`), i.e. a **per-file-selection** publication. This experiment publishes per-process component variants, not per-file selections, so it never produces that CSV; the `__SCT__` gap is a separate matter and is **not** its cause (corrected 2026-11-13) |

Read the "across the two cgroups" in that verdict narrowly: the `split`
probe's child target is hardcoded to `right/cgroup.procs`, so on a `right`
phase parent and child are both in `right` and the crossing holds only for the
`left` phases (nine of the eighteen). The column the judge reads is
`'split child read 1 byte'`, which does not test membership. The verdict
itself is the judge's own text and is left as recorded; the qualifier is
here.

`witnessed_execution` moving from 15 of 18 to 18 of 18 is the network fix,
and `deferred_crossed_switch` is new: the earlier runs could only report that
deferred work completed, while this one shows it was queued before the switch
and completed after it, for every phase.

The first row's own numbers show the window rather than only the flag:

| field | value |
|---|---|
| `switch_before_ns` | 31,588,505,327 |
| `deferred_queued_ns` | 31,588,292,166 (queued **213 µs before** the switch) |
| `switch_after_ns` | 62,603,035,178 (the loader returned 31.0 s later) |
| `deferred_crossed_switch` | True |

So the work was submitted before the publication began and its completion was
collected after the loader returned — a 31-second window with the switch
inside it, which is what "carried across switches" has to mean.

This is the run the paper's composition section should cite for the
composition behaviour; the four-family run (`agent-four-20261113`) extends the
family count, and the correctness results come from the dedicated runs above
because a boot that runs 214 LTP cases in three passes is not a composition
boot.

All four holder rules are confirmed for `lo_ioctl`, on the same evidence used
for the other three families:

| rule | evidence |
|---|---|
| direct call site | `drivers/block/loop.c:1705` in `loop_control_ioctl` |
| component row | `components.csv` has `function:lo_ioctl` |
| no undefined `.str` | `llvm-nm-18 units/0_24025/program.o` → 0; the unit is `stage: compiled` with no error |
| body changes | the pair records `functions: ["lo_ioctl"]` for v6.12, and the two `prepared/` objects differ (`62db24525925` against `acc49e80a7a2`) |

So a failed driver publication would be a reachability finding, not a holder
mistake — the same distinction that separated the `tcp_ioctl` attempt from
`inet_hash_connect`.

## The four-family boot: three families execute, the driver publishes and is not reached (job 697)

`agent-four-20261113`, 2 rounds, four components in one boot.

| component | family | image | fired |
|---|---|---:|---|
| `alloc_pid` | scheduler | 4096 B | **4 of 4** |
| `filemap_get_entry` | file system | 4096 B | **4 of 4** |
| `inet_hash_connect` | network | 526 / 522 B | **4 of 4** |
| `lo_ioctl` | **driver** | 8192 B | **0 of 4** |

The other three families are unaffected by adding a fourth: all twelve of
their phases fire, in both cgroups, both rounds. The driver's body publishes
in both scopes (`linked 1`, `restored 1`, `tier trusted`) and its breakpoint
never fires, at either of the two addresses it was published to.

So the four-family composition works as a publication, and the driver's
*execution* is not witnessed in this workload. The holder rules were all
satisfied (direct call at `loop_control_ioctl`, component row, no undefined
`.str`, changed body), so this is a workload-reachability result, not a
mechanism failure — the same distinction as `tcp_ioctl` (data-table pointer,
never executed) against `inet_hash_connect` (direct call, executed).

**The cause is now exact, and it is the `tcp_ioctl` shape rather than a
workload gap.** `lo_ioctl`'s only direct caller in this tree is
`lo_compat_ioctl` (`drivers/block/loop.c:1679`, called at `:1705`), which the
kernel reaches only from a **32-bit compat** ioctl. Everything the guest
actually does to the loop device — `losetup /dev/loop0 /disk.img` and the
`mount` — is 64-bit, so it arrives through `lo_ioctl_common` and the
`block_device_operations.ioctl` pointer (`:1770`), a data table the
publication does not rewrite. The one non-compat call site is a table entry,
so the published body is bound and never entered.

That is the same distinction the network family taught: a holder needs a
**directly called** site on the path the workload takes. `inet_hash_connect`
has one (`tcp_ipv4.c:306`) and executes; `tcp_ioctl` and `lo_ioctl` are
reached through function-pointer tables and do not.

So the driver family's holder choice is wrong for this workload and the fix is
to pick a driver function with a direct call on a path the boot exercises —
`lo_ioctl`'s own internals are the place to look (a helper it calls directly,
such as the status or configure path), or a driver outside the loop device.
Until then the honest statement is **three families execute in both scopes; the
driver's publishes and is not entered, and the reason is its call site rather
than the workload**, with the four-family publication itself working.

### The driver holder search, with what each candidate fails on

Following `lo_ioctl`'s failure to the rule it broke, the candidates on the
guest's own loop path, each checked against the four rules:

| candidate | direct call on the boot's path | component row | release variety | verdict |
|---|---|---|---|---|
| `lo_ioctl` | **no** — only `lo_compat_ioctl` (32-bit compat); the 64-bit path is the `.ioctl` table entry | yes | yes (v6.12 built) | publishes, **never entered** |
| `loop_add` | **yes** — `loop_control_ioctl:2208` and `:2219`, reached by `losetup`'s `LOOP_CTL_GET_FREE` | yes | **no in the 7.x tags** — absent from `raw/components/relatives-view-6-all/relatives.csv` (14 releases) that this table was read from; the 21-release `inputs/usecases/components/pair/relatives.csv` (11-15) does carry two rows, `v6.12` and `v6.16`, both `changed 1` | no 7.x variant exists |
| `pci_restore_rebar_state` | yes — `drivers/pci/pci.c:1832` | yes | yes (7 releases) | reachable only on a PCI state restore; untested in this guest |

So the driver family in *this* workload needs a fifth kind of check on top of
the four: the direct call site must be one the boot's own syscalls take. On
the loop path the function that satisfies that (`loop_add`) has no release
variant, and the one with a variant (`lo_ioctl`) is reached only through a
compat ioctl or a table entry.

Two ways forward, both cheap, and stated rather than chosen:

1. **Issue a 32-bit compat ioctl on the loop device inside each held window.**
   `lo_ioctl`'s `lo_compat_ioctl` caller exists precisely for that, so one
   `ioctl` from a 32-bit binary in the workload makes the published body
   reachable. This needs a 32-bit helper binary in the guest.
2. **Pick a driver holder outside the loop path** whose direct call the boot
   already makes — `pci_restore_rebar_state` is the one already verified
   against all four rules, so it is publish-and-witness, and its reachability
   is what an experiment decides.

Until either lands, the driver row of the four-family table reads: published
in both scopes, not entered, cause its call site.

### The fallback driver holder has a changing body after all

`pci_restore_rebar_state` was recorded as meeting all four rules; the release
that actually changes its emitted code is **v7.0.8** (and v7.1.3), while
v7.2-rc7 and v6.12 compile to the same code as the image:

| release | `code_changed` |
|---|---|
| v7.0.8 | `['pci_restore_rebar_state']` |
| v7.1.3 | `['pci_restore_rebar_state']` |
| v7.2-rc7 | `[]` |
| v6.12 | refused/none |

So a `pci_restore_rebar_state` pair exists and is one `versions.py` call away —
`--release v7.0.8` — with a direct call at `drivers/pci/pci.c:1832`, a
component row, and 0 undefined `.str`. Its only open question is whether the
guest reaches a PCI state restore, which is what a boot with it published would
answer. That makes the driver family's coverage a workload question with two
candidate holders rather than a blocker: `lo_ioctl` behind a 32-bit ioctl
(job 700), or this one behind a PCI restore.

The alternative driver pair is built and verified: `pair-four-rebar-20261113`
carries `pci_restore_rebar_state` at v7.0.8 in place of `lo_ioctl`, and all
eight packages resolve to an `image.tsv` with no missing file — the same
mechanical check the first four-family pair needed. It is a `pair.json` swap,
not a rebuild, so the driver family can be settled with whichever holder the
workload actually reaches.

### Two invocation bugs, both caught by reading the helper's own output

Job 700's driver result (0 of 4) was vacuous twice over, and both faults are
in the harness rather than in the driver:

1. **The ioctl number was wrong.** `0x4C0B` is not `LOOP_GET_STATUS64`
   (`0x4C05`) nor any loop command, so the driver answered `-ENOIOCTLCMD` and
   `lo_ioctl`'s switch was never entered.
2. **The helper was run through the shell.** The line was
   `$bb sh -c '/loop-ioctl32'`, and busybox `sh` read the ELF header as a
   script — the guest's own output says
   `/loop-ioctl32: line 1: syntax error: unexpected "("`, so the binary never
   executed at all.

Both are fixed: `LOOP_GET_STATUS`, invoked directly, and the helper exits with
the ioctl's own result so a wrong number cannot read as success. Jobs 700 and
701 both predate the fixes; `agent-four4-20261113` is the first run whose
driver figure means anything.

The lesson is the same one the project keeps re-learning: **a 0-of-N witness
result is evidence only once the thing that was supposed to execute is shown to
have run.** The three families' 12 of 16 in job 700 is unaffected, and it also
re-confirms that adding a fourth component does not disturb them.

## M10 status against the claim's clauses (2026-11-13)

| clause | evidence | state |
|---|---|---|
| one running kernel, two unmodified applications, own cgroup | two runs of this form: `agent-net7-20261113b` (three components, 18 phases) and `agent-loopadd5-boot-20261113` (job 714, four components, 16 phases); **714's own snapshots** show **both** applications unmodified and working under load — pid 89 and pid 90, both `busybox`, at both ends; left rounds 7 → **161,611** and right 7 → **161,383**, stream items 4 → **54,113** and 4 → **54,112**, over uptime 2.49 s → 654.25 s (`guest/both-{before,after}.snap.gz`) — both with both applications exiting 0 and the same processes throughout (18 of 18 and 16 of 16). The application is `busybox` by `/proc/<pid>/comm`, pid and start time unchanged, 151,944 progress rounds and 62,529 stream items in the earlier equivalent boot. The rows below cite whichever of the two measures their clause on the four-component pair | **done** |
| agent-written variants, file path, network path, scheduler — **and the driver** | `agent-variants/{alloc_pid,filemap_get_entry,inet_hash_connect,loop_add}.c`, one per component; all four are the components job 714 publishes and witnesses, and each is the whole function with a real branch. The pair's own family labels are `alloc_pid` → **scheduler**, `filemap_get_entry` → **file_systems**, `inet_hash_connect` → **network**, `loop_add` → **drivers**, so the four families the clause names are the four the pair carries | **done** |
| method bodies change | strict judge: 1 method body differs per variant, `only_tunables`/`removed_reachable_code`/`handwritten_wrappers`/`duplicated_objects` pass. Checked at the packaged-artifact level too: for **all four** components the pair's `release: "agent"` candidate differs from its baseline candidate (`functions.tsv`, and for `alloc_pid` also `entries.json`, `files.json`), so the four variants are four real agent packages and not one changed body plus three copies | done |
| **each variant admitted by the verifier** | job 714, from the loaders' own log: `inet_hash_connect` **verified** (`verified 1`, 526 B), `alloc_pid`, `filemap_get_entry` and `loop_add` **trusted** (`verified 0 trusted 1`); `pipeline_bugs 0` and `native 0` throughout, so no variant was refused and none stayed native. The same split job 695 showed for the network component. **Re-measured twice on a rebuilt pair**: job 1145 on the 1125 image read one verified / three trusted 4 of 4 phases per component ("The four-family pair re-run on the 1125 image"); job 1302 on the post-boot-fix 05:11 image (kernel `c6acd9425e`, source `b25c104fa1`) read **two verified / two trusted**, `filemap_get_entry` and `inet_hash_connect` verified, `alloc_pid` and `loop_add` trusted, `load_error 0` in all 16 phases ("The four-family pair on the post-boot-fix image"). **Job 1434 repeated it on the current image** (linked 2026-11-17 14:58, kernel `4e83a3af00`, source `cdb4fc0e5f`): the same two/two, from each phase's own `transaction.json`, and `judge.py` read `driver_path_reached` 4 of 4, `deferred_crossed_switch` 16 of 16, `shared_object_crosses` 16 of 16, `global_change` 0 of 16, `application_restart` 16 of 16 — 6 passed, 0 failed, 1 unknown (`cells_read_full_file`, no regression cells supplied by this pair) | **done, tier as measured** |
| published for its own scope, rest of kernel shared | job 714: `other_task_executions` is **0 in all 16 phases** — recorded per phase in `scoped.csv`, so nothing executed in the other cgroup — and `judge.py`'s `global_change` reads 0 of 18 on the three-component run, the same test under load | done |
| C1's **driver** component | `agent-loopadd5-boot-20261113` (job 714, the run after both harness faults; 713 has the same witnesses): `loop_add` is published in both scopes and **witnessed 4 of 4** — `stop T05`, `rip` inside the published program, in both cgroups and both rounds. It is reached on the image's own 64-bit path (`LOOP_CTL_ADD` → `loop_control_ioctl` → `loop_add`, a direct call) by an agent-written body the generic producer compiled with **no** release relative (`code_changed ['loop_add']`). `lo_ioctl` remains unreachable and its exclusion table still stands; the four components' `lo_*` family is served by `loop_add` | **done** |
| publish and roll back repeatedly under load | job 714 on the four-component pair: **16 of 16** transactions `linked_entries 1` and `restored_entries 1`, and the load is recorded in the same rows — both applications' round counters advance *during* each phase (14,048→14,050, 23,081→23,083, 31,838→31,839, …), so the publication happens while they are running. Under sustained load, job 695's 18 phases over three rounds do the same with both applications running, which is the sharper statement (2 rounds × 4 components × 2 sides here, 3 rounds × 3 components × 2 sides there) | **done** |
| shared objects and descriptors pass between the applications | job 714 on the **four-component** pair: `shared_object_crosses` **16 of 16**, each phase one descriptor across `SCM_RIGHTS` with the reader in the other cgroup. The 1-of-16 reading belongs to 713, whose phases stopped early in the harness, and is recorded with it | **done** |
| the network path runs in both scopes, witnessed | `agent-net7-20261113b`: the witness fired in **all 18 phases**, the 526-byte variant 3 of 3 on the left and the 522-byte image body 3 of 3 on the right | done |
| deferred work carried across switches | job 714 on the **four-component** pair: `deferred_inconsistency` **16 of 16** and `deferred_crossed_switch` **16 of 16** — queued before the switch, completed after, in the probe's own clock. Job 695's 18 of 18 over three rounds remains the under-load statement on the three-component pair | **done** |
| each scope's correctness (LTP, syscalls) | **on the four-component pair**: LTP (job 717, `linked 4` / `restored 4` per round) 2,996 rows with **0 outcome changes**, the 14 `failed` rows being one case (`fcntl18`) that fails on Native too. Selftests (job 728, same pair) 750 rows over three passes: **123 of 125 binaries hold the same outcome in every pass and both scopes**; the two that move (`ipc__msgque` baseline `skipped` → observed `failed` in the left scope in both passes, its right-scope rows `failed` throughout; `pidfd__pidfd_autoreap_test` baseline `failed` → observed `passed` in the left scope in both passes and in the right in the rolled-back one) move in both directions and not with the publication, and both were already unstable in the three-component run. Stated as stability for the remaining 123, **not** as zero selftest change. **Corpus scope**: the 214 LTP cases are file/descriptor families with no socket case, so `filemap_get_entry` is measured strongly, `alloc_pid` weakly, and `inet_hash_connect`/`loop_add` rest on the witness runs. Flat, uncomposed: 214 of 214, 0 differences (`ltp-20261113c`). **The two halves are on different images**: LTP 717 at 13:03 is the pre-15:13 build and selftests 728 at 15:59 the rebuilt one, so the row is not one boot's result for both corpora. | **done, two images** |
| composed performance against Native, paired | **The published arm of every composed-cost run before 2026-11-16 had no publication live** (`composed.py` staged no `image-link`: job 716, 758 and 1187 all log `/image-link: not found` and `publish 0.00 s`), so those ratios are two arms of the same image, not composition cost. The harness is fixed and seven live runs (jobs 1199–1215) now measure it; see "Composed cost" in the refresh section, which is the number to quote: with the preceding window's arm matched, **`read`, `write`, `pipe`, `socket`, `mmap` and `file-write` are within ±2.1 % of uncomposted in every run**, while `getpid`, `file-fault` and `kv` are too variable at these window lengths to be read as a ratio. **primary: job 716, a normal boot of the pre-15:13 artifact** (8 ABBA pairs): **8 of 10 modes** lie in the ratio band 0.9949–1.0019, and — a different set of nine — have `ratio_cv` ≤ 0.069, the ninth being `kv` at 1.0419; the two outside the band are `kv` and `file-fault` (0.9854, cv 1.235); **cross-check: job 758 on the current artifact with `rodata=off`** (12 pairs): 9 of 10 at 0.9941–1.0033 with `ratio_cv` ≤ **0.044** (there the two sets coincide — the nine in the band are the nine with the tightest spread), `file-fault` the only one above the bar in either run. The cross-check is a composed-vs-control contrast **for that condition**; it does not extrapolate to a normal protected boot, because a common boot parameter subtracts an additive effect and not a publication × write-protection interaction — including the three paths the variants change (`getpid`, `file-stat`/`file-write`, `socket`); `kv` 1.0419, the same shape 682 measured at 1.0502 on three families. `file-fault` has **no defensible number at any host condition**: 682 10.2638, 692 a 0.9957 median with `ratio_max` 22.2756, 716 a 0.9854 median with `ratio_max` 7.5645 — the same pathology in all three, named as unresolved with no ratio quoted | **done**

Two items to carry with the claim — the first is a measured limit rather than
an open question, the second is now closed — stated here rather than left in the
clause table's margins:

1. **Three of the four components publish at the trusted tier, and their cause
   is now recorded per component** (see "The tier column" below): `alloc_pid`
   `R6 invalid mem access 'trusted_ptr_or_null_'` (−13), `filemap_get_entry`
   `program of this type cannot use helper bpf_unspec#0` (−22; the printer
   names an unresolved helper `bpf_unspec#0`, but the `#0` is **not** proof of
   the `__SCT__` gap — a native sequence call is `src_reg 5, imm 0`, a valid
   record offset the same printer also renders `#0`, and `tools/aot/jit.py:131`
   only creates an undefined `__SCK__` companion rather than renaming
   `__SCT__`; naming this cause needs the submitted instruction's `src` and the
   native blob offset, which the records do not carry), `loop_add`
   `The function sprintf with variable args is unsupported.` (−13, from the BTF
   function-model check at `btf.c:8028-8033`: `sprintf`'s last argument has type
   0, i.e. a variadic signature, and the model rejects that shape); the fourth
   component, `inet_hash_connect`, is **verified** with error 0.

   So the three named causes are three located mechanisms rather than three
   labels: an unresolved helper id (`__SCT__` trampoline missing), a variadic
   signature the BTF model refuses, and a nullable-pointer dereference. So the three
   trusted verdicts have **three different causes**, and one of them is exactly
   the `__SCT__`/`__SCK__` gap: `__SCT__*` names are rewritten to an undefined
   `__SCK__*` key (`tools/aot/jit.py:132-134`), nothing defines the trampoline,
   and the call reaches the verifier with `insn->imm == 0` (`bpf_unspec#0`).
   A fourth distinct cause, the variadic `sprintf` ABI, is the class the shared
   compiler already tracks. Until those change, the paper states the tier
   column as measured.
2. **Both corpora run inside the scope, on the four-component pair.** The
   three-component measurements stand as recorded — 1,284 rows and 0 outcome
   changes for LTP (job 689), 245 identical and 5 differing for the selftests
   (job 683) — and job 717 re-measures LTP on the pair the claim uses, with
   `linked 4` per round and 2,996 rows of 0 outcome changes. The selftest
   re-run on the same pair is `scoped-kst-four2-20261113` (job 728), which
   **has landed**: `linked 4` / `restored 4` in its loader record and 750 rows
   in `scope-correctness.csv` (125 binaries × 3 passes × 2 scopes), with 123 of
   125 binaries holding the same outcome in every pass and both scopes. So
   **the item is closed for both corpora**: LTP 2,996 rows of 0 outcome changes
   (717) and the selftests 750 rows with the stability statement above (728),
   each on the four-component pair. The one caveat is the image: 717 booted the
   pre-15:13 build and 728 the rebuilt one, which is why the correctness row is
   marked "done, two images" rather than plain done.

### The 32-bit route is closed by the kernel's own configuration

After fixing the ioctl number and the invocation, the helper still could not
run, and the reason is not the helper:

```
$ grep CONFIG_IA32_EMULATION /workspaces/store/trees/edit-loop-native/kernel.config
# CONFIG_IA32_EMULATION is not set
```

The guest kernel has **no 32-bit ELF support**, so a 32-bit binary cannot be
`exec`'d at all — which is exactly why `busybox sh` fell back to reading it as a
script and reported `syntax error: unexpected "("`. Three facts stack up:

| fact | consequence |
|---|---|
| `lo_ioctl`'s only direct caller is `lo_compat_ioctl` | the 64-bit path arrives through the `.ioctl` table entry |
| the compat path needs a 32-bit caller | impossible: `CONFIG_IA32_EMULATION` is unset |
| `loop_add`, which *is* directly called on the boot's path | has no release variant among the 7.x tags (absent from `relatives-view-6-all/relatives.csv` (14 releases); the 21-release table carries `v6.12` and `v6.16`) |

So **`lo_ioctl` cannot be witnessed in this configuration**, and no amount of
helper fixing changes that. The driver family needs one of:

1. a holder with a direct call on a 64-bit path the boot takes (the search that
   produced `pci_restore_rebar_state`, whose reachability depends on a PCI
   restore);
2. a kernel with `CONFIG_IA32_EMULATION=y`, which is a configuration change and
   therefore the maintainer's decision, not a workstream's;
3. a driver family member outside the loop device and outside PCI.

This is worth recording precisely because the naive reading of jobs 700 and 701
— "the driver's body never executes" — would have been a statement about the
harness three times over before it became a statement about the configuration.

### The driver family's candidates, and why each is closed in this configuration

Chasing option 1 turned up a second configuration fact: **`CONFIG_PM is not
set`** (`kernel.config`), so `pci_restore_state` — the only direct caller of
`pci_restore_rebar_state` — is compiled out entirely (`#endif /* CONFIG_PM_SLEEP */`
around `pci-driver.c:583`). The rebar candidate therefore has no call site in
this kernel, whatever the workload does.

The whole driver set, checked one by one against how the boot could reach it:

| candidate | how the boot would reach it | blocked by |
|---|---|---|
| `lo_ioctl` | direct call, but only from `lo_compat_ioctl` | **`CONFIG_IA32_EMULATION` unset** — no 32-bit caller possible |
| `pci_restore_rebar_state` | direct call in `pci_restore_state` | **`CONFIG_PM` unset** — the function is compiled out |
| `loop_add` | direct call on the boot's path (`LOOP_CTL_GET_FREE` via `losetup`) | **no 7.x release variant** — absent from `relatives-view-6-all/relatives.csv` (14 releases; the 21-release table carries `v6.12` and `v6.16`) |
| `dev_attr_store` | sysfs attribute writes | a `.store` table entry, i.e. the indirect shape |
| `acpi_*`, `fwnode_*`, `device_set_of_node_from_dev` | firmware enumeration | runs at boot, before any publication exists |

So the driver family is not merely unwitnessed in this workload: **each
candidate is excluded by a kernel configuration choice or by its call kind**,
and the closest one to working (`loop_add`) has no body variant at all.

That is a concrete finding for the paper and a concrete request for the
maintainer, in that order: either the configuration gains
`CONFIG_IA32_EMULATION` (one symbol, and the 32-bit helper is already built and
proven to reach the loop driver), or the driver clause is stated with three
families and this table as its reason. Nothing here needs a new mechanism —
the 32-bit helper and the rebar pair are both ready and both blocked on a
configuration symbol.


### Three more driver candidates, and the same two walls

The remaining driver-family holders were checked the same way, and each hits
either "indirect call" or "no variant":

| candidate | call kind | variant |
|---|---|---|
| `virtqueue_kick_prepare_split` | `.kick_prepare` table entry (2 entries in `virtio_ring.c`) | exists |
| `dev_attr_store` | `.store` sysfs table entry | exists |
| `wait_for_xmitr` | **direct** from `serial8250_console_putchar` / `serial8250_console_wait_putchar` — the console putchar path, live on every print to this guest's serial console | **none** — absent from `relatives.csv` over the 14 releases it covers |
| `uart_get_baud_rate` | exported, called from `serial_core` | exists but on the termios path |

So the pattern is now unambiguous across all 26 driver-family holders: the ones
with a variant are reached through a function-pointer table, and the ones
called directly have no variant. `wait_for_xmitr` is the sharpest example —
the console putchar path is the *most* exercised driver code in the whole
guest, called on every line of serial output, and no release in the
comparison set changes it.

That is the finding to state: the driver family's gap in this configuration is
a coincidence of the release set and the call kinds, not a mechanism limit.

### When the final performance run can be taken

Two composition-cost runs exist: 682 (quiet host, 6 pairs, ratios 0.9965–1.0069
on eight of its ten modes) and 692 (8 ABBA pairs under load 9–12, cv 0.03–0.74).
The paper's final number needs the second at a quiet moment, and the condition
is measurable rather than a hope:

| check | quiet enough |
|---|---|
| `uptime` 1-minute load | **below about 2** |
| `pgrep -c qemu-system` | **0** before the run starts |

At 10:41 the host was at load 10.78 with **21 QEMU processes** from other
workstreams, so a submission then would reproduce 692's spread rather than 682's.
The run is therefore queued for a quiet window, not for the next free slot —
the tool now reports `ratio_cv` per mode, so the run itself will say whether
its window was quiet enough to quote.

## Job 702: the helper was invoked, and the kernel refused to exec it

`agent-four4-20261113` is the first four-family run with **both** harness
faults fixed (the ioctl number and the invocation), so its driver figure is
the first that measures the configuration rather than the harness.

| evidence | value |
|---|---|
| `loop32_ran` (probe's own record) | **16 of 16** — the helper was invoked |
| its output | `/loop-ioctl32: line 1: syntax error: unexpected "("` |
| `driver_path_reached` | **fail**, 0 of 16 |
| `witnessed_c3` (`lo_ioctl`) | 0 of 4 |
| `witnessed_c0/c1/c2` | **4 of 4 each** |
| `application_restart` / `global_change` | 16 of 16 / 0 of 16 |
| `deferred_inconsistency` / `deferred_crossed_switch` / `shared_object_crosses` | 16 of 16 each |

So the helper **ran**, and a 32-bit ELF still reached the shell's script
parser rather than the loader — which is `CONFIG_IA32_EMULATION` unset,
observed from inside the guest instead of inferred from the configuration
file. Three independent facts now agree: the config line, the shell's error,
and `driver_path_reached`.

**This is the driver clause's answer for this configuration**: `lo_ioctl` is
published in both scopes and cannot be entered, because its only direct caller
is on a 32-bit path the kernel cannot execute. Every other driver candidate is
excluded for a reason recorded above (a function-pointer table, `CONFIG_PM`
unset, or no release variant).

The four-family boot itself is sound: the three families that can execute do
so 4 of 4 each with a fourth component present, and every run-level criterion
passes on the same 16 phases.

### KOPS's third route: the producer needed no historical relative

KOPS (2026-11-13) observed that `loop_add`'s absence from `relatives.csv` is a
**variant-producer** limitation rather than a reachability one, since
`loop_add` is directly called and reachable in this configuration. That was
right, and the existing generic producer already handles it: `versions.py
--agent-source` with a real body reports

```
"functions": ["loop_add"], "spliced": ["loop_add"],
"source_changed": ["loop_add"], "code_changed": ["loop_add"]
```

with the two packaged objects differing (`75afcd44da0e` in baseline against
`724d34acad16` in candidate). So no release relative is needed, and no
substitute body was written — `agent-variants/loop_add.c` is the whole
function with a real branch:

```c
	.max_hw_sectors = i >= 0 ? 2560u : 640u,     /* derived, not fixed */
	...
	if (i >= 0)
		timer_setup(&lo->timer, NULL, 0);        /* explicit: no idle timer */
	else
		timer_setup(&lo->timer, loop_free_idle_workers_timer, TIMER_DEFERRABLE);
```

Two behaviours change and both are observable: an explicitly requested device
arms no idle-worker reclaimer and reserves a quarter of the transfer cap, while
an automatically allocated one keeps the historical behaviour.

The path into it is 64-bit throughout — `LOOP_CTL_GET_FREE` (`0x4C82`) on
`/dev/loop-control` → `loop_control_ioctl` → `loop_control_get_free` →
`loop_add` — so it needs no `CONFIG_IA32_EMULATION`. `loop_ctl64.S` is the
helper, a 64-bit static binary with no libc, and it returns 0 on this host
(a free index) against a real `/dev/loop-control`.

`agent-loopadd-boot-20261113` is the boot that carries it, with the other
three families unchanged, so the driver clause's answer will come from a
published-body witness in both cgroups rather than from an exec success.

### The helper reached the driver, and `loop_add` was still not entered

`agent-loopadd-boot-20261113` (job 705) fired the three families and not the
driver: `left-c3`/`right-c3` `hardware_hit False` at 4096 B in both rounds,
while the loader log records `linked 1` and `restored 1` in both c3 phases, so
`loop_add` **was** published and merely not called. The helper's output was
empty, which said nothing about why.

`agent-loopadd2-boot-20261113` (job 708) made the helper report its own stage,
and the answer is exact — identical in every phase:

```
loop-ctl free index 1
rc=0
```

So the helper opened `/dev/loop-control`, the ioctl succeeded, and the driver
replied. The ioctl was `LOOP_CTL_GET_FREE`, and `loop_control_get_free()`
(`drivers/block/loop.c:2191`) walks the idr and returns the first `Lo_unbound`
device — it calls `loop_add(-1)` only when none is free. The image creates
`CONFIG_BLK_DEV_LOOP_MIN_COUNT=8` devices at boot, so the pool is never
exhausted and `loop_add` is never called. The witness was correct to stay
silent; the **ioctl was wrong for the purpose**, not the helper and not the
publication.

`LOOP_CTL_ADD` (`0x4C80`) is the command that calls `loop_add(parm)`
unconditionally (`loop.c:2222`). The helper now requests index 32, past the
boot pool, so a device is really allocated — and because the variant gives an
explicit index different behaviour (no idle-worker timer, a quarter of the
transfer cap), the call exercises the changed branch rather than the unchanged
one. Proved on this host: `loop-ctl added index 32`, rc 0.

`agent-loopadd3-boot-20261113` is the boot that carries it.

This is the fifth form of the same lesson, now on the ioctl rather than the
call kind: **a witness firing needs the executed path to include the published
function, not merely a syscall that names the same driver.** The probe's own
output is what distinguishes "the path was taken" from "a nearby path was
taken" — an exit status of 0 alone would have read as success here.

### How a configuration change is recorded, if one is ever made

KOPS (2026-11-13) settled the form for `CONFIG_IA32_EMULATION`, and it applies
to every future configuration change in this experiment:

- The change is a **SERIAL evolution**, not a patch-level one: it invalidates
  comparisons inside the same cohort, so it is made once and absorbed by
  everything after it.
- The image is **rebuilt in place** — one image, one base, no second one kept
  beside the old.
- The new **configuration identity is reported separately**: the run's
  configuration symbol set and the counts measured under it stand on their own,
  and are never averaged with the old ones.
- The **old raw measurements are kept**, unchanged, as the previous
  configuration's numbers.

The current measured claim needs none of this — `loop_add` is reached on the
64-bit path — so everything in this document at present is one configuration,
and the three-family table is a single cohort.

## The four-family boot: all four families witnessed in both scopes (job 713)

`agent-loopadd4-boot-20261113` is the run that closes the driver clause, and
it does so on KOPS's terms — a **published-body witness in both cgroups during
the held window**, not an exit status.

```
left-c0-0  True 4096     right-c0-0 True 4096
left-c1-0  True 4096     right-c1-0 True 4096
left-c2-0  True  526     right-c2-0 True  522
left-c3-0  True 4096     right-c3-0 True 4096
left-c0-1  True 4096     right-c0-1 True 4096
left-c1-1  True 4096     right-c1-1 True 4096
left-c2-1  True  526     right-c2-1 True  522
left-c3-1  True 4096     right-c3-1 True 4096
```

Sixteen of sixteen, and the strict judge agrees on the parts that survived
the phase's own early exit:

| criterion | result |
|---|---|
| `witnessed_c0` `alloc_pid` | **4 of 4** |
| `witnessed_c1` `filemap_get_entry` | **4 of 4** |
| `witnessed_c2` `inet_hash_connect` | **4 of 4** |
| `witnessed_c3` `loop_add` | **4 of 4** |
| `application_restart` | pass 16 of 16 |
| `global_change` | pass, 0 of 16 executed in the other cgroup |
| `deferred_inconsistency` | pass 16 of 16 |
| `deferred_crossed_switch` | pass 16 of 16 |

The witness detail for the driver is the strict one: `stop T05` (the hardware
breakpoint) with `rip` **inside** the published program's range, in both scopes
and both rounds.

The address alone does not name the function — every component's JIT base is
the same `0xffffffffa0400000` in this boot, because each publication replaces
the previous one at the same slot. What names it is the loader log's own `jit`
row, which the witness consumed:

```
left-c3-0  jit  loop_add     50  ffffffffa0400000  4096  btf_function  0
left-c0-0  jit  alloc_pid     6  ffffffffa0400000  4096  btf_function  0
```

So c3 armed for program 50 (`loop_add`) and c0 for program 6 (`alloc_pid`), at
the same base. The function identity is the log entry, and the breakpoint
firing at that address is what shows that program executed.

**What this establishes, stated exactly** (KOPS, 2026-11-13): *body selection
and scope* — each cgroup executed its own variant of `loop_add`, entered at the
address the loader published for it, while the rest of the kernel stayed
shared. It does **not** by itself establish that a device was created or that
the device's state changed, and the run should not be read that way. The probe's
own answer in that interval was `ioctl errno 17` (`-EEXIST`), which says the
allocation was refused for an index an earlier phase had already created — a
state answer, not an execution one. Execution evidence is the breakpoint and
`rip`; successful creation is a separate, weaker claim that this run does not
make, and the run that gives each phase its own index
(`agent-loopadd5-boot-20261113`) is the one that answers it.

### What the ordering defect was, and why the three families had hidden it

Two separate faults, both in the harness rather than the mechanism:

1. **The probe ran after the breakpoint was disarmed.** `live.py` calls
   `observer.end()` on `COMPOSE_WITNESS_DONE`, and `w.sh` invoked the helper
   after the witness loop. The three other families never showed this because
   their bodies are entered by the application's own steady-state load, which
   runs while armed; the driver component has no such load, so its *only* call
   must be made by the probe, inside the armed interval. 710 returned `ioctl
   errno 17` — a real execution — with `stop T02` at the window end. Moving the
   call between the settle and `DONE` made it fire.
2. **`set -eu` ended the phase inside the witness loop.** The `read` of the
   observer's reply fails at EOF once it closes, and the `[ ]` test then
   returned non-zero, exiting `w.sh` before `block`, `pass`, `split` and the
   hold. Fourteen of 713's sixteen phases stopped there, which is why
   `shared_object_crosses` read 1 of 16 and `driver_path_reached` read the last
   call's text. Fixed before 714: reads default to `none`, the GO test
   `continue`s, and the probe call is made only for the driver's own row (a
   second call would be answered `-EEXIST` and overwrite the allocating one).

The lesson, in its sixth form: **a criterion can read a harness exit and look
like a composition failure.** Both `fail` rows in 713 were the early exit, and
the run's own witness rows — written before any of it — say the composition
worked.

### The corrected four-family run (job 714), and the separate device claim

`agent-loopadd5-boot-20261113` (job 714) is the run after both harness faults,
and it passes every criterion:

| criterion | result |
|---|---|
| `application_restart` | pass 16 of 16 |
| `global_change` | pass, 0 of 16 executed in the other cgroup |
| `witnessed_execution` | 16 of 16 phases ran a published body under their own composition |
| `witnessed_c0` `alloc_pid` | **4 of 4** |
| `witnessed_c1` `filemap_get_entry` | **4 of 4** |
| `witnessed_c2` `inet_hash_connect` | **4 of 4** |
| `witnessed_c3` `loop_add` | **4 of 4** |
| `deferred_inconsistency` | pass 16 of 16 |
| `shared_object_crosses` | pass 16 of 16 |
| `deferred_crossed_switch` | pass 16 of 16 |
| `driver_path_reached` | pass 4 of 4 |

Its sixteen witnesses all fired on `stop T05` with `rip` inside the published
program.

**The device-creation claim, separately** (KOPS, 2026-11-13): each phase now
asks for its own index, so the allocating answer is the one recorded —
`added index 70`, `71`, `78`, `79`, all `rc=0`. That is a second, distinct
fact from the witness: the first says the variant's body was selected and ran
in its own scope, the second says a device was really created by it. 713
established the first and, by answering `-EEXIST`, did not establish the
second; 714 establishes both.

`driver_path_reached`'s denominator was the whole run, so the twelve phases
that carry no call (the probe runs only for the driver's row) read as failures:
4 of 16 with every one of the four served. It now counts the phases that
produced an answer. 713 still reads 1 of 16 under the same code, so its own
early exit is still visible.

### The composition cost with all four components (job 716)

682's 0.9965–1.0069 (its eight non-`file-fault`, non-`kv` workloads) was
measured on the three-family pair, before the driver component existed. `composed-perf-20261113c` (job 716) is the same balanced
ABBA measurement on `pair-four-loopadd-20261113`, so the paper's composition
cost is measured on the pair the composition claim actually uses.

It was submitted with load average 5.71 and three `qemu-system` processes from
other workstreams, which is inside neither of the conditions recorded for a definitive
number (below ~2 and zero). It is therefore read by its own `ratio_cv`: a mode
whose spread exceeds 0.10 prints that its median is not resolvable at that
spread, and 682 stays the quiet-host measurement for the three families until a
quiet window gives the four-component number the same way.

### The four-component composition cost, measured (job 716)

`composed-perf-20261113c`, eight balanced ABBA pairs on
`pair-four-loopadd-20261113` — the pair the composition claim uses, with all
four agent-written components published. `ratio` is published/control, so 1.0
means the composition costs nothing measurable:

| workload | control ns | published ns | ratio | min | max | `ratio_cv` |
|---|---|---|---|---|---|---|
| getpid | 82.6 | 82.4 | **0.9969** | 0.8087 | 1.0025 | 0.069 |
| read | 2650.6 | 2647.4 | **0.9981** | 0.9638 | 1.0008 | 0.013 |
| write | 108.3 | 108.1 | **0.9988** | 0.9945 | 1.0075 | 0.005 |
| pipe | 369.0 | 368.3 | **0.9996** | 0.9939 | 1.0067 | 0.005 |
| socket | 768.2 | 769.5 | **0.9999** | 0.8462 | 1.0096 | 0.056 |
| mmap | 200251.3 | 199723.8 | **0.9949** | 0.9861 | 1.0085 | 0.008 |
| file-write | 193.4 | 193.3 | **0.9959** | 0.9906 | 1.0145 | 0.008 |
| file-stat | 348.2 | 349.2 | **1.0019** | 0.9892 | 1.0050 | 0.005 |
| file-fault | 1264.1 | 1331.6 | 0.9854 | 0.8810 | 7.5645 | **1.235** |
| kv | 9414.5 | 9542.1 | 1.0419 | 0.9372 | 1.1193 | 0.060 |

Eight of the ten modes sit inside 0.9949–1.0019 with a spread of 0.069 or
less, and they include the three paths the variants actually change:
`getpid` (the scheduler's `alloc_pid`), `file-stat`/`file-write` (the file
system's `filemap_get_entry`), and `socket` (the network's
`inet_hash_connect`). `kv`, the request-rate workload, is 1.0419 — the same
shape 682 measured on three families at 1.0502, so adding the fourth component
did not move it.

`file-fault` is reported as **not resolvable**: `ratio_cv` 1.235 with
`ratio_min 0.881` and `ratio_max 7.5645` — one pair measured 7.56× against the
other seven, a single outlier rather than a broad distribution. Its median
(0.9854) is not a number this run can defend.

**682 does not settle this workload either.** Its own figure for `file-fault`
is **10.2638**, worse than 716's, and its 0.9965–1.0069 range covers the other
eight workloads, not this one:

| 682 (quiet host, three components) | ratio |
|---|---|
| read, write, pipe, socket, mmap, file-write | 0.9965 – 0.9998 |
| file-stat | 1.0069 |
| getpid | 1.0011 |
| **file-fault** | **10.2638** |
| kv | 1.0502 |

So `file-fault` is the one workload here with no defensible number at any host
condition measured: 682 has it at 10.2638, 692 at a 0.9957 median whose
`ratio_max` is **22.2756**, and 716 at a 0.9854 median whose `ratio_max` is
7.5645. Every one of the three is the same pathology — a median near 1 with one
pair far above it. It is page-fault cost over a short window and
behaves this way in every run, which points at the measurement rather than at
the composition. No ratio is quoted for it.

**Window quality, stated as the run's own.** Submitted at load average 5.71
with three `qemu-system` processes from other workstreams, which is inside neither
recorded condition (below ~2, zero). The `ratio_cv` column is what makes the
numbers usable anyway: a mode whose spread exceeds 0.10 prints that its median
is not resolvable, and nine of ten modes came in far below it. The one mode
that did not is named instead of being quoted.

### What remains, and what it blocks

All twelve of the claim's clauses now have a measured result on the
four-component pair: scope correctness has its LTP half from job 717 and its
selftest half from job 728. Two things beyond the clauses are still open, and
neither is a composition failure:

1. **`cells_read_full_file` cannot be evaluated here** — `unknown`, not `fail`.
   It reads `measure3.py`'s per-file cells CSV (`arm` ∈
   `stock`/`generic`/`specialized`, one scope named `selected`), which is a
   **per-file-selection** measurement: that harness publishes a different
   publication from the one this experiment composes. The `__SCT__*` lowering
   gap (`tools/aot/jit.py:132-134`) was previously named as its cause and is
   **not** — the two are unrelated (corrected 2026-11-13 after reading
   `measure3.py`'s arms and scope). The criterion is the dropped-branch check
   for a per-file arm, so it is not a statement about the four components, all
   of which are witnessed.
   It does evaluate on the per-file experiment's existing run: given
   `uc1-specialized/codegen/e2-whole-chain/perfile.csv` it returns `fail`, 6 of
   36 selected-arm cells short, and that file's own analysis explains the
   zero-byte read at source level (`shmem_file_read_iter` on a foreign inode).
2. **The tier column** is 1 verified and 3 trusted of four, measured from the
   loaders' own logs. The clause's substance — every variant admitted, none
   refused, none left native — holds as measured (`pipeline_bugs 0`,
   `native 0`).
   The **cause** of the three trusted verdicts is now established, from the
   export's own per-function record (`objects/manifest.json`, the
   `verifier_rejection` field `tools/aot/export.py:204-207` writes for trusted
   rows — 26,157 such rows exist in the batches, so the field is present and
   populated, and it was my earlier key that was wrong):

   **What the refusals' instruction counts mean — and a correction.** The
   rejection text reports `processed 4 insns` for `alloc_pid`, 10 for
   `filemap_get_entry`, 41 for `loop_add`. I first read those as the length of a
   smaller submission, since `alloc_pid`'s prepared object disassembles to 307
   instructions. That was wrong: `verifier.c:24651` prints
   `env->insn_processed`, the count of instructions the analysis **visited**, so
   a 307-instruction program can fail after four visited instructions. The
   submitted length is `insn_cnt` on `BPF_PROG_LOAD` (the ELF program's span),
   which these records do not carry; the "much smaller program" conclusion is
   withdrawn until it is measured. The `trusted kernel tier: … no entry
   binding` / `safety proof skipped` line is the fallback path's own message,
   not proof the normal check ran on a stub.
Their verifier logs say so in words:

```
trusted kernel tier: no resident native target; no entry binding
trusted kernel tier: safety proof skipped
```

So the tier column records the verdict on a **submission with no entry binding**,
where the safety proof never ran, rather than a refusal of the component's own
lowered code. That is consistent with the tier being the loader's fallback path,
and it is a different statement from "the verifier examined this body and
rejected it". Both readings agree that none of the three was proved; they differ
on what was examined, and the counts say it was a 4-, 10- or 41-instruction
program.

**A verifier change that targets exactly these refusals is in the tree and not
yet measured.** Kernel `6d231fed42` ("a component's full-word load and
kernel-address immediate are addresses") supplies two generic relaxations:
a full-word read out of a component's own object memory now marks the result an
address (511 census entries dereference such a word), and a lowered function
naming a kernel global by link-time address arrives as an address (315 entries).
The first is the shape of the `pointer_provenance` class generally, which is
the largest in this image at 13,951 of 26,157. It does **not** obviously cover
`alloc_pid`, though: `trusted_ptr_or_null_` is a **register type**
(`PTR_TO_BTF_ID_OR_NULL`), and the canonical case is upstream's own
`raw_tp_null_fail.c`, whose two programs are annotated `R1 invalid mem access
'trusted_ptr_or_null_'` — a null-able BTF pointer dereferenced without a null
test. The relaxation sets `address_word` on a **scalar** register
(`verifier.c:9486`), so it applies to a different shape than a nullable
pointer's type. Whether it reaches this refusal is therefore open; only a re-run
on `6d231fed42` answers it. VERIFIED's job 757 measures the affected field group on that
kernel and is **queued, not finished**. So the tier column below is measured on
the kernel before those relaxations, and a re-run on `6d231fed42` could move
some of the three trusted verdicts to verified. The column is stated as
measured; it is not a claim about the current kernel.

**The numbers to use are the run's own**, from each phase's
   `*.transaction.json.gz` in job 714, because those are the loads the claim is
   about. They supersede the export batch's manifest rows, which I first quoted
   here and which named the wrong fourth function (`change_page_attr_set_clr` is
   the *panic's* function, not one of the four components):

   | component | tier | `verified_error` | rejection (first line) |
   |---|---|---|---|
   | `alloc_pid` | trusted | −13 | `R6 invalid mem access 'trusted_ptr_or_null_'` |
   | `filemap_get_entry` | trusted | −22 | `program of this type cannot use helper bpf_unspec#0` |
   | `loop_add` | trusted | −13 | `The function sprintf with variable args is unsupported.` |
   | `inet_hash_connect` | **verified** | 0 | — |

   So the four split three trusted and one verified, and the three refusals are
   **three different causes**, not one: a pointer-provenance complaint, the
   `bpf_unspec#0` helper gap, and the variadic-`sprintf` ABI. That matters
   because it reverses what I wrote above from the export manifest — there, the
   three all showed `R6 invalid mem access 'scalar'` with class
   `pointer_provenance`, which is the text for a *different* load of the same
   functions. The runtime record is the one that describes this claim. `verified_error` is `-EACCES` for all four, i.e. the
   verifier's own error, not a load or JIT failure. The `class` column is
   reproducible from the recorded text with the repository's own classifier
   (`tools/eval/whole_image/verifier_diagnostics.py`):
   `classify("R6 invalid mem access 'scalar'")` returns `pointer_provenance`
   and `classify("invalid access to memory, mem_size=8 off=8 size=8")` returns
   `memory_bounds`, so the column is checkable from the manifest alone.

   **These refusals are the common case for this image, not something the
   variants brought in.** Counting the same `verifier_rejection.class` field
   over every trusted row in the batches gives 26,157 refusals, distributed
   `pointer_provenance` 13,951, `memory_bounds` 2,093, `offset_bounds` 1,692,
   `verifier_limit` 1,572, `memory_write_authority` 1,522, `loop_bound` 1,507,
   `other` 1,208, `call_structure` 1,027. So the three components' class is the
   largest in the image and the fourth's is the second largest; a component
   landing in either says nothing about the variant body that a base-kernel
   function does not already say. What the tier column measures is therefore the
   **verifier's current reach over this image**, not the quality of the four
   variants.

   Two things this paragraph previously said are now superseded, and the record
   of them is kept so the change is visible. It first attributed the three
   trusted verdicts to the `__SCT__` gap — that is a different, separately real
   gap (`tools/aot/jit.py:132-134`), and none of job 714's four loader logs
   contains a `__SCT__` line or a BTF complaint, each reporting
   `pipeline_bugs 0` with a clean `loaded … trusted|verified`, `linked 1`,
   `restored 1`. It then said the cause "is not in the package this run
   staged" — that was my own wrong key: the export writes the record as
   `verifier_rejection` on every trusted row (`tools/aot/export.py:204-207`),
   26,157 of them exist in the batches, and the four components' entries are
   quoted in the table above.

### Two more clause rows, recomputed from their files

**"publish and roll back repeatedly" — 16 transaction records, all one entry.**
`guest/*.transaction.json.gz` is 16 files, one per phase, and every one has
`linked_entries 1` and `restored_entries 1`:

```
transactions: 16
 linked 1 restored 1 : 16
```

**"shared objects and descriptors pass between the applications" — recomputed the
way `judge.py` does it.** The criterion reads five `scoped.csv` columns
(`shared_object_child_joined`, `_descriptor_received`, `_read_across_cgroups`,
`_receiver_status`); applying the same test as `judge.py:316-323` to job 714's
own `scoped.csv` gives 16 rows of 16 with `child_joined`/`descriptor_received`/
`read_across_cgroups` all `True` and `receiver_status '0'`, so **16 of 16**. The
phrase "SCM_RIGHTS" in the criterion's own message does not appear as a string
in the files — the evidence is the four boolean/status columns, not a literal.

**The witness records are 16 entries over 16 phases**, each `at_armed_address
True`, and they carry **five distinct addresses**:

```
0xffffffffa0400000   12 phases
0xffffffffa0000190    1
0xffffffffa00001bc    1
0xffffffffa000018c    1
0xffffffffa0000188    1
```

So the per-component part of the claim rests on the four distinct single-phase
addresses, with the twelve remaining phases sharing the batch address — worth
saying because a reader could otherwise assume sixteen distinct bodies.

**The network row checks the same way.** `agent-net7-20261113b`'s
`witness.json` holds **18 entries over 18 phases**, every one `at_armed_address
True`, with five distinct addresses (twelve phases at `0xffffffffa0400000`,
then `a00001b0` x2, `a00001a0` x2, `a0000190` x1). And the body sizes the clause
cites are in that run's serial as
`COMPOSE_WITNESS_BEGIN 1 left-c2-0 34 ffffffffa00001b0 **526** btf_function 467`
and `… right-c2-0 41 ffffffffa0000190 **522** btf_function 20654` — the 526-byte
left variant and 522-byte right image body, at the two addresses the witness
file names.

### The claims-row pin, and why it was advanced

`docs/paper/claims.csv` records each candidate claim's exact committed evidence
by pinning a commit beside the path, and the paper's figure generator emits that
pin as a source comment (`docs/paper/generate.py:66`), so the pin is what a
reader follows to check a number. M10's pin was
`6f441fd49b`, **122 commits behind** HEAD with 81 of those touching this
analysis, so it named a version written before every correction recorded above.
It now points at the commit whose content the row describes, and the check that
matters is mechanical: `git cat-file -e <pin>:<path>` resolves, and the pinned
blob contains the tier record, the barrier withdrawal and the perf clause.

Worth stating because it is a property of the ledger rather than of this claim:
of the 61 rows, **36 pin a blob that still equals the current file and 25 pin
one that has since been edited**. That is expected for a living document, and it
means a reader who checks a row against the tip sees different text from the
pinned evidence — the pin, not the tip, is what the row asserts.

### The driver witnesses, read from their files

Job 714's driver evidence is four files, `guest/state-loop64-{left,right}-c3-{0,1}.gz`,
each holding the loop-control result for its phase:

```
state-loop64-left-c3-0.gz         loop-ctl added index 70
state-loop64-left-c3-1.gz         loop-ctl added index 78
state-loop64-right-c3-0.gz        loop-ctl added index 71
state-loop64-right-c3-1.gz        loop-ctl added index 79
```

which is the `added index 70/71/78/79` the clause table cites — four phases,
both scopes, each having carried a loop-control ioctl the driver served.

### Where the four-component counts actually live

The loader's own record is `guest/published-0.loader.log.gz` inside the run
directory, and its counters are **tab-separated**, so a space-matching grep
finds nothing and the serial transcript does not carry them at all. For job 728
that file reads

```
linked 4
restored 4
functions	verified	1	trusted	3	native	0	pipeline_bugs	0
```

which is the four-component publication the claim rests on, quoted from the file
rather than from a summary. The LTP run (job 717) checks the same way, and all
three of its passes agree:

```
published-0.loader.log.gz    linked 4  restored 4
published-1.loader.log.gz    linked 4  restored 4
published-2.loader.log.gz    linked 4  restored 4
```

each with `functions verified 1 trusted 3 native 0 pipeline_bugs 0`. So the
"three passes, four components" statement is read from the three loader records
themselves rather than from the run's summary.

### The correctness clause had been measured on three components, not four

The gap, found by reading the runs' own staging rather than their summaries:
`scoped-cases-20261113b` and `scoped-kst-20261113` staged three component
directories (`changed/{0,1,2}` and `image/{0,1,2}`, with the LTP record's own
`linked 3, restored 3`), so their "flat" correctness result covers the three
families and predates the driver component. The composition claim now uses four
components, so the clause must be measured on the same pair.

Both corpora are re-run on `pair-four-loopadd-20261113`, with the same
binaries rather than rebuilt ones — `scoped_cases.py --cases` takes the
`ltp/<name>` layout and reads exactly the binaries that produced the earlier
result:

- `scoped-cases-four-20261113` (job 717): 214 LTP cases, three passes
  (nothing published, published, rolled back), both cgroups.
- `scoped-kst-four2-20261113` (job 728): 125 syscall selftest binaries, three
  passes, both cgroups.

The staging directories of the earlier runs still hold the binaries (292 MB of
LTP, 125 selftests), which is why nothing is rebuilt and the comparison is
against the same cases.

## Scope correctness on the four-component pair (job 717)

`scoped-cases-four-20261113`: the same 214 LTP binaries, three publication
rounds, both cgroups, on `pair-four-loopadd-20261113`. The boot's own records
say four components were published — `linked 4`, `restored 4` in each of the
three rounds — against the three-component runs' `linked 3`.

| | value |
|---|---|
| comparison rows | **2,996** (214 cases × 7 passes × 2 scopes) |
| outcome changed against the case's own baseline | **0** |
| outcomes | 2,772 passed, 210 silent, 14 failed |
| publication | `linked 4`, `restored 4` in all three rounds |

The 14 `failed` rows are **one case**: `fcntl18`, 2 rows per pass × 7 passes,
7 in `left` and 7 in `right` — failing in every pass, before the publication,
during each of the three, and after each rollback, identically in both scopes.
The same case fails on Native (`ltp-20261113c`: `native_rc 5`, `aot_rc 5`,
six lines each, `same True`), and the four-component run's own output says the
same two lines in both scopes, differing only by pid:

```
TBROK : tst_sig.c:232: unexpected signal SIGSEGV(11) received (pid = 20584)
TFAIL : fcntl18.c:139: child returned bad exit status
```

so it is a property of the case on this image. No other case changes outcome
anywhere.

The seven passes are `plain`, then `published-0`/`rolledback-0`,
`published-1`/`rolledback-1`, `published-2`/`rolledback-2`, so each
publication has a baseline before it and a pass after its rollback, and every
pass is compared with the case's own baseline in the same boot rather than
with the other scope.

### The `cases-differences.csv` rows are a random tmpdir name

`cases-differences.csv` holds seven rows, all `mkdir09`, all with
`left_rc 0`, `right_rc 0`, `left_outcome passed`, `right_outcome passed` and
empty `only_left`/`only_right` — which reads as a mysterious difference. It is
not a behavioural one: the case creates a random temporary directory, and the
two scopes print different names.

```
- TINFO: Using /tmp/LTP_mkdabaF2Z as tmpdir (tmpfs filesystem)
+ TINFO: Using /tmp/LTP_mkdSvcF7a as tmpdir (tmpfs filesystem)
```

Two things differ, and the full text says which (KOPS, 2026-11-13: do not
infer matching outcomes from truncated text, compare the full output):

1. the tmpdir name, as above;
2. the **order of the three `TPASS` lines**. `mkdir09` is threaded, so the
   sub-test numbers complete in a different sequence:

```
left :  [0] create dirs that already exist, [3] …, [5] create/remove dirs
right:  [0] create dirs that already exist, [5] …, [3] …
```

`verdicts()` masks the tmpdir, pointers and per-run counters, then returns the
verdict lines **in file order**, and the comparison is `left != right` on that
list. The *sets* are equal, which is why `only_left` and `only_right` — the
sorted set difference — print empty; the *order* differs, which is why the row
exists at all. So nothing was truncated: the empty columns are a set
difference, and the row is an ordering artifact of a threaded test, not a
behavioural difference.

The authoritative comparison remains `scope-correctness.csv`, which classifies
each case's own outcome rather than comparing text: 2,996 of 2,996 unchanged.
The seven `mkdir09` rows are kept as separate evidence, alongside the
`fcntl18` baseline failure on Native.

### What the 214 LTP cases cover, and what they do not

By syscall family the subset is 32 `fcntl`, 15 `pipe`, 15 `open`, 14 `rename`,
9 `mknod`, 8 `sendfile`, 8 `creat`, 7 `utime`, 7 `dup`, 7 `chmod`, 6 `writev`,
6 `write`, 5 `unlink`, 5 `mkdir` and smaller tails — overwhelmingly the file
and descriptor paths. Against the four components:

| component | covered by the 214 cases |
|---|---|
| `filemap_get_entry` | **strongly** — open, creat, rename, sendfile, mknod, unlink, mkdir all reach it |
| `alloc_pid` | weakly — every case forks, but no case is about process identity |
| `inet_hash_connect` | **not at all** — the subset holds no `socket`, `connect`, `bind`, `sendto`, `listen` or `recvfrom` case |
| `loop_add` | **not at all** — no case touches the loop driver |

This is the honest scope of the "0 outcome changes" result: it says the
four-component publication does not disturb the file and descriptor paths, and
it says nothing about the network or driver paths. Those components' in-scope
evidence is the witness runs — `inet_hash_connect` in job 695 (18 of 18) and
job 714 (4 of 4), `loop_add` in job 714 (4 of 4) — where the claim is that the
variant's own body executed in its own scope, not that a call-heavy workload
was flat. A socket-heavy LTP selection is the obvious next measurement and is
not claimed here.

### Adding the fourth component changed no LTP outcome

The two runs differ in pass count (three against seven), so their totals are
not comparable as written — but per pass they are identical:

| | three components (job 689) | four components (job 717) |
|---|---|---|
| passes | 3 | 7 |
| rows | 1,284 | 2,996 |
| outcome changed | 0 | 0 |
| passed per pass | 396.0 | 396.0 |
| silent per pass | 30.0 | 30.0 |
| failed per pass | 2.0 | 2.0 |

396 passed, 30 silent and 2 failed — the two `fcntl18` rows — in every pass of
both runs. The silent set is also **the same 15 cases** in both runs, compared
by name: no case became silent, and none stopped being silent, when the fourth
component was added. Adding `loop_add` to the published set moved no case's
outcome, in either scope, before a publication, during any of them, or after a
rollback.
That is the composition claim's strongest available statement in this corpus:
the fourth component is not merely tolerated, it is invisible to the 214 cases.

### The selftest re-run: five passes cut to the three KOPS requires

`scoped-kst-four-20261113` (job 718) ran `--rounds 2`, which is five passes
(`plain`, then two publications each with a rollback). Under load average 36–42
its guest advanced at roughly 0.05–0.23 of a core and reached only 18:56 of CPU
in 65 minutes, so it was cancelled and re-run as
`scoped-kst-four2-20261113` (job 728) with `--rounds 1` — `plain`,
`published-0`, `rolledback-0`, which is exactly the structure KOPS asked for: a
baseline before the publication and a pass after its rollback.

The extra two passes would have added a second independent publication at 40 %
more guest time and no additional claim: the question is whether a publication
changes any binary's behaviour relative to its own baseline, and one round
answers it. The cancellation is recorded here rather than hidden; 718 produced
no result.

### A note for whoever runs these next: the guests are not CPU-pinned

`scoped_cases.py` and `scoped.py` both call `guest(...)` without a CPU
affinity, so each 4-vCPU guest competes with every other workstream's guest at the
scheduler's discretion. Three runs of this experiment paid for that:

| run | wall | CPU time | what happened |
|---|---|---|---|
| `scoped-kst-20261113` | 33 min | — | ran while the host was quiet; its 2 passes completed |
| `scoped-kst-four-20261113` (718) | 65 min | 18:56 | cancelled at ~0.2 core; 5 passes, no result |
| `scoped-kst-four2-20261113` (728) | > 60 min | 10:36 at 44 min | 3 passes, oscillating between 0.03 and 0.5 core |

The pattern is not a property of the guest: other workstreams' `qemu-system` at
~198 % each, or `bpf-codegen` at ~87 % per process, take the cores and the
guest's four vCPUs get the remainder. Pinning each guest to its own CPU set
(`taskset` or `-smp` plus affinity) would make a run's duration predictable
instead of a function of what else is running. This is recorded rather than
changed mid-run, because a change to the runner makes the runs either side of
it incomparable.

## Selftests on the four-component pair (job 728), and a defect in the comparison

Three different kinds of statement live in this document, and they are kept
apart on purpose (KOPS, 2026-11-13):

- **Scope and witness evidence** — a variant's own body executed in its own
  cgroup, from the breakpoint and the loader log (jobs 713/714, 695). This is
  what proves the composition happened.
- **Corpus verdict stability** — the LTP and selftest corpora give the same
  outcomes on the same pair (jobs 717, 728). This is what proves the
  composition did not disturb the system-call paths the corpora cover, and it
  says nothing about the paths they do not cover.
- **The tier split** — 1 verified and 3 trusted of four, from the loaders'
  own logs. This is about how each variant was admitted, not about either of
  the above.

None of the three implies another: a witnessed body can be trusted rather
than verified, and a flat corpus can coexist with an unwitnessed path.


`scoped-kst-four2-20261113`: the same 125 selftest binaries, three passes
(`plain`, `published-0`, `rolledback-0`), both cgroups, on
`pair-four-loopadd-20261113`.

**This run is on the post-15:13 image** (it booted at 15:59), not on the build
that 713/714/716/717 used. What that does and does not affect:

- **The publication worked normally**: its loader log records all four
  components loaded (`loop_add` trusted 4096, `inet_hash_connect` verified 526,
  `filemap_get_entry` trusted, `alloc_pid` trusted), `linked 4`,
  `restored 4`, and `functions verified 1 trusted 3 native 0 pipeline_bugs 0`.
  So the four-component composition was really published in that boot.
- **The trap population is in the corpus's own failure counts**: 37 failures
  per pass is `that` build's number, and a later boot of the same build
  panicked before any window ran. The comparison it makes is still valid — all
125 binaries ran three passes in one boot, so plain/published/rolled-back are
compared within the same kernel — but the absolute failure set belongs to the
15:13 build and would change with it. Two of the failures are explained
individually above (`CONFIG_CHECKPOINT_RESTORE` unset; a `PIDFD_INFO_EXIT`
race), and both explanations are image-level, not composition-level.

### A defect in `scope-correctness.csv`'s baseline, found by reading its rows

The file as written by the runner reported 4 changed rows, and one of them was
`ipc__msgque plain left: silent, baseline failed` — a **plain** row differing
from "its own" baseline, which is impossible. The cause is in the runner:

```python
baseline = {name: outcome(collected[('plain', name, side)])
            for name in names for side in ('left', 'right')}
```

The dict is keyed by case **name** while iterating both sides, so each name
keeps only the **right** scope's baseline, and every **left** row was compared
against the right scope. That is the scopes-agree comparison KOPS's rule exists
to avoid. Fixed to `(name, side)`, and the affected files re-derived:

| run | rows | changed, as written | changed, per-side baseline |
|---|---|---|---|
| `scoped-cases-20261113b` (689) | 1,284 | 0 | **0** |
| `scoped-cases-four-20261113` (717) | 2,996 | 0 | **0** |
| `scoped-kst-four2-20261113` (728) | 750 | 4 | **5** |

The two LTP verdicts are unaffected — 0 either way — because those corpora are
deterministic. The selftest corpus is not, and its rows move.

### The changed rows, both as written and per side (KOPS, 2026-11-13)

Both sets are kept. **As the runner wrote them** — the name-keyed baseline, i.e.
each `left` row compared against the right scope:

```
ipc__msgque               plain        left  silent   baseline failed
pidfd__pidfd_autoreap_test published-0 left  passed   baseline failed
pidfd__pidfd_autoreap_test rolledback-0 left passed   baseline failed
pidfd__pidfd_autoreap_test rolledback-0 right passed  baseline failed
```

**Per side**, each scope against its own plain result:

```
ipc__msgque               published-0  left  failed   vs skipped
ipc__msgque               rolledback-0 left  failed   vs skipped
pidfd__pidfd_autoreap_test published-0 left  passed   vs failed
pidfd__pidfd_autoreap_test rolledback-0 left passed   vs failed
pidfd__pidfd_autoreap_test rolledback-0 right passed  vs failed
```

The two sets differ because the first compares across scopes. The plain-left
`ipc__msgque` row is the direct runner-bug evidence: a plain row cannot differ
from its own plain baseline, so the baseline it was being read against was not
its own.

**The two bins, in both directions.** `ipc__msgque` moves `skipped` → `failed`
in `left`; `pidfd__pidfd_autoreap_test` moves `failed` → `passed` in `left` and
in `right` after the rollback. So one case got worse and one got better, in the
same run, and neither movement follows the publication: `ipc__msgque` fails in
the published pass *and* after the rollback, while `pidfd_autoreap` passes in
both. Both were already named unstable in the three-component run.

**The statement for the remaining 123 binaries is stability, not zero change.**
Of the 125 binaries, 123 keep the same outcome in every pass and in both
scopes; the two above do not, and they do not because their own plain run is
not reproducible. The claim is therefore "the publication moves nothing beyond
two cases that are already unstable", not "no selftest changed".
too). They are reported as the corpus's own flakiness, not as composition.

### Why 37 of 250 runs "fail": the classifier is per-binary

The outcome counts are 37/37/36 failed, 31/30/30 skipped, 64/65/66 passed,
118/118/118 silent — **stable across the three passes**, which is the point:
the publication moves nothing at the aggregate level. The `failed` count is
high because these are multi-test binaries and `outcome()` marks the whole
binary `failed` if any subtest says `not ok`. `exec__check-exec`, for example,
is **24 ok and 8 not ok, identically in both scopes**; its 8 failures are the
image's own behaviour (its subtests exercise mount-based exec, which this guest
does not provide), and `clone3__clone3_cap_checkpoint_restore` fails on
`cap_set_proc: Operation not permitted` for the same reason.

So the per-binary classifier says "37 binaries have at least one failing
subtest", not "37 programs are broken", and the composition moves none of them.
A per-subtest comparison would be the finer statement; it is not claimed here.

### The corrected comparison, reproduced from the raw output

The per-side baseline was not only fixed in the runner but re-run over job 728's
retained guest files, independently of the CSV it had produced:
`verdicts()` and `outcome()` applied to the raw `plain.<case>.<side>.out` for
all 125 binaries and three passes give

- 125 binaries, **5 moved rows**, the same two cases
  (`ipc__msgque`, `pidfd__pidfd_autoreap_test`), the same phases and sides as
  the corrected table above;
- and the outcome of every one of the 750 (case, pass, side) combinations
  matches `scope-correctness.csv` exactly.

So the correction is verified against the data rather than against the file the
buggy code wrote, and the retained staging (336 MB for this run) is what makes
that possible.

**All three runs were re-derived this way**, with the current code and their
own retained output, and the numbers in this document are those re-derived
numbers:

| run | rows | outcome changes |
|---|---|---|
| `scoped-cases-20261113b` (689) | 1,284 | **0** |
| `scoped-cases-four-20261113` (717) | 2,996 | **0** |
| `scoped-kst-four2-20261113` (728) | 750 | **5** (the two bins) |

The two fixes — the per-side baseline key and the whole-file-skip
classification — change nothing in the two LTP runs, which is expected: their
corpora are deterministic and their cases print LTP verdicts rather than TAP
plan lines.

The re-derivation is the shipped code, not a private script:

```
python3 experiments/usecases/component-composition/scoped_cases.py \
  --tree T --pair pair-four-loopadd-20261113/pair.json \
  --run scoped-kst-four2-20261113 --cases C --corpus kst --rounds 1 --rederive
```

`outcome()` and the comparison are module-level functions now, and
`--rederive` rebuilds the comparison from a run's `guest/` output. Its diff
against the name-keyed file is the **baseline column alone** — no `outcome`
column moves, which is exactly the shape of a baseline-key defect.

**Both files are kept** for all three runs: `scope-correctness.csv` (corrected)
and `scope-correctness-name-keyed.csv` (as the first version of the code wrote
it). The four rows quoted above are the second file's; the five are the
first's. Nothing is deleted and the raw `guest/` output stays beside them.

The current `scope-correctness.csv` differs from the name-keyed file in **two**
independent ways, and both are fixes:

1. the baseline is keyed by case **and side**, so each scope is compared with
   its own plain run;
2. a whole-file TAP skip (`1..0 # SKIP <reason>`) is classified `skipped`
   rather than `silent`, because the binary ran nothing and said why. Without
   that, `ipc__msgque`'s plain-`left` run — which prints exactly that line —
   read as a run that produced no verdicts at all.

So `ipc__msgque`'s movement is `skipped` → `failed` under the current code and
appeared as `silent` → `failed` under the first.

### The same two cases differ between scopes before any publication

728 also wrote the left-vs-right comparison (`cases.csv`, 375 rows = 125
binaries × 3 passes): 372 identical, **3 differing**, and all three are the
same two binaries. The details settle why their per-side movement is not a
publication effect — they differ from each other in the **plain** pass:

```
plain        ipc__msgque   L skip    R failed   right: not ok Can't create queue: -17 (-EEXIST)
plain        pidfd__pidfd_autoreap_test  L failed R failed
              left : not ok 6 global.autoreap_signaled | not ok 12 global.autoreap_no_new_privs_unset
              right: not ok 5 global.autoreap_basic    | not ok 10 global.nnp_sets_no_new_privs
published-0  pidfd__pidfd_autoreap_test  L passed R failed
```

The two binaries fail for **different reasons**, and neither is the composition:

- `ipc__msgque` is a **configuration fact** (below): `CONFIG_CHECKPOINT_RESTORE`
  is unset, so `MSG_COPY` does not exist.
- `pidfd__pidfd_autoreap_test` is a **race of its own**: the failing assertion
  is `pidfd_autoreap_test.c:236: autoreap_signaled: Expected 0 (0) !=
  info.mask & PIDFD_INFO_EXIT (0)` — the child's exit information is not yet
  visible in `PIDFD_INFO`. Different subtests lose that race in each scope, which
  is why the failing set differs while both report two failures.

So one of the two moved bins has an absent precondition and the other has a
timing race, and the per-side movements follow from those, not from the
publication.

So before anything is published, one scope cannot create a message queue
(`-17`, `-EEXIST`) and the other can, and `pidfd_autoreap` fails *different subtests*
in the two scopes. That is the corpus being unstable at subtest granularity,
not the composition: the two scopes are supposed to run the same image in the
plain pass, and these two binaries already disagree with themselves.

This also explains why the per-side baseline produced 5 movements while the
left-vs-right view produces 3 differences: each view is measuring a different
instability of the same two binaries.

**`ipc__msgque` is a configuration fact, not flakiness.** Its plain-`left` run
did not fail — it **skipped**:

```
plain left       1..0 # SKIP MSG_COPY not supported
plain right      # Totals: pass:0 fail:1 ...   (not ok Can't create queue: -17, -EEXIST)
published-0..    # Totals: pass:0 fail:1 ...
```

and `CONFIG_CHECKPOINT_RESTORE` **is not set** in this image
(`kernel.config:204`), which is the symbol that provides `MSG_COPY`
(`ipc/msgutil.c:125`, `ipc/msg.c:1004`). So the binary's own precondition is
absent, one run detected that and skipped, and the others reported a failure
instead. It is not a case whose instability says anything about composition —
it is a case this image cannot satisfy. The two messages are different: the
plain-`left` run **skipped** (`MSG_COPY not supported`, correct for this
image), and the five later runs report `Can't create queue: -17` — `-EEXIST`,
the queue key still held by the previous run's queue, because the binary
returns early on the skip without removing it. So the first run in a scope
decides what the rest report, and none of the six says anything about the
composition.

### The cost measurement is blocked by the image, not by the host

The quiet-window condition was the blocker until 15:13. It no longer is: with
`inputs/aot.bzImage` rebuilt at 15:13, jobs 740 and 741 boot it and both panic
in the same `change_page_attr_set_clr` specialization, and both arms of
`composed.py` boot that one image — the control arm runs the image with nothing published, the published
arm runs it with the four variants published. So the measurement waits for the
image, and the host condition is secondary.

The **Native** image is unaffected: `inputs/native.vmlinux` contains no
`__bpf_native_*` symbol at all, so it is the plain kernel and does not trap.
What that means for the claim is that the earlier numbers stand — job 716 on
the previous image gave 8 of 10 modes at 0.9949–1.0019 — and a fresh
measurement needs a non-panicking `aot` image, whichever workstream produces it.

### Queueing the measurement instead of waiting to catch a quiet moment

A composition-cost run takes about 90 seconds of guest time, so the recorded
quiet-window condition (load below ~2, zero `qemu-system`) is a moment to
catch, not a cost to plan for. `composed-perf-20261113d` (job 740) is
therefore queued in the `heavy` group with **12 pairs** instead of 8: it starts
whenever admission finds the host able, and it reports each mode's `ratio_cv`,
so a window that turns out busy labels itself rather than being mistaken for a
result.

Twelve pairs rather than eight is the other half of the same point. The
unresolvable mode has been `file-fault` in every run, with one pair far above
the rest; more pairs both narrow the median's interval and make the outlier
visible as one pair among twelve rather than one among eight.

## The image was rebuilt at 15:13, and boots panic in `mark_rodata_ro`

Job 740 (`composed-perf-20261113d`) failed with `guest incomplete`, and the
guest's serial log says why:

```
RIP: 0010:.__bpf_native_change_page_attr_set_clr__batch_000_entry_1005_3_1+0x0/0x190
Code: ... 48 0f b6 7f 00 85 ff 75 22 <0f> 0b 31 c0 ...
Call Trace:
 .__bpf_native_free_init_pages_0_1+0x5e/0x82
 mark_rodata_ro+0x78/0x140
 kernel_init+0x85/0x1b0
Kernel panic - not syncing: Attempted to kill init! exitcode=0x0000000b
```

The faulting instruction is `<0f 0b>` — `ud2` — and the RIP is on the **first**
instruction of that sequence. It is not an unreachable-path trap invented by the
compiler: it is a declared `BUG` fragment whose `__bug_table` entry is present
— resolved below to `set_memory.c:397`/`:449`,
`BUG_ON(irqs_disabled() && !early_boot_irqs_disabled)` — recorded with
`flags = 0`. So the image did not invent a trap; the composed boot **reached a
real `BUG_ON` whose condition was true**. Because it is a `BUG`, not a `WARN`,
`invalid opcode: 0000 [#1]` followed by a panic is the correct reporting; the
fault is entering `cpa_flush` with interrupts disabled, during
`mark_rodata_ro` in `kernel_init`. init dies with SIGSEGV (exitcode `0xb`).

**It is a new image.** `inputs/aot.bzImage` is `2026-11-13 15:13` (5,923,840
bytes) and has not been rebuilt since; `inputs/native.bzImage` was rebuilt
twice today and is now `18:20` (4,695,040 bytes), the private-literal repair
KOPS reports, after a `15:33` intermediate. Every measurement in this document
— 716, 717, 728, and the boots 713/714 — ran against the previous **aot**
image (`2026-11-12 09:02`). Since the aot artifact is the one this boot path
loads, its 15:13 timestamp is the identity that matters for every line below;
the native rebuilds change no measurement here. So the four-component
composition measurements stand for the image they name, and job 740 is the
first of these runs to boot the newer one.

**What this means for the claim.** None of the composition results is
invalidated — each states the image it used, and none of them booted this one.
But the perf number the paper wants cannot be taken on the new image until the
panic is fixed, and the panic is worth reporting to the workstream that rebuilt it:
`change_page_attr_set_clr`'s batch-000 entry-1005 sequence is entered from
`mark_rodata_ro` and the `ud2` there is fatal instead of a reported WARN.

**It reproduces deterministically.** `composed-perf-20261113e` (job 741, four
pairs instead of twelve) failed the same way with the same record:

| | job 740 | job 741 |
|---|---|---|
| RIP | `.__bpf_native_change_page_attr_set_clr__batch_000_entry_1005_3_1+0x0/0x190` | same |
| faulting bytes | `<0f> 0b` | `<0f> 0b` |
| exit code | `0x0000000b` | `0x0000000b` |
| call trace | `free_init_pages` → `mark_rodata_ro` → `kernel_init` | same |

Two boots, identical fault, identical address. The **image** is the constant;
whether a boot hits the trap is not: on the same unchanged binary
(`aot.bzImage`, 15:13), `scoped-kst-four2` exported a whole corpus at **15:59**,
and three `composed.py` boots at **16:29, 16:34 and 16:49** all panicked with
zero windows run. So the trap fires on some boots of this image and not others.

**Boot survival, measured across every run this experiment has.** Reading the
serial log of each run directory and classifying by whether it contains
`Kernel panic`:

| booted | boots | panicked |
|---|---|---|
| 02:09 – 13:17 | **30** | **0** |
| 14:10 | 1 | 1 (a 470-byte log, dead mid-boot) |
| 16:17 – 16:49 | 5 | **4** (the fifth is 728's own export at 15:59) |

So every boot up to 13:17 was clean, and from 16:17 on four of five panic.
`aot.bzImage` was last written at 15:13 (its btime is 11-08, so it was
modified in place), which is where the change lands; the 14:10 failure is one
boot with a truncated log and may be the same cause or another.

**It is not every boot, though.** `scoped-kst-four2-20261113` (job 728) booted
the same post-15:13 image, exported its whole corpus at 15:59 and wrote no
panic into that export; a later attempt in the same run directory did panic
(its `guest-serial.log.gz` is a 2,740-byte panic from 16:17, while
`guest-output.tar.gz` — 1,515 members — and every result file are from 15:59).
So the trap fires when the boot *reaches* one of the trapping bodies, and
`mark_rodata_ro` reaching `change_page_attr_set_clr` depends on the paths the
boot takes. A guest can therefore survive, which is worth knowing: the
composition cost may be measurable on this image, and it was not host noise
that made 740 and 741 fail but a deterministic path in those two boots.

The panic is **early boot**, not workload: 741's own serial has zero `COMPOSE`
markers and one `linked`, and its trace is `mark_rodata_ro` → `kernel_init`
exactly as 728's retry. So the trigger is inside `mark_rodata_ro`'s
page-attribute change, before any window runs, and whether a given boot hits it
is not under the harness's control — the same binary survived at 15:59 and
panicked three times between 16:29 and 16:49.

Four attempts had been spent on it at that point (740, 741, 744 and the
pre-15:13 716). The survival figure first written here — 94 of roughly 9,000
boots between 15:59 and 17:00, "about 1 %" — **was wrong**, and the corrected
census below supersedes it: those survivors were boots of `native.bzImage`,
which the same harness runs from the same directory. Taking the kernel from each
boot's receipt `argv`, every `aot.bzImage` boot after 15:13:31 panics and every
one before it succeeds. So the 15:13 image fails **every** boot rather than
almost every one, and a retry is worth a slot only once the image is rebuilt. Native does not have the construct at all:
`native.vmlinux`'s `change_page_attr_set_clr` is plain code with no
`_batch_000_entry_1005_*` specializations.

A retry therefore has a real chance of completing, and job 744 is one: the same
cost measurement, submitted again, with its own `ratio_cv` to say whether the
window it landed in was usable.

### What the `ud2` sequences are: inline-asm `WARN` fragments, not stubs

Reading the exported symbols in `inputs/aot.vmlinux` (15:13) settles what the
panic is:

```
ffffffff81b8039f <.__bpf_native_change_page_attr_set_clr__batch_000_entry_1005_3_1>:
ffffffff81b8039f:  0f 0b          ud2
ffffffff81b803a1:  31 c0          xor    %eax,%eax
ffffffff81b803a3:  48 8b 9d 78 ff ff ff   mov  -0x88(%rbp),%rbx
...
ffffffff81b803bf:  c9             leave
ffffffff81b803c0:  c3             ret
```

The `ud2` is the **first instruction** of that sequence, followed by a
register restore and `ret`.

**These are inline-assembly fragments, not function entries** (KOPS,
2026-11-13, and checked in the code): `tools/aot/native_sequence.py:27`
iterates individual native inline-assembly sequences out of the JIT's export,
and `:91` names each one's local ELF label
`.__bpf_native_{owner}_{sequence}_{symbol-index}`. So `_0_1` is "sequence 0 of
the containing function, local symbol 1" — a fragment of the function, not the
function's entry and not a private copy of it.

That matters because a `WARN`/`BUG` inline-asm fragment **correctly** starts
with `ud2` while its parent C function starts with ordinary code. The measured
fragment is a `BUG`, resolved below to
`BUG_ON(irqs_disabled() && !early_boot_irqs_disabled)` at
`arch/x86/mm/pat/set_memory.c:397`/`:449`, and the native kernel's own body for
that function contains `ud2` as well. So the fragments are faithful source
lowering, and were in the earlier image too.

**What this replaces.** An earlier reading of this document counted `ud2`
fragment starts across the image (102 of 200 sampled, 51 %), read the split
within one function as "sequences 0/1/3 trap, 4 is code", and concluded that
~51 % of compiled natives were broken stubs and that 28 of 40 functions had no
working entry. Those counts are real but the conclusion was a category error:
they are **fragment starts**, and the corrected control says so directly —
taking trapping fragments and looking at their **parent** function in
`native.vmlinux`, **15 of 15 contain `ud2` of their own**. The earlier control
compared each label's first byte against its parent function's first byte —
which, since the label sits on the `ud2` itself with the condition test in
front of it, compared a trap against a prologue and could not distinguish
anything.

So the population figure of 51 % says something about how many functions embed
a `WARN`/`BUG` fragment, not how many are defective.

The per-sequence split is still a real observation, now with the right name:
in all 11 batches of `change_page_attr_set_clr` the eight labels are
`0_1 0_3 1_1 1_3 3_1 3_3 4_1 4_2` — sequence and local symbol — and the split
is exact: the `_1` label of sequences `0`, `1` and `3` starts with `ud2`
(41 of each across the 11 batches) while the `_3` label of those same
sequences, and both labels of sequence `4`, start with code. So a sequence can
carry a trap fragment *and* further code, which is what a `WARN` inside a
function looks like; it is not 123 broken copies of anything.

**What the `ud2` actually is, from the ELF and the register dump (KOPS's
read-only check, re-derived here).** The label
`.__bpf_native_change_page_attr_set_clr__batch_000_entry_1005_3_1` at
`0xffffffff81b8039f` has `st_size = 0` and type `NOTYPE`, so the `+0x0/0x190`
in the panic line is `objdump`'s **nearest-symbol distance**, not an extent —
one more thing I had read as a function size. Resolving `__bug_table`
(`0xffffffff82d1fdc0`, `0x23898` bytes): entries are **12** bytes here
(`bug_addr_disp`, `format_disp`, `flags`, pad — `HAVE_ARCH_BUG_FORMAT` is set
on x86 and `CONFIG_DEBUG_BUGVERBOSE` is not), and exactly one entry's
`bug_addr_disp` resolves to the fault IP under `entry_base + disp`: **index 738,
flags 0**. `BUGFLAG_WARNING` is `1` (`include/asm-generic/bug.h:12`), so
`flags = 0` means this is a **`BUG`, not a `WARN`** — the fragment is a
declared, faithfully lowered trap with its metadata present. KOPS reached the
same entry; what looked like a disagreement between our numbers was a units
mismatch on my side, since their 8856 is the **byte offset** and
`8856 / 12 = 738` is that entry's index.

The fragment's bytes say which `BUG` it is:

```
pushfq; pop rdi; and rdi,0x200; test; jne; mov rdi,<bug entry>;
movzbl (rdi),%edi; test; jne; ud2
```

`0x200` is `X86_EFLAGS_IF`, so the condition is `irqs_disabled()`, and the
global byte it then tests is `early_boot_irqs_disabled`
(`0xffffffff82d1c7c0`, `nm`). That is `arch/x86/mm/pat/set_memory.c:397` /
`:449`, verbatim: `BUG_ON(irqs_disabled() && !early_boot_irqs_disabled)` in
`cpa_flush_all` / `cpa_flush`. The register dump settles both halves:
`EFLAGS: 0x10046` has **IF clear** (interrupts disabled) and `RDI: 0` is the
flag byte read as false.

The native image contains the very same guard, and it is the same arithmetic:
`cpa_flush_all` at `0xffffffff8124ec90` does `bt $0x9,%eax; jb ok;
cmpb $0,early_boot_irqs_disabled; je ud2`, trapping exactly when IF is clear and
the flag is false. So the fragment is a faithful lowering of the source and the
condition is unchanged; nothing about the lowering is wrong.

**And it is not the composition that trips it.** A plain export boot that
composes nothing (`results/kvm-fast-export-20261113/155924-773589` — one of the
67,072) prints the same
`kernel BUG at .__bpf_native_change_page_attr_set_clr__batch_000_entry_1005_1_1+0x14f/0x14f`
and the same `RIP: …_3_1+0x0`. The two labels name one instruction
(`0x250 + 0x14f = 0x39f`), so the two lines are consistent, not contradictory.
That boot reaches the trap in `kernel_init`, PID 1, before any userspace and long
before any publication — so the defect is in the 15:13 image, workspace-wide,
exactly as the boot census said; M10's composition is not implicated.

### The boot census: which image each boot used

**And the split is nearly perfect, which settles what my earlier "some boots survive"
sentence got wrong.** Taking the kernel each boot actually used out of its
`receipt.json` (`argv[-kernel …]`) rather than guessing from the log, and
splitting aot boots by the 15:13:31 rebuild:

|image|before 15:13:31|after 15:13:31|
|---|---|---|
|`aot.bzImage`|**33,796 ok, 0 panic**|**17,562 panic, 0 ok**|
|`native.bzImage`|—|16,766 ok, 0 panic|

Nearly perfect on both sides of the line, with **one** informative exception.

### The one exception to the census, and the successful 728 boot it belongs to

**The exception, and what it means.** Job 728's run directory
(`raw/components/scoped-kst-four2-20261113`) holds **two** boots of this
image: `staging/guest-guest-failed-…` at **15:59** and the accepted
`staging/guest-guest` at **16:17**. The 15:59 one does **not** panic — its
serial is 241 KB and prints `SCOPED_CASES cgroup-mounted`, `packages-merged`, `cases-plain`, then
`SCOPED_PHASE published-0`, `cases-published-0`, `cases-rolledback-0`,
`cases/done` and `RT_COMPONENT_COMPLETE`. So it booted past `mark_rodata_ro`
and ran the **whole** scoped-case workload — plain, published and rolled-back
phases — to completion. The `-failed-` in its directory name is the harness's
verdict, not the guest's: the guest finished. (The run was redone at 16:17, and
that second attempt is the one whose serial is the 2,740-byte panic.) So the
header of the table below needs one qualification: the export-set boots of this
image are unanimous (17,558 at `-m 4096`, 4 at `-m 8192`, every one a panic),
and a `scoped.py` boot of the same file at `-m 8192` got through.

### The 15:13 image boots and runs with `rodata=off`, so it is usable

The trap lives in `mark_rodata_ro`, and `mark_readonly()` calls that only when
`IS_ENABLED(CONFIG_STRICT_KERNEL_RWX) && rodata_enabled` (`init/main.c:1513`).
`rodata=off` clears `rodata_enabled`, and it is an `early_param`
(`init/main.c:1508`) parsed long before `mark_readonly`, so the **same 15:13
artifact** boots past the trap:

| boot | kernel args | panic | reached userspace |
|---|---|---|---|
| job 756 | `rodata=off` | **no** | yes — `RODATA_PROBE complete` and `RT_COMPONENT_COMPLETE`, 12,295-byte serial |
| export-set census | default | 17,562 of 17,562 panic | — |

The recorded boot command (`raw/rodata-probe-20261113b/probe-command.json.gz`)
carries `-kernel …/inputs/aot.bzImage` with
`-append … rootfstype=ramfs rodata=off`, and the guest's own transcript
(`probe-serial.log.gz`, 9,267 bytes compressed, 12,295 expanded) contains
`RODATA_PROBE begin`, the booted command line, `RODATA_PROBE complete` and
`RT_COMPONENT_COMPLETE`, with **no** `Kernel panic`. So this image is usable for
measurements that do not need `mark_rodata_ro`, without a rebuild.

One bookkeeping note, because the receipt says otherwise: job 756's receipt
reads `Failed` in three seconds, and that verdict is the probe script's exit
code, not the guest's. The first version of the script parsed `guest()`'s return
value as console text when it is the archive, so it printed an empty result and
exited 1 — while the guest it had launched booted fine and wrote the transcript
quoted above. The evidence for the claim is therefore the command file and the
serial, not the receipt; the script now reads the recorded
`<label>-serial.log.gz` and would report this run correctly.

**What a number taken this way is worth, stated with it.** `rodata_enabled`
gates only that one branch, so the kernel is otherwise the same build; what
differs is that `.rodata` and `.data..ro_after_init` stay writable and
`debug_checkwx()`/`rodata_test()` do not run. A cost measured under
`rodata=off` is therefore the same kernel with kernel-data write protection
skipped, and any number so obtained must say so — it is not the shipped
configuration, even though it is the shipped artifact.

### The cost re-measurement, tried again on this image

**It succeeded on the current image once it booted with `rodata=off`** (job 758,
`composed.py --pairs 12` on the four-component pair, 2026-11-13 19:31, 370
guest files, no panic). Every number below is from the **current** artifact:

| mode | control ns | published ns | ratio | ratio_min | ratio_max | ratio_cv |
|---|---|---|---|---|---|---|
| getpid | 82.2 | 82.2 | 1.0008 | 0.9978 | 1.0040 | 0.002 |
| read | 2641.6 | 2640.4 | 0.9992 | 0.9973 | 1.0032 | 0.002 |
| write | 106.6 | 106.6 | 0.9994 | 0.9967 | 1.0020 | 0.002 |
| pipe | 366.8 | 367.2 | 1.0013 | 0.8531 | 1.0136 | 0.044 |
| socket | 774.6 | 775.1 | 0.9996 | 0.9040 | 1.0112 | 0.043 |
| mmap | 197284.1 | 198362.3 | 1.0033 | 0.9830 | 1.0168 | 0.010 |
| file-write | 190.9 | 191.0 | 1.0005 | 0.9617 | 1.0253 | 0.015 |
| file-stat | 338.1 | 338.1 | 1.0001 | 0.9964 | 1.0091 | 0.004 |
| file-fault | 1164.4 | 1308.9 | 1.0428 | 0.7904 | 1.4356 | **0.178** |
| kv | 8801.5 | 8726.4 | 0.9941 | 0.9179 | 1.0139 | 0.026 |

**Nine of ten modes lie between 0.9941 and 1.0033 with `ratio_cv` ≤ 0.069**;
`file-fault` is the only one above that bar and is reported as unresolved as
before, though its spread is far smaller here than at 716 (cv 0.178 against
1.235) and its `ratio_max` 1.4356 against 7.5645. The three paths the variants
actually change are in the tight set: `getpid` 1.0008, `file-stat` 1.0001,
`file-write` 1.0005, `socket` 0.9996. Twelve pairs per arm, where 716 had 8.

**The caveat that belongs with it**, and the reason it is a smaller caveat than
it looks: this run booted with `rodata=off` (see above), because the 15:13
artifact traps in `mark_rodata_ro`. Both arms boot the **same** parametrised
kernel — the control arm is that image running with nothing published
(`composed.py:6`), the published arm the same image with the four components
published. So the parameter is common to the two arms, which means an additive
effect of the parameter alone is subtracted out. It does **not** mathematically
cancel a possible **interaction** between publication and the changed
write-protection/boot path: if publishing were cheaper or dearer *because*
`.rodata` is writable, that difference would survive in the ratio and this run
could not see it. So the number is valid as a composed-vs-control contrast
**for this condition**, and it does not extrapolate to a normal protected boot
without a run of that kind. What it also does not give is an absolute baseline
comparable to a shipped-configuration boot. 716's numbers remain the ones from an unparameterised boot of the
pre-15:13 image; this run is the same-image cross-check the row previously
lacked.

**Both perf runs publish all four components, checked in their own staging.** The
published arm loads `/changed/image.tsv` (`composed.py:100-103`), and job 716's
staging holds four such directories, one per component:

```
changed/0/image.tsv   alloc_pid
changed/1/image.tsv   filemap_get_entry
changed/2/image.tsv   inet_hash_connect
changed/3/image.tsv   loop_add
```

so the cost numbers are taken with all four variants published into the target
cgroup, which is what the claim's performance clause asserts — not with a subset.
Job 758's staging holds the same four directories with the same four names, so
the cross-check compares like with like.

**The two runs agree mode by mode, which is the cross-check neither could give
alone.** 716 (pre-15:13 artifact, unparameterised boot, 8 pairs) against 758
(current artifact, `rodata=off`, 12 pairs):

| mode | 716 | 758 | difference | agree |
|---|---|---|---|---|
| getpid | 0.9969 | 1.0008 | +0.0039 | yes |
| read | 0.9981 | 0.9992 | +0.0011 | yes |
| write | 0.9988 | 0.9994 | +0.0006 | yes |
| pipe | 0.9996 | 1.0013 | +0.0017 | yes |
| socket | 0.9999 | 0.9996 | −0.0003 | yes |
| mmap | 0.9949 | 1.0033 | +0.0084 | yes |
| file-write | 0.9959 | 1.0005 | +0.0046 | yes |
| file-stat | 1.0019 | 1.0001 | −0.0018 | yes |
| file-fault | 0.9854 | 1.0428 | +0.0574 | **no** |
| kv | 1.0419 | 0.9941 | −0.0478 | **no** |

**Eight of ten modes agree within 0.009** across two different images, two
different boot configurations and 8 against 12 pairs. That is an **observed
cross-run agreement**, not an equivalence proof: the two runs differ in
artifact, boot parameter and pair count simultaneously, so the agreement is
consistent with a stable composition cost without showing that any one of those
factors is irrelevant. The two that disagree are
precisely the two with the widest spread, and each disagreement is inside the
other run's own `[ratio_min, ratio_max]` for `file-fault` — 0.8810–7.5645 (716)
and 0.7904–1.4356 (758), so each run's ratio sits inside the other's range. For
`kv` that containment holds one way only: 758's 0.9941 is inside 716's
0.9372–1.1193, while 716's 1.0419 is **just outside** 758's 0.9179–1.0139. What
explains `kv` is visible in the table itself rather than in the ratio: its
**absolute** control time moved 6.5 % between runs (9,414.5 → 8,801.5 ns).
Host noise is **one** candidate for that and is not isolated here, because the
artifact, the boot parameter and the pair count changed in the same step as the
baseline did; a 12-pair run at cv 0.026 simply has a narrower band than an
8-pair run at cv 0.060, which is a fact about the runs and not a diagnosis.

**For comparison, the earlier attempt** — job 749, which hit the trap:
`composed.py --pairs 12` on the four-component pair, 2026-11-13 18:38). Its
serial is the familiar 2,738-byte panic: same `RIP: …_3_1+0x0`, same
`note: swapper/0[1] exited with irqs disabled`, zero `COMPOSE` markers. So
`-m 8192` — the memory `composed.py` uses, and the memory 728's surviving boot
used — is not sufficient either: reaching the trap depends on which bodies the
boot enters, and that is not controlled by the guest's RAM or by the harness.
The cost number therefore remains 716's, taken on the pre-15:13 image.

Note what is excluded as the explanation: **memory size is not it**. Splitting
the export boots by `-m` gives `4096` → 33,755 ok before the rebuild and
17,558 panics after, and `8192` → 30 ok before and 4 panics after, so the
decision is the 15:13 rebuild and not the guest's RAM. What differs between
728's boot and the export boots that panic is which bodies the boot reaches:
`mark_rodata_ro`'s `free_init_pages` call is on every successful boot, but
`__change_page_attr_set_clr` returning with the guard's operands as observed is
not. That keeps a narrow version of my earlier "some boots survive" reading for
`scoped.py` boots, while the export set stays unanimous.

Since 728 is the run whose corpus numbers this experiment uses, the practical
consequence is unchanged and good: 728's numbers come from a boot that
completed, and its second attempt in the same directory is the one that
panicked.

**What that means for the "were the fragments always there?" question.** The
earlier image is not retained: `inputs/aot.bzImage` was replaced in place at
15:13, and the runs that used it record only that path (716's
`guest-command.json.gz` names `inputs/aot.bzImage` and nothing else), so the
earlier file's symbols cannot be read back. The behavioural answer is still
available and it is decisive: 33,796 boots of the earlier image completed,
`mark_rodata_ro` executes on every successful boot, and the `cpa_flush` guard
sits on that path — so the earlier image either did not contain this fragment
shape at the entry the boot reaches, or reached it with interrupts enabled.
Either way the change at 15:13 is what made the path fatal, whether by altering
the compiled body or by altering the state the boot arrives in. Distinguishing
those two needs the previous artifact, which is the identity gap this document
records above. So the failure is deterministic in
the strict sense: this `aot.bzImage` fails **every** boot, and the previous one
failed none. My earlier estimate that "about 1 % of boots survive" was wrong
because it counted boots of `native.bzImage` — which the same harness runs from
the same directory — as surviving aot boots. The correct statement is that the
15:13 image never boots and the `native.bzImage` boots beside it all succeed.

**Every one of the panicking boots is the same instruction in the same state.**
Across the 68,123 boot directories in the shared export set, 17,562 end in
`Kernel panic`; classifying each by its `RIP`, `EFLAGS` and `RDI` line gives
exactly **two** signatures, and the second is not a different failure but the
436-byte truncated logs (`151911-604350`, `153929-696644`) whose console was cut
before the register dump. So **17,560 boots raised the identical
`RIP: ..._3_1+0x0`, `EFLAGS: 00010046`, `RDI: 0`** — same instruction, same
flags, same tested value. That is a deterministic failure, not a race and not a
path-dependent one, and it rules out "some boots take a different route". The
two attributes in `EFLAGS 0x10046` that matter are IF clear and PF set; nothing
in the register set varies.

The same guard exists in the native image at the same function
(`native.vmlinux` `change_page_attr_set_clr` does `pushf` at `…dabf`, then
`cmpb $0,early_boot_irqs_disabled`), and native boots through it, so the guard
is ordinary source reached with IF set in native. `CONFIG_DEBUG_PAGEALLOC` is
not set, so `free_init_pages` takes the `set_memory_nx`/`set_memory_rw` branch
that the trace shows, in both images.

**The kernel states the condition in words, so IF does not have to be inferred
from the flags.** Every panicking log ends, before `Kernel panic - not syncing`,
with the line

```
note: swapper/0[1] exited with irqs disabled
```

That is `do_exit`'s own report, printed when a task dies with interrupts off, and
it says independently of my reading of `EFLAGS 0x10046` that interrupts were
disabled at the point init died. Combined with the register `RDI: 0` (the
`early_boot_irqs_disabled` byte false) and the resolved `BUG` entry, the whole
statement of the failure comes from the machine: init reached
`BUG_ON(irqs_disabled() && !early_boot_irqs_disabled)` with both operands as the
macro reads them.

**What the panicking fragment contains, and what it does not.** The fragment
reached (`0xffffffff81b80250`–`0xffffffff81b8039f`) makes three calls before the
`ud2`, and they are the whole `change_page_attr_set_clr` flow inlined:
`_vm_unmap_aliases` (`set_memory.c:2098`, `kmap_flush_unused`),
`__change_page_attr_set_clr`, `cpa_flush_all`. It contains **no `sti`, `cli`,
`pushf` other than the guard's, and no `popf`** — so the fragment neither
disables nor restores interrupts; whatever IF state it runs in, it inherits.
The compiled `_vm_unmap_aliases` pairs `_raw_spin_lock` with
`_raw_spin_unlock` exactly once each, and uses no `irqsave` variant, so the
inlined flush path itself is balanced too.

That fixes the search space: **IF was already clear when
`change_page_attr_set_clr` was entered**, and nothing on the path in between
touches it. Nothing in `set_memory.c` manipulates IRQs (only the two `BUG_ON`s),
`free_init_pages`' compiled body (`__bpf_native_free_init_pages_0_1`) contains
no IF instruction either, and `CONFIG_DEBUG_PAGEALLOC` is off so the
`set_memory_nx`/`set_memory_rw` branch is the one taken. So the clear happens
before `mark_rodata_ro` is reached from `kernel_init`, which is where the owner
of the image should look.

One consequence of that, which is worth stating because it looks alarming and is
not: the compiled `free_init_pages` body begins with a bare `ud2`, and the trace
frame `? __bpf_native_free_init_pages_0_1+0x5e/0x82` lands at
`0xffffffff8127c31c`, inside ordinary code (`… mov -0x28(%rbp),%r15; leave;
ret`). So the entry trap is not executed on this path; the `?` in the trace is
the usual "unreliable frame" marker and the frame is real. The same body calls
two distinct symbols for one source function — `set_memory_nx` and
`change_page_attr_set_clr__batch_003_entry_1156` — and both start with ordinary
code.

### What the `RIP` at `_3_1+0x0` actually means

The addend is not "the copy was entered at a trap". The bytes immediately
before `0xffffffff81b8039f` are a **complete guard**:

```
…8038c: movabs $0xffffffff82d1c7c0,%rdi   # early_boot_irqs_disabled
…80396: movzbq (%rdi),%rdi
…8039b: test   %edi,%edi
…8039d: jne    …803c1
…8039f: 0f 0b                             # <- the label _3_1 begins here
…803a1: xor    %eax,%eax ; … ; leave ; ret
```

So the flag byte was read, found zero, the `jne` was not taken, and execution
fell into the `ud2` **in line**. The label `_3_1` starts exactly at that `ud2`
because that is where the JIT's exported address for this sequence happens to
fall, and `+0x0` says only "the trap is the first byte at that label". The
body after it (`xor %eax,%eax; …; leave; ret`) is the `BUG_ON` continuation
returning — which is why the machine printed `kernel BUG at <that label>+0x0`
and then panicked: `BUG()` does not return.

Corroboration that no branch leads there: scanning the whole image for any
`j*`/`call` with target `0xffffffff81b8039f` finds **none** (67 references exist
into `0x81b80000`–`0x81b805ff`, none to the trap address), so the only way to
that byte is the fall-through, or a return.

### The two lowerings trap on the same condition, so the fault is the state

Comparing the guard byte for byte between the images settles whether the aot
lowering is faithful, and it is:

| | native (`change_page_attr_set_clr`, inlined `cpa_flush`) | aot (`..._3_1`) |
|---|---|---|
| read IF | `pushf; pop %rax; bt $0x9,%eax` | `pushf; pop %rdi; and $0x200,%rdi; test` |
| if IF set | `jb …dad4` (skip) | `jne …803c1` (skip) |
| else read flag | `cmpb …(%rip),early_boot_irqs_disabled` | `movabs …,early_boot_irqs_disabled; movzbq` |
| trap when flag is 0 | `je …dd91` → `ud2` at `…dd91` | `test; jne …803c1` → `ud2` at `…8039f` |

Both skip when interrupt-enable is set, and both trap when it is clear and
`early_boot_irqs_disabled` reads 0. The branch polarity differs only because
the aot form tests the flag register afterwards (`test/jne`) where native
compares memory directly (`cmpb/je`); the condition is the same.

So **the lowering is not the defect**: given the same interrupt state, native
would execute the same `ud2` at the same point. What differs is the state the
boot arrives in, which is why the remaining question is stated as a question of
state rather than of code.

**Three checks, each of which excludes one thing and no more** (KOPS's
inference limits, 2026-13 19:15 — the first draft of this passage claimed more
than the observations support, and the corrections are his):

1. No boot printed `WARN(!irqs_disabled(), "Interrupts were enabled early")`
   (`init/main.c:1100`) — checked in 728's surviving serial and in a clean
   export boot, zero occurrences. The polarity matters and I first had it
   backwards: `irqs_disabled()` is `!(flags & X86_EFLAGS_IF)`
   (`arch/x86/include/asm/irqflags.h:146`), so `!irqs_disabled()` is true when
   interrupts are **enabled**, and the `WARN` fires when they were enabled too
   early. Its absence therefore says IF was **clear at `:1100`**, i.e. inside
   the window, as intended — and **nothing more**. In particular it does not
   show that the `sti` at `:1103` executed or that interrupts stayed enabled
   afterwards, because a `WARN` that never fires is silent about a later
   instruction.
2. Nothing in the source between `:1103` and `mark_rodata_ro` asks to hold
   interrupts off: `kernel/kprobes.c:2762` (`kprobe_free_init_mem`, reached
   from `init/main.c:1553`) uses `guard(mutex)`, an ordinary scoped mutex, and
   there is no `irqsave`/`local_irq` in `arch/x86/mm/init_64.c`,
   `arch/x86/mm/init.c` or `mm/mm_init.c` at all. **Scope of this check**: it
   covers those three translation units, so it speaks about the code written
   there and says nothing about initcalls or callees reached earlier whose own
   bodies could return with the flag clear.
3. Of that segment only `free_init_pages` is a compiled body (the trace's
   `? …free_init_pages_0_1+0x5e`), and its copy contains **no**
   `cli`/`sti`/`pushf`/`popf` — the same as native's body, which contains none
   either. So it neither clears nor restores. **This excludes that body only**:
   it is one compiled body among the boot's many, and earlier ones remain
   candidates.

Taken together those three checks establish exactly this much, and no more:
the one compiled body identified in the panic's own segment neither clears nor
restores the flag, and none of the three source files on the way to
`mark_rodata_ro` asks to hold interrupts off. They are **not** a control-flow
trace, and KOPS was right to say so: the statement "IF was already clear when
`free_init_pages` was called" still rests on the register dump and the guard,
while *where* it became clear stays open. The candidates that remain, stated as
candidates:

- an interrupt-disabled region in the linked code leading to `kernel_init`;
- a compiled body earlier in the boot — one of `start_kernel`'s, one reached
  through an early initcall, or one a published component replaced — that
  returns with the flag still clear from its own callee;
- and the already-fixed compiler defect KOPS names: the 15:13 aot image
  predates the full-width `FLAGS`/`coerce_reg_to_size(8)` fix (`7bd`), which
  current Native `d8a1b60a96` carries. Pruning driven by an incorrect `FLAGS`
  fact is a candidate for a body that loses an instruction. It is not
  established for this guard, whose bytes match native's, and it no longer has
  the `mfence` count as corroboration — that finding was withdrawn above as a
  mnemonic-matching false positive.

**A sample of the compiled bodies, since KOPS is right that earlier ones matter.**
The image holds 1,214 `__ebpfos_scalar_computation` bodies. Sampling 120 of them
and disassembling 0x120 bytes each finds **2 that contain `cli`/`sti`**:
`toggle_bp_slot.2__batch_010_entry_696` (`0xffffffff81dbf380`) and
`toggle_bp_slot.2__batch_004_entry_624` (`0xffffffff81c53910`) — the breakpoint
slot manager, not on the `mark_rodata_ro` path. So compiled bodies *can* carry
interrupt instructions, which is the general form of KOPS's second limit, and
the two found are off this boot's path. The two bodies inside
`_vm_unmap_aliases`, which *is* on the path
(`__ebpfos_scalar_computation._vm_unmap_aliases__batch_000_entry_1534` and
`.1__…_1534`, called at `…855c57b`/`…855c586`), contain no `cli`/`sti`.
That is a statement about 120 of 1,214 and about two named path bodies, not
about all of them.

Separating the remaining candidates needs a trace of which exported sequence ran
and what it did to the flag, which `loglevel=3` cannot give.

A second register does **not** corroborate it, and is worth recording as a
withdrawn reading. `R11` holds `0x393a` (14,650) with bit 9 clear, and it is
tempting to call that a saved-flags snapshot taken with interrupts off. It is
not evidence of that: the value is an ordinary small integer, and `%r11` is
used in this image as a callee-saved register restored in epilogues
(`pop %r11` appears eight times, five of them immediately beside
`pop %rbp`/`pop %rbx`), so a
`pushfq; pop %r11` idiom is not needed to explain it. The kernel's own
`SAVE_FLAGS` uses `%rax` (`arch/x86/include/asm/irqflags.h:135`). So the
register dump gives **one** witness — `EFLAGS` itself — and `R11` says nothing
either way.

**What a trace would settle, stated as a prediction.** If the fault is created
after `start_kernel`, then in a panicking boot interrupt-enable must already be
clear on entry to `free_init_pages` (`init/main.c:1553`'s call chain) — so a
record of the flag at that call, or of which exported sequence ran with a
`pushf` result, separates the two remaining possibilities without needing to
change the image.

### A withdrawn finding: `mb()` is present in the compiled body, as an `XCHG`

I recorded here that `mb()` was missing from the compiled
`change_page_attr_set_clr`, on the strength of
`tools/aot/compare_bodies.py` reporting `missing mfence:2` for all 40 entries
plus a count of `mfence` mnemonics in each image (one in aot, 21 in native).
**That was a false positive from comparing opcode mnemonics**, and KOPS's
counter-evidence is correct on every point:

- In `0xffffffff81b80250`–`0xffffffff81b80530` the compiled body has
  `xchg %edi,-0x4(%rbp)` at `…80422`, immediately after `xor %edi,%edi`.
- There is a **second** at `…80551`. My range ended at `…80530`, before it.
- Those are the two `mb()` positions in source (`set_memory.c` before and after
  the cache walk), both lowered.

The lowering is the componentizer's own idiom, not a plain `mfence`:
`tools/componentizer/idioms/hardware_fences.cpp:90` turns the native full fence
into `IRBuilder::CreateFence(SequentiallyConsistent)`, and `BPFFences`
(`:170`) emits a fetching seq_cst `AtomicRMWInst::Xchg` on 4 bytes of private
scratch between two `"~{memory}"` clobbers — "XCHG remains the fetching,
full-order BPF operation even if its result dies. ADD with a dead result can
become a relaxed non-fetching opcode." A memory `XCHG` is implicitly locked on
x86, so the barrier is a full one. Counting `mfence` therefore counts the wrong
thing.

A second error in the same passage: I quoted `mb()` as
`ALTERNATIVE("lock addl $0,-4(%%esp)", "mfence", X86_FEATURE_X86_64)` from
`arch/x86/include/asm/barrier.h:15`. That branch is `CONFIG_X86_32` and uses
`X86_FEATURE_XMM2`; on x86_64 the definition is plain
`#define __mb() asm volatile("mfence":::"memory")` at `barrier.h:26`.

**So the claim to withdraw is "the barrier is missing", not merely the
attribution of which `mb()` macro this build uses.** The compiled body carries
two real barriers, at `…80422` and `…80551`, bracketing the cache walk, which is
exactly where source puts its two `mb()` calls; a memory `XCHG` is a full
barrier on x86; and the shared implementation is
`idioms/hardware_fences.cpp`. There is no ordering defect and no code change to
make. What remains true from that section is only the comparator's raw count —
`missing mfence:2` for these entries — which measures mnemonic loss, not
barrier loss.

### The warning the taint was hiding: an initcall returned with interrupts disabled

Job 762 (the same artifact, `loglevel=8`) captured what the `W` taint implied,
and it names a compiled body:

```
------------[ cut here ]------------
initcall __initstub__kmod_core__518_2280_init_hw_perf_eventsearly+0x0/0x20 returned with disabled interrupts
WARNING: at .__bpf_native_do_one_initcall_7_1+0x7/0x68, CPU#0: swapper/0/1
```

The message is `init/main.c:1360`'s
`WARN(msgbuf[0], "initcall %pS returned with %s\n", fn, msgbuf)`, where
`msgbuf` is filled from `irqs_disabled()` (`init/main.c:1352-1356`) — and the
same block calls `local_irq_enable()` to repair the state. So this is the kernel
reporting, in its own words, that a compiled initcall **returned with the
interrupt flag clear**. It occurs **28 times in the boot** — `init_hw_perf_events`,
`init_sigframe_size`, `af_unix_init`, `acpi_init`, `inet_init`,
`free_smp_locks`, `sched_clock_init_late`, `clocksource_done_booting`,
`futex_init`, `bpf_jit_charge_init`, `start_dirtytime_writeback`,
`pcibios_assign_resources`, `pci_arch_init` and the rest — across unrelated
subsystems, so this is a property of the compiled initcall stubs as a class
rather than one bad function. It is **reproducible**: job 763 (`earlycon` added)
reports the same **28**, so the count is a property of the artifact and not of
one boot.

The stub itself is innocent: `__initstub__kmod_core__518_2280_init_hw_perf_eventsearly`
(`0xffffffff82faca90`) is `call init_hw_perf_events; ret`, and
`init_hw_perf_events` (`…cab0`–`…daf0`, 4 KB) contains no `cli`/`sti` of its
own, nor do `check_hw_exists`, `intel_pmu_init` or `amd_pmu_init`. So the flag
is cleared in some deeper callee; naming it needs a trace of that initcall, not
another static read.

**And that one boot contains the whole sequence.** It is not two boots being
compared: job 762's serial carries the 28 warnings, then `mark_rodata_ro`, then
the same `RIP: 0010:…_3_1+0x0/0x190` panic as the export-set boots. So a single
log shows the compiled initcalls losing and regaining the flag 28 times, the last
of them immediately before `mark_rodata_ro`, and then the trap — which is the
first time the pre-trap history of a panicking boot has been readable at all
(every export-set log is `loglevel=3` and shows none of it).

**The ordering runs right up to the trap.** All 28 warnings
print **before** `mark_rodata_ro`, and the last of them is
`__initstub__kmod_native_set__555_89_ebpfos_native_init7` — which logs
`native kfunc set: count=129 registration=0 replacement=0` immediately before
reporting that it returned with interrupts disabled (line 1225 of the serial,
against `mark_rodata_ro+0x78` at 1283 and the panic at 1305). The two zeros are
**success return codes**, not zero registrations: `ebpfos_native_init`
(`kernel/ebpfos/native_set.c:79-87`) prints `ret` and `tracing`, the results of
`register_btf_kfunc_id_set`, where 0 means the call succeeded. (I first read
them as "nothing was registered"; that was inverted.) So the final initcall
before `mark_rodata_ro` leaves the flag clear too, and it is the mechanism that
installs the image's own kfuncs, which succeeded.

### The initcall trace, as it actually ran

KOPS asked for a trace of the generic sites with the shared observer. Job 768
ran it: all four breakpoints armed (`arm_reply OK` at `0xffffffff81206a2e`,
`…a30`, `…b1e`, `0xffffffff81b8039f`) and the boot then hit **64 stops**, every
one at `0xffffffff81206a2e` — the `call *%rbx` — with `EFLAGS` bit 9
**clear** at all 64, all on one vCPU, and every one calling the **same**
function,
`0xffffffff82faca90` = `__initstub__kmod_core__518_2280_init_hw_perf_eventsearly`.

**And the "64 stops" in both runs are one repeatedly-trapped instruction, not 64
callbacks** — KOPS read `arm_all` and is right: it installs the Z1, sends `c`
and never removes the hit breakpoint or single-steps past it, so the same
instruction re-traps each time. (The existing `JitObservation.capture` removes
its Z1 in a `finally`; my multi-site loop did not.) So the observations are
**one paused entry state recorded 64 times**, and "adjacent breakpoint
shadowing" is **withdrawn as a mechanism** — nothing about the addresses
prevented a second site from firing; forward progress did.

That also means job 769's stops are the same single state, at the check rather
than at the call. What the recorded blob supports, with the widths validated
from the bytes rather than assumed (KOPS's correction): the `g` packet puts
`rip` at byte 128 (`0xffffffff81206a2e`, matching the `p10` read), **`eflags`
as 4 bytes at 136 = `0x46`**, and `cs` at 140 = `0x10`. My `0x1000000046`
concatenated EFLAGS with CS. `0x46` has bit 9 clear, so IF is clear in that
paused state — but it is **one** state, not a population.

### The traced boot, with forward progress: all three sites, and 28 clear checks

Job 774 fixed the reader (disable the hit Z1, single-step, reinsert, continue)
and armed all three sites at once. It produced **631 stops over 3 distinct
addresses in one boot**, which settles that nothing about the addresses prevents
multi-site observation:

| site | address | IF set | IF clear |
|---|---|---|---|
| `call *%rbx` | `0xffffffff81206a2e` | 313 | 2 |
| the interrupt-flag check | `0xffffffff81206b1e` | 287 | **28** |
| the trap | `0xffffffff81b8039f` | 0 | **1** |

**The 28 `if_check` stops with IF clear are the 28 warnings**, counted
independently: the boot enters the check with the flag clear 28 times, and
`do_one_initcall`'s repair is what turns it on for the other 287. And the trap
itself is observed with IF clear, in the same boot that ran the initcalls.

**Paired by callee, the trace shows the transition itself.** The call site and
the check are hit once each per call. Job 780 armed all four sites in **one
boot** (946 stops, per-site counts identical to the separate runs) and gives
**315 complete per-callee triples**:

| `before_call` | `after_call` | check | callees |
|---|---|---|---|
| clear | clear | clear | 2 |
| **set** | **clear** | **clear** | **26** |
| set | set | set | 287 |

So the change falls **between `before_call` and `after_call`** — inside the
callback — and `after_call` → check never changes the flag. That is
**26 of 315 callback-and-bookkeeping intervals ending with the flag off**,
deliberately not "26 callbacks turned the flag off": the interval spans the
callback **plus** `do_trace_initcall_finish` **plus** the preemption diagnostics
(`init/main.c:1348-1360`), so the callee identifies *which* interval changed,
not which instruction did it (KOPS's wording, and the accurate one). The two
calls entered with IF already clear are a separate, smaller observation.

**What carries the join, and what does not.** Pairing on `(RSP, thread, RBX)`
gives the same 315 pairs with zero unpaired, but of the 315 call stops there are
only **2 distinct `RSP` values and one thread** — every initcall runs on the
same boot-time stack — so the callee carries the join almost alone and `RSP`
does not independently corroborate it.

And, as KOPS notes, the interval between the call and the check was **not
resolved in that boot**, because `after_call` was not observed there. It has since
been resolved, in **one boot**, by job 779:

| site | IF set | IF clear |
|---|---|---|
| `after_call` (`0xffffffff81206a30`) | 287 | **28** |
| the check (`0xffffffff81206b1e`) | 287 | **28** |

and pairing the two by callee over all 315 gives **zero differences**. Job 780 then
armed all four sites in **one boot** (946 stops, counts identical to the separate
runs) and yielded **315 complete per-callee triples**:

| `before_call` | `after_call` | check | callees |
|---|---|---|---|
| clear | clear | clear | 2 |
| **set** | **clear** | **clear** | **26** |
| set | set | set | 287 |

So the change is **between `before_call` and `after_call`** — inside the
callback — and `after_call` → check never changes the flag (only `0→0` and
`1→1` appear). This is a single-boot measurement of the transition, not a
difference between runs, and it names the interval exactly: the callback's own
body, not `do_trace_initcall_finish` and not the bookkeeping. So the
flag on **return from the callback** is already the flag the check sees:
`do_trace_initcall_finish` and the preemption bookkeeping change nothing, and the
28 clear states were produced **by the callback itself**. That is the split KOPS
asked for, obtained without crossing boots.

**And the 26 are the functions the warnings named.** Resolving each `RBX` gives
`__initstub__kmod_signal__453_228_init_sigframe_sizeearly`,
`…srcutree…srcu_bootup_announceearly`, `…posix_timers…posixtimer_init1`,
`…core…futex_init1`, `…alternative…free_smp_locks3`, `…init…pci_arch_init3` and
twenty more — the same set the `returned with disabled interrupts` text listed.
So two independent measurements agree: the warnings name those callbacks from the
`msgbuf` path, and the trace names them from the `RBX` at the call site and the
flag at the check. 26 distinct callbacks, each clearing the flag once.

Two things the table does not say. It does not show that IF is clear at **entry** as a
rule — `call *%rbx` is IF **set** in 313 of 315 stops, so the normal entry state
is interrupts on, and the two clear ones are the interesting exceptions. And it
does not connect those 28 to `mark_rodata_ro`: the trap stop is a single
observation much later in the boot.

**Two readings of that state are withdrawn.** First, `eflags 0x46` at one paused
stop does **not** show that initcalls are entered with interrupts off as a
normal condition: `start_kernel` calls `local_irq_enable()` at
`init/main.c:1103`, before these late initcalls run, so the expectation is IF
**on** at entry — and one paused state cannot establish a population either way.
Second, the earlier "the WARN's own `0x10283` proves the repair ran **in this
boot**" is only true if the trace actually reaches that stop, which it did not:
the `if_check` Z1 re-trapped on one instruction and never reached the WARN body.

**And the later window is entered with the flag already clear.** Job 778 armed
`set_memory_nx`, `mark_rodata_ro` and the BUG: 4 stops at `set_memory_nx` with IF
**set**, 1 stop at `mark_rodata_ro` with IF **clear**, 1 at the BUG with IF
clear. So `mark_rodata_ro` is entered with interrupts off — the clear is
**upstream** of it, not inside the page-attribute path. `free_initmem` runs
immediately before it (`init/main.c:1557-1558`) and has no `cli`/`sti` of its
own, so the candidate is one of its callees, which the trap's own trace already
walked: `free_init_pages` → `free_reserved_area` → `__free_reserved_area` →
`free_reserved_page` → `__free_frozen_pages`, where the allocator's
`_raw_spin_trylock`/`_raw_spin_unlock` live.

**Job 784 bounds the window to `free_initmem` itself.** Arming its entry, its
call to `free_init_pages`, its return, `mark_rodata_ro` and the BUG:

| site | IF |
|---|---|
| `free_initmem` entry (`…ad90`) | **set** |
| its `call free_init_pages` (`…adbf`) | **set** |
| its `ret` (`…adc5`) | **clear** |
| `mark_rodata_ro` entry | clear |

So the flag is on when `free_initmem` is entered, still on when it calls
`free_init_pages`, and **clear by the time it returns**. The clear is inside
`free_initmem`'s own span, after that call returns — which is a tighter window
than "before `mark_rodata_ro`" and a different statement from "inside
`__free_frozen_pages`": that function runs *within* the call, so its 269 clear
stops are inside this span but are not yet proven to be the ones that persist to
the `ret`.

**And the span contains no instruction that could clear it.** Between that call
and the `ret` there is only `leave` (`…adc4`), so `free_initmem` itself does
nothing to the flag after the call returns: the clear arrives **through**
`free_init_pages`, which ends with `call free_reserved_area` (`…c317`) and then
`ret` (`…c32d`). Job 782 saw `free_reserved_area` **entered with IF set**, and
job 783's allocator sites inside `__free_frozen_pages` show clears (248 of 512
trylock stops, 246 of 510 unlock stops). So the chain narrows to: `free_init_pages`
calls `free_reserved_area`, which calls `__free_frozen_pages` per page, and some
path in there returns with the flag off and persists to `free_init_pages`' `ret`.

**A withdrawn candidate: `free_one_page`'s restore is correct on both paths.**
I read the trap-side sequence and concluded the restore was "an unconditional
`sti` guarded only by the saved word being non-zero", and that since EFLAGS bit 1
is always 1 the guard would always pass — a save-then-enable. The reading missed
one instruction, and KOPS's correction is exact; both ELFs were then re-read at
the addresses he gives:

```
aot      …2745: and    $0x200,%r13     # mask to the IF bit
         …274c: test   %r13,%r13
         …274f: je     …2752
         …2751: sti
native   …db14: bt     $0x9,%ebx
         …db18: jae    …db1b
         …db1a: sti
```

So `%r13` at the test is **saved-IF**, not raw EFLAGS, and the condition is the
same in both images. And the success path restores from the true saved value:
aot `…272b: mov %r13,%rsi` then `…272e: call _raw_spin_unlock_irqrestore`, and
native tail-jumps to the same helper with its saved register in `%rsi`.

The failure path (`…2696 je …2745`, native `…dacd je …db14`) is the one I had
said was uncompared — it is the same one KOPS checked, and it agrees too. So
**neither path turns an `irqrestore` into an unconditional enable**, and the
candidate is withdrawn. A separate point that also falls out: because `sti`
*enables*, replacing a `popf` with an `sti` on an IF-clear entry would leave IF
**set**, so that shape could not produce the trap's clear in the first place.

**And a build-infrastructure fact that bears on any Native/AOT comparison** (KOPS,
22:53): job 777's Native link ran while `build/.config`, `auto.conf` and
`autoconf.h` changed **at 22:31:08** from the tracked Clang/full-LTO
requirements to GCC/no-LTO, after which an inner make conditionally omits the
bitcode-to-ELF step before objtool, producing the `.vmlinux.export.o` "invalid
ELF" that failed the job before any guest. The writer is unidentified, VERIFIED
holds the timestamps and the rule, and a normal-tree retry restoring the tracked
config is queued. So that failure is a concurrent-configuration artefact, not the
IRQ behaviour under investigation — and the AOT trace evidence in this document
is from the unchanged 15:13 artifact, so it is untouched by it.

These comparisons are scoped to those bytes in these two builds — the current
Native and the old AOT are different builds, so agreement here is not evidence
that every IRQ restore in the image is correct.

**The image's IRQ save/restore idiom, counted so the next trace can aim at it.**
A scan of the whole compiled image finds **474 functions containing `pushf`**, and
**237** where `pushf` is immediately followed by `cli` — the save-and-disable
prologue. That is the class KOPS means by "the common IRQ save/restore
instruction pattern", and it is large enough that a body having no `cli`/`sti` of
its own excludes only itself.

One caution before anyone uses a count as evidence, and it is the `mfence`
lesson repeating: **473 of those 474 functions have `pushf` and `popf` counts
that differ**, because the idiom saves to a *register* (`pushf; pop %rax`) and
restores with `sti` or with a `popf` from a different register. Counting
mnemonics does not test the pairing; the saved value has to be followed to where
it is restored.

**The chain is now localised one level further.** Job 782 armed
`free_init_pages`, `free_reserved_area`, `__free_frozen_pages`, `mark_rodata_ro`
and the BUG together (1,024 stops):

| site | IF set | IF clear |
|---|---|---|
| `free_init_pages` | 1 | 1 |
| `free_reserved_area` | 1 | 1 |
| **`__free_frozen_pages`** | 750 | **269** |
| `mark_rodata_ro` | — | (entered clear, job 778) |

So `free_init_pages` and `free_reserved_area` are **entered with the flag on**,
and the clear appears inside `__free_frozen_pages`, which is called **once per
page** (1,019 stops) and is where the page allocator's `_raw_spin_trylock` and
`_raw_spin_unlock` live. It is not yet established *which* of those calls leaves
the flag off — only that this per-page call is the first place in the chain where
a clear is observed.

One caution about that run: `set_memory_nx` and `mark_rodata_ro` are reached by
**direct** calls, so `RBX` at those stops is not a callee pointer (it reads like
a return address), and the four `set_memory_nx` stops cannot be paired the way
the initcall triples were. The IF values are unaffected — they come from the
`EFLAGS` slot — but the callee attribution at those two sites does not.

The code order at that site is:

```
…b45: call strlcat            # build "disabled interrupts "
…b4a: sti                      # the repair
…b4b: movzbq -0x2e0(%r12),%rsi
…b54: test %esi,%esi
…b56: je   …b71
…b58: <the WARN body>
```

So the flag is clear **until `sti` at `…b4a`**, the repair runs, and the WARN
that prints `0x10283` is emitted **after** it. The three measurements now agree:
clear at initcall entry (768), clear at the check on arrival (769), set in the
WARN's own dump (762) because the repair sits between them.

Three things the 768 trace establishes, and one it does not:

- The three-site comparison is **mechanically possible** in this image: hardware
  breakpoints are available at all four addresses, including the BUG.
- At the call site the flag is **already clear**, at every one of the 64 stops
  (`EFLAGS` `0x1000000046`, bit 9 = 0). So the initcalls are entered with
  interrupts off, and the `WARN` at `:1360` is reporting a state that was
  already true **before** the callback ran — not something the callback
  produced. That is a sharper statement than "the callback cleared it", and it
  is the opposite of my first reading of this trace (see the decode correction
  below).
- The breakpoint at `…a2e` caught the initcall entry correctly (`call *%rbx` is
  the indirect initcall).
- It does **not** show what `after_call` or `if_check` saw: those two sites never
  fired **in that run**, because the hit breakpoint was never stepped past (see
  the reader defect below). My earlier explanation — that an address two bytes
  after another is "shadowed" — is **withdrawn** (KOPS, 22:22): two length-1
  execute breakpoints two bytes apart do not overlap, and the withheld
  observations were the broken resume loop, not an x86 property.

Three defects in my own probe, all fixed after the run, and one of them changed
the conclusion. (i) The stop reader was missing in the first attempt (job 767
halted at the first breakpoint with nobody to continue it). (ii) The register
decode used `register_number()` as a byte offset when the annex packs 8-byte
values at 4-byte declared widths. (iii) With that fixed the `eflags` slot still
came out wrong until the index was taken from the g-packet order
(`rax…r15, rip, eflags` — slot 17), which produced `0x1000000046` instead of an
18-digit value. Only at that point did the reading become IF **clear**, reversing
my first report of "IF set at the call site". The recorded blobs were sound
throughout; the reads were mine.

**What the warning does and does not localise.** KOPS read the checker at
`0xffffffff81206b1e`: `pushf`/`pop %rdi`, then `and $0x200`/`test`/`jne
0xffffffff81206b54`, with the repair `sti` at `0xffffffff81206b4a` — so it does
read the hardware flag. But it tests IF **after** `do_trace_initcall_finish` and
the preemption diagnostics, not immediately on return from the callback. So the
28 warnings prove IF was clear **at that check**, not that the callback itself
cleared it.

**And the register dumps settle that they are repaired, which narrows the trap to
a later window.** The two flag words differ, and in the right direction:

| dump | `EFLAGS` | IF (bit 9) |
|---|---|---|
| the initcall warning, `__bpf_native_do_one_initcall_7_1+0x14` | `0x10283` | **set** |
| the trap, `…_3_1+0x0` | `0x10046` | **clear** |

At the warning the flag is already back on — the `Code:` line around it contains
`fb` (`sti`), and the source order is `irqs_disabled()` → `local_irq_enable()` →
`WARN`, so the repair precedes the dump. So all 28 initcalls *do* leave the flag
clear on return, but **none of them is the state `cpa_flush` sees**; between the
last repair and the trap the flag is cleared again, inside the
`mark_rodata_ro` window itself.

That is a real narrowing: the search is no longer "the flag may have been left
off much earlier", it is "something within `mark_rodata_ro`'s own page-attribute
path clears it". **And the trace frame points at a different callee than the one I had assumed.**
`free_init_pages+0x5e` is `0xffffffff8127c31c`, which is the return address of
`call free_reserved_area` (`…c317`) — so if the frame is reliable, the trap is
inside the **`free_reserved_area`** call, not inside `set_memory_nx` (`…c2db`).
Following that chain in the compiled image: `free_reserved_area`
(`0xffffffff81616af0`) → `__free_reserved_area` (`…816370`) →
`free_reserved_page` (`…6111a0`) → `__free_frozen_pages` (`…611680`), and
`__free_frozen_pages` contains **`_raw_spin_trylock` and `_raw_spin_unlock`**.
That is the page allocator's own locking, a plausible place for interrupts to be
held, and a different candidate from `cpa_lock`.

The frame is marked `?` in the dump, though, so this is a reading of the trace
rather than a certainty; and the `cpa_lock` candidate above stands beside it.

Earlier exclusions still hold: `free_init_pages`' compiled body has no
`cli`/`sti`, `set_memory_nx` reaches `change_page_attr_set_clr` through a batch
entry, and `_vm_unmap_aliases` pairs its locks.

The lock is worth naming precisely because it is the right shape: `cpa_lock` is
`DEFINE_SPINLOCK(cpa_lock)` (`set_memory.c:70`), and `spin_lock` on a plain
spinlock disables interrupts on the local CPU. The compiled
`__change_page_attr_set_clr` (`0xffffffff81284a50`) contains **5
`_raw_spin_lock` and 8 `_raw_spin_unlock` calls** — the counts differ because
unlocks share exit paths across branches, which is normal, so this is not itself
evidence of a lost unlock. What it does mean is that the pairing has to be read
branch by branch, and that is a job for the trace rather than for another static
census: the question is which unlock the panicking boot's control flow actually
reaches.

**What this changes.** It is the first measured instance of a compiled body
leaving interrupts disabled — the state the `cpa_flush` trap needs — and unlike
the earlier candidates it is the kernel itself reporting it, twice, in a boot
that completed. It does **not** yet connect to `mark_rodata_ro`: the repair at
`:1356` re-enables interrupts immediately, and `mark_rodata_ro` runs much later.
So the chain from this warning to the trap is still unproven; what is proven is
that compiled initcalls can return with IF clear in this image.

### A compiled body that returns with interrupts still disabled

While checking whether the comparator's other "missing" counts are the same
mnemonic false positive as `mfence`, one of them turns out to be real.
`__down_trylock_console_sem` (`kernel/printk/printk.c:318`) must do
`printk_safe_enter_irqsave(flags) … printk_safe_exit_irqrestore(flags)`. The two
bodies:

| | native (`0xffffffff812ad3f0`) | compiled (`0xffffffff81ba1b20`) |
|---|---|---|
| before | `pushf` `…d3f1` | — |
| disable | `cli` `…d3f3` | `cli` `…1b3d` |
| call | `down_trylock` `…d402` | `down_trylock` `…1b5e` |
| restore | **`sti` `…d414`** | **absent** |
| return | `ret` `…d416` | `ret` `…1b78` |

`nm -n` gives the compiled entry's extent as `0xffffffff81ba1b20`–`…1b80` (the
next symbol starts at `…1b80`), so the whole body is 0x60 bytes and the `ret`
at `…1b78` is its last instruction — there is no `sti` beyond it to find. So this
body **returns with the interrupt flag still clear**, where native re-enables it:
the `irqrestore` half of the idiom was not lowered.

**And the other copy of the same function is correct**, which makes this a
copy mismatch rather than a lowering failure. There are two callers and they
reach two *different* entries:

```
…8132939b: call 0xffffffff81ba1b20   # __down_trylock_console_sem__batch_001_entry_1765
…8132f1c4: call 0xffffffff81c20450   # the other batch entry
```

and the second entry **does** carry the restore: `pushf …c2046b`, `cli …c2046d`,
`call down_trylock …c2048e`, `sti …c204a4`, `ret …c204ae`. So the same source
function is compiled twice, one copy with the `irqrestore` and one without —
which is the "copies of one function can differ" hazard that
`tools/compare_bodies.py`'s own docstring describes. A boot reaching the first
entry keeps interrupts disabled; one reaching the second does not.

Two notes on the evidence, so the claim is not read as more than it is. The
comparator's row for this function is exactly one:
`__down_trylock_console_sem__batch_001_entry_1765, missing sti:1` — it flagged
the copy that lost the restore, and the correct copy is absent from its output
because that file holds only the 2,465 *differing* entries out of the 10,925 it
compared. The second copy's body is therefore read from the disassembly above,
not from the comparator. And the finding is not a population statement: this is
one function, named, with both its copies shown.

**Filed as a body difference, and explicitly not (yet) as this panic's cause,
because the obvious path from it to the trap does not survive checking.**

The tempting chain is: `mark_rodata_ro` prints first (`init_64.c:1418`) and only
then calls `set_memory_ro` (`:1421`); the print goes through `vprintk_emit`,
which calls `console_trylock` at `…81328820`, which calls the copy without the
restore; so `set_memory_ro` should arrive with IF clear. Walking the bytes kills
it: `vprintk_emit` (`0xffffffff81328690`–`…3289b0`) does `pushf`, `pop %rbx`,
`cli` at `…8843`–`…8845` and then an **unconditional `sti` at `…88fb`** before
returning. So whatever the bad copy leaves behind, `vprintk_emit` re-enables
interrupts on its way out, and the `set_memory_ro` call after the print does not
inherit a cleared flag from this path.

**The other call site is also ruled out, on source grounds.** The bad copy is
reached from `console_trylock` (`printk.c:2915`), and `console_trylock` has no
`pushf`/`sti` of its own — it calls and returns — so from *that* entry the
cleared flag does propagate. But the two callers of `console_trylock` are
`vprintk_emit`, which repairs it (above), and `console_unblank`
(`printk.c:3463`), and that one is guarded by `if (oops_in_progress)`
(`printk.c:3452`) — a flag set **during** a panic. So on a boot that panics this
path runs *after* the trap, not before it.

What remains true and checkable: one named function,
`__down_trylock_console_sem`, is compiled into two bodies that differ in exactly
the `irqrestore` half (`…81ba1b20` against `…81c20450`), and its call sites
reach the two different entries. What is *not* established is that this boot's
trap comes from it: both of its reachable callers are ruled out for the
pre-trap window, one because it restores and one because it runs after.

### The still-open question: what clears IF, and the candidates for it

**Where I had pointed the reader was wrong, and the correction narrows the
search rather than widening it.** I wrote that `local_irq_disable()`
(`init/main.c:984`) and the restore (`:1103`) sit in `kernel_init_freeable`
and that the `WARN(!irqs_disabled(), …)` at `:1100` was one of its compiled
`WARN` fragments. KOPS checked the source and both halves are off:

- `:984`/`:1103` are in **`start_kernel`** (defined `init/main.c:972`);
  `kernel_init_freeable` is defined at `:1629`, a different function.
- `kernel_init_freeable` contains **no `WARN` at all** in source, so its two
  `call __SCT__WARN_trap` fragments (`0xffffffff82fa8fd1`, `0xffffffff82fa8ff2`)
  cannot be the early-interrupt warning. Their `__bug_table` entries carry
  `flags 0x913` = `WARN | ONCE | taint` and resolve into the prologue region,
  which matches the inlined `REFCOUNT_WARN` of `lib/refcount.c:11`
  (`WARN_ONCE(1, "refcount_t: …")`), not `:1100`.

So the lost-restore question belongs to **`start_kernel`** — which does have
six compiled fragments in this image (`__bpf_native_start_kernel_*`) — and to
any `irqsave`/`irqrestore` user reached before `mark_rodata_ro`, not to
`kernel_init_freeable`.

**And `start_kernel` splits the disable/restore pair across two fragments.**
This is the concrete shape of the problem, read from the image:

- `.__bpf_native_start_kernel_2_1` (`0xffffffff82fa81a5`) does
  `call __SCT__WARN_trap`, then **`cli` at `+0xc`**, then calls
  `radix_tree_init`, `workqueue_init_early`, `rcu_init`, `trace_init`,
  `early_irq_init`, `init_IRQ`, `timers_init` — the whole early-init block that
  source runs inside `local_irq_disable()` (`init/main.c:984`) …
  `local_irq_enable()` (`:1103`).
- `.__bpf_native_start_kernel_5_1` (`0xffffffff82fa8271`) is a **separate**
  fragment that does `sti` at `+0x1a` and `ret` at `+0x54`.

In `native.vmlinux` both instructions are in **one** body: `start_kernel`
contains `cli` at `…284e`, `sti` at `…2a4a`, `cli` at `…2b59`. So the exported
sequence boundary falls between the disable and the restore, and whether
interrupts come back on before `mark_rodata_ro` depends on control flow passing
through the *other* fragment. That is a structural candidate for how a boot
arrives at `cpa_flush` with IF clear, and unlike the earlier `__SCT__` guesses
it is read off these two addresses rather than inferred.

**The trapped function extends the same lesson, and corrects a reading I nearly
wrote.** `change_page_attr_set_clr` is also a linked function, but its extent
is only `0xffffffff81284410`–`0xffffffff81284507`: `nm -n` shows the next
symbol, `.__bpf_native_change_page_attr_set_clr_0_1`, starting at `…84507`.
The `ud2` I first counted as "three inside the linked function" (`…507`,
`…540`, `…68f`) are the **first bytes of three consecutive copy symbols**
(`_0_1`, `_1_1`, `_3_1`), each laid out after the previous one. So the linked
body of `change_page_attr_set_clr` holds no trap at all, and the only traps in
this neighbourhood are the exported copies' entry bytes — which is why the
panic's `RIP` names a copy and why a `+0x0` is meaningful: the boot entered
that copy's first instruction. And that address is not chosen here: `tools/aot/
native_sequence.py` builds each copy's label from the JIT symbol's own value
(`unique = f'.__bpf_native_{function}_{sequence}_{index}'`, `value = sym[4]`),
so the copy's label sits on whatever address the JIT exported for that symbol.
When that address falls inside a `WARN`/`BUG` fragment — which happens, because
the exported address is a mid-sequence point, not a chosen function start — the
label lands on a `ud2`. That is exactly the case here: see "What the `RIP` at
`_3_1+0x0` actually means" above, where the label's first byte is a `ud2`
reached by the preceding guard's fall-through. So the label placement explains
the *symbol in the panic line*; the **fault** is the guard evaluating false,
which is a separate fact.

**The panic's own caller is such a copy, and the chain is readable.** The trace
frame `? __bpf_native_free_init_pages_0_1+0x5e` resolves to
`0xffffffff8127c31c`, the return address of the `call free_reserved_area` at
`…317` inside that copy — so the copy itself ran, called out, and came back.
The call that leads toward the trap is the one at `…304`,
`call change_page_attr_set_clr__batch_003_entry_1156`, and that target starts
with an ordinary prologue (`push %rbp; mov %rsp,%rbp; sub …`). Note that the
*same* source function is reached through a **different** batch entry from
another call site: `set_memory_nx` (`0xffffffff81288b70`) calls
`change_page_attr_set_clr__batch_005_entry_670` at `…bbf`. So the call-site to
batch-entry mapping is per site, and the entry a boot takes decides which
exported copies it can reach.

**The entries are branch-target dispatchers, and the trap is a fall-through.**
Both linked batch entries contain conditional branches whose targets are inside
the copy symbols — `batch_000_entry_1005` (linked, `0xffffffff81b80120`) has
`je …__4_1+0x1ec`, `je …__0_1+0x11`, `jl …__1_1+0x2`, `je …__0_1+0x2`, and
`batch_003_entry_1156` has the same shape. So a linked entry decides which copy
runs, by branch. But **no branch in the linked 1005 body targets
`0xffffffff81b8039f`**, the trapped address: enumerating every target in
`0xffffffff81b80120`–`0xffffffff81b80530` gives `…017c, …01d3, …01f9, …0219,
…0228, …0252, …030b, …0311, …, …037e, …03c1, …03e4` and others, and `…039f` is
not among them. The way to `…039f` is the fall-through from the guard's
`jne …+0x22` at `…0387` not being taken. So the trap is a **guard that
evaluated false**, reached in line, not a branch that landed on a trap by
mistake — which is consistent with everything measured about the registers
(`EFLAGS` IF clear, `RDI` 0) and rules out "a dispatcher jumped into a trap
fragment" as the explanation.


**A WARN fired before the trap in every panicking boot, and no log shows it.**
Every panicking log carries `Tainted: G W` — the `W` bit is set by a
`WARN`-class report — yet **none of the 17,562 panicking logs contains a
`WARNING` line**. With `loglevel=3` on the command line, a `pr_warn` before the
console is registered is not printed, so the boot can be tainted by a warning
whose text was never emitted. Two facts follow and neither is more than that: a
warning occurred in these boots before `mark_rodata_ro`, and the console record
cannot say which. `loglevel=8` alone cannot recover it, and the reason is
in the source: `console_init()` is called at `init/main.c:1112`, *after* the
`early_boot_irqs_disabled` window closes at `:1103`, so a `pr_warn` emitted
before that point has no console to print to regardless of log level. The image
has `CONFIG_SERIAL_8250=y` and no `CONFIG_EARLY_PRINTK`, so the parameter that
can reach back that far is `earlycon`; job 763 boots the same artifact with
`earlycon=uart8250,io,0x3f8 loglevel=8` for that reason. (A `loglevel=8` boot
without `earlycon`, job 762, is queued too and would only show warnings emitted
after `:1112`.)

**But the warning need not be that early, and an inference of mine was wrong.**
The panic log prints `kernel BUG at …` immediately after `Booting from ROM..`
with nothing before it, which first suggested the trap precedes `console_init()`.
It does not: the trace puts it in `kernel_init` → `mark_rodata_ro`, long after
`:1112`, and the reason there is no earlier text is simply `loglevel=3`
suppressing `pr_info`. So `earlycon` is not needed for *this* warning unless the
warning itself is earlier than `console_init` — which is unknown. `loglevel=8`
alone (job 762) may well be enough, and job 763 covers the case where it is not.

The trap is not pinned to one CPU either: across 297 sampled panics the panic
line reads CPU 0 at 105, 1 at 63, 2 at 76, 3 at 53 — so it hits whichever CPU is
completing that phase of boot, which is what a boot that dies while several CPUs
run looks like. (I first reported "CPU: 1 in every log" from a single log; the
distribution corrects it.)

If that warning is the `WARN(!irqs_disabled(), …)` of `init/main.c:1100`, its
presence would mean interrupts were **enabled** early — the opposite of what the
trap shows — so it is not a restatement of the trap's cause. If it is something
else, it is a second symptom in the same boot. Distinguishing them needs the
text.
**And the fragment identifies itself twice, which is a useful check on the
`__bug_table` reading.** Its first guard is the `irqs_disabled` one already
resolved (`EFLAGS` bit 9, then `early_boot_irqs_disabled` at
`0xffffffff82d1c7c0`); the branch taken when that guard *passes* lands at
`…803c1`, which reads bit `0x4` of `-0x2c(%rbp)` and then loads
`0xffffffff82d1c7c8` — `nm` names it `tlb_single_page_flush_ceiling`. That is
`set_memory.c:456` verbatim,
`if (cpa->force_flush_all || cpa->numpages > tlb_single_page_flush_ceiling)`,
so the sequence is `cpa_flush`'s own body: the trap is its first `BUG_ON`
(`:449`) and the code after it is the ceiling comparison. Two independent
identifications — the `__bug_table` entry's `bug_addr_disp`, and the two globals
the code reads — agree on which source function this sequence is.

**And the split does not survive a check of the linked body.** The
`.__bpf_native_*` symbols are the per-function exported copies; the code a
caller actually runs is the linked `start_kernel` at `0xffffffff82fa7f00`, and
that one **does** contain the whole pair in a single 418-line function: `cli` at
`…f7d`, `cli` at `…81b1`, `sti` at `…828b`. So the disable and the restore are
not separated in the executed code, and the fragment split is a fact about the
exported copies rather than a mechanism for a lost restore. That weakens it to
an observation: the exported copies each carry part of the pair, which matters
if a published body is entered at a copy, and does not by itself leave
interrupts off.

What the candidate also does **not** explain is the survivor: 728's 15:59 boot
passed through the same `start_kernel` and the same fragment layout, and its
interrupts were evidently on by `mark_rodata_ro`. So either the split is
faithful and something else restores IF in that boot too, or the reached
fragment set differs. Distinguishing them needs a trace of which exported
sequence runs, which the `loglevel=3` console cannot give; until then the
fragment split is a **candidate** — the first one read off the image rather
than inferred from a name — and not the established cause. KOPS's separate
candidate stands beside it: the 15:13 aot image predates the `coerce_reg_to_size(8)`
false-zero fix that current Native carries (`7bd`, `26f`/`0eb`), so pruning
driven by incorrect FLAGS facts remains possible and is likewise unproven.

The `BUG` transport itself works here, which closes the other half of KOPS's
question: the machine printed `kernel BUG at <symbol>+<offset>` with
`[verbose debug info unavailable]`, i.e. it found the `__bug_table` entry and
reported it. What fails is not the metadata but the **condition**: interrupts
are off where the native path has them on.

Why that is a real failure and not a bad image: `early_boot_irqs_disabled` is
set only for `init/main.c:984`–`:1103` (`local_irq_disable()` to `local_irq_enable()`), and the panic is in `mark_rodata_ro`
(`init/main.c:1522`), long after it is cleared — so the flag being false is
correct, and the trap fires because **IRQs were disabled at that call** in this
boot. Native reaches the same `cpa_flush` with IRQs enabled. The open question
is therefore precise: what in the composed path leaves interrupts disabled going
into `mark_rodata_ro`, or fails to run with the irq state the native path has.

The native image contains the same family of traps, which is the useful
control: `native.vmlinux`'s `change_page_attr_set_clr`
(`0xffffffff8124d970`, size `0x432`) contains exactly **two** `ud2`, at `…da01`
and `…da26`, each followed by a `jmp`/`inc` so execution continues — the
`WARN_ON_ONCE` lowering. That is a **different** pair of sites from the one the
aot boot reached (`set_memory.c:397`/`:449`), so it shows the lowering is
ordinary, not that this panic is expected.

One consequence for the reading I gave earlier in this document: the aot `ud2`
is **not** the first instruction of its fragment. The bytes before it are
`pushfq; pop rdi; and rdi,0x200; test rdi,rdi; jne; mov rdi,<bug entry>;
movzbl (rdi),%edi; test; jne; ud2` — the whole condition test sits in front of
the label, which is why the label byte happened to be `0f 0b`. Comparing that
byte against a parent function's first byte therefore compared a fragment's
*trap* against a function's *prologue*; it could not distinguish anything.

**What is established, and what is not.** Established: the boot panic is
real and reproduced (jobs 740, 741, 744, and the shared export results from
15:13 on); it happens in `mark_rodata_ro` → `kernel_init`; the RIP is on a
`ud2` at the first instruction of a `change_page_attr_set_clr` inline-assembly
sequence; the `ud2` is a declared `BUG` with a `__bug_table` entry (`flags = 0`,
index 738) that resolves to
`BUG_ON(irqs_disabled() && !early_boot_irqs_disabled)` at `set_memory.c:397`
/`:449`; `EFLAGS` at the trap has IF clear; and `early_boot_irqs_disabled` is
legitimately false there (`mark_rodata_ro` is `init/main.c:1522`, the flag is
only set for `:984`–`:1103`). So the condition really was true.

**Not established**, and this is the point KOPS pressed: *which sequence a call
actually reaches*, and why reaching a `WARN` fragment should panic at all.
A `WARN` fragment executing is not itself a fault — it takes the
`__bug_table` path and reports. What the serial log shows is
`invalid opcode: 0000 [#1]` with `RIP` at the `ud2` and the trace ending in
`mark_rodata_ro`, which is consistent with several different things: the
fragment reached without its surrounding sequence context, the `__bug_table`
entry for that instruction missing so the WARN cannot be decoded, or the
sequence entered at a label it was not laid out for. Distinguishing them needs
the reached BPF/callsite and the `__bug_table` mapping, which is KOPS's
concrete audit route. Neither the coercion candidate nor the visit/export
mapping is asserted here.

**The four components' sequences are not `WARN` fragments.** Their
`.__bpf_native_` sequences start with real code (`rex.W …` for `alloc_pid`),
so nothing in the composition's own four functions embeds an inline-asm trap.
The functions that do are ordinary kernel bodies — `change_page_attr_set_clr`
among them — not components. So the panic is a kernel function outside the
composition, reached from `mark_rodata_ro`.

**No trap was reached in the earlier runs.** Job 714's serial log (1.4 MB) has
**zero** `ud2` instruction lines and zero `RIP: 0010`. (A plain `count('ud2')`
returns 8, but all eight are inside base64 payload text — the word-boundary and
disassembly checks both give 0, which is the kind of reading that has to be
checked rather than trusted.) So the earlier image ran these workloads without
entering a trap at all.

**The same path, booted before and after.** Job 714 booted
`inputs/aot.bzImage` at 12:41 and its serial log is 1.4 MB with no
`RIP: 0010`, no panic and the completion marker present; jobs 740 and 741 boot
the same path at 16:4x and 17:0x and both panic. The file was rebuilt in place
at 15:13, so the binary 714 booted no longer exists on disk — its recorded
output is the evidence for that image, which is why the raw serial logs are
kept.

**What this does not say.** It says nothing about the earlier image
(`2026-11-12 09:02`), on which every composition measurement in this document
ran and which was entered thousands of times without a trap — the four
components' own published bodies, and `alloc_pid` on every `getpid` in the
workload. Whether the 15:13 image's `ud2` population was *intended* as a
placeholder for not-yet-compiled bodies, or is a packaging regression, is for
the workstream that built it; what is established here is the measurement: 10 of 20
sampled bodies trap on entry, deterministically, and one of them panicked a
boot.

### Which image each measurement used, and what actually identifies it (KOPS, 2026-11-13)

KOPS asked that the old measurements be retained **with their actual old-image
identity**. Checking what is recorded, the answer is narrower than it should be:

| recorded | value |
|---|---|
| `observations.json` → `image` | `inputs/aot.bzImage` — a **path** |
| `guest-command.json.gz` → `-kernel` argument | the same path |
| size, mtime, or any digest of the kernel | **nothing** |

The path no longer identifies the image: the file was rebuilt in place at 15:13,
as the one-image rule requires, and `inputs/` holds only the current one. So
each run's kernel is identified in practice by **when it booted**, which the raw
artefacts do carry:

| run | booted | image it could have used |
|---|---|---|
| 713/714 (four-component boot) | 12:41 | the pre-15:13 build |
| 716 (cost, four components) | 12:54 | the pre-15:13 build |
| 717 (LTP, four components) | 13:03 | the pre-15:13 build |
| 728 (selftests, four components) | 15:59 | the **post**-15:13 build; that boot completed the whole workload |
| 728 retry (same dir, `-failed-`) | 16:17 | the post-15:13 build; **this** boot panicked |
| 740/741/744 (cost retries) | 16:29–16:49 | the post-15:13 build, all panic at boot |
| 749 (cost retry, `-m 8192`) | 18:38 | the post-15:13 build, panicked at boot |

The identity chain for the rebuild, from KOPS's record and checked in the tree:
the kernel submodule is at **`d8a1b60a96`** ("model bounded REP byte transfers
and partial fault continuations"), which is the commit carrying the
`coerce_reg_to_size(8)`/`FLAGS` fix; `inputs/native.bzImage` was rebuilt at
18:59 from it (their job 751, Native stage 232 s, fixed33 PASS 29 s) and the
parent repository pinned `bf04a01903`. Since then the checkout has moved on:
`kernel/HEAD` is now `6d231fed42` ("a component's full-word load and
kernel-address immediate are addresses") with `d8a1b60a96` below it, and the
parent's gitlink pins `9bb7e9627` — the remote branch `ebpfos/v7.1.8`'s head,
**one commit ahead** of the checkout (`git merge-base` is `6d231fed42` itself,
so this is a stale checkout rather than divergent history). The two kernel
identities above are therefore both true of different moments and neither is
"the" current one; the checked-out commit is `6d231fed42`.
**`inputs/aot.bzImage` is unchanged by all of that**, so the artifact 749 booted
is the same 15:13 one — which is why
749's panic is the same instruction in the same state, and why the aot image
remains the only broken artifact here.

That table is the honest identity, and it shows what the path alone hides:
728's corpus result is on the **new** image and that boot ran plain, published
and rolled-back phases to completion (`RT_COMPONENT_COMPLETE`), while a second
boot of the same file forty minutes later panicked; 713/714, 716 and 717 are on
the old one. So the same image produced both a complete run and a panic, which
is why the trap is described here as depending on which bodies a boot reaches.

**What this does not change.** Every number quoted in this document keeps the
run name and the boot time beside it, so which build produced it is recoverable;
no measurement is attributed to an image it did not boot.

**What would fix it properly**, for whoever owns the build: record the kernel's
size and mtime in `observations.json` beside the path. Both are free at boot
time and neither is a digest of our own — they are the file's own timestamps,
the same thing make uses.

### Which numbers have been checked against their files

Every headline figure in this document has now been read back from the run that
produced it, not only from a summary written about it. The ones checked last,
because a wrong one would have been citable:

| claim | file | result |
|---|---|---|
| 689: 1,284 rows, 1,188 passed / 90 silent / 6 failed, 0 changes | `scoped-cases-20261113b/scope-correctness.csv` | exact; all six failures `fcntl18` |
| 717: 2,996 rows, 0 changes | `scoped-cases-four-20261113/scope-correctness.csv` | exact |
| per-pass identity 396.0 / 30.0 / 2.0 in both LTP runs | same two files | exact |
| 728: 750 rows, 123 of 125 stable, 5 movements | `scoped-kst-four2-20261113/scope-correctness.csv` | exact |
| 714: 16 witnesses, 4 of 4 per component | `agent-loopadd5-boot-20261113/witness.json` + loader logs | exact |
| 728: four components published | `…/guest/published-0.loader.log.gz` | `linked 4`, `restored 4`, `verified 1 trusted 3` |
| 151,944 rounds / 62,529 stream items | `agent-net6-20261113/guest/both-after.snap.gz` | exact (and **not** `scoped.csv`'s `left_rounds`) |
| 716: ten modes, eight in 0.9949–1.0019 | `composed-perf-composed-perf-20261113c/composed.csv` | exact |
| 682: ten modes, eight in range, `file-fault` 10.2638 | `composed-perf-20261113/composed.csv` | exact |
| image identity per run | boot times against `aot.bzImage` mtime 15:13 | table above |

Three of these checks changed a statement (`682`'s range, the selftest
*movements* versus zero changes, and the `ud2`-per-suffix reading), which is
the reason for doing them.

## One command that checks every number

Before re-running anything, `check_claim.py` recomputes each number the claim
rests on from the retained files and compares it with the value this document
states:

```
python3 experiments/usecases/component-composition/check_claim.py
```

It needs no guest, no queue and no clock — only the persistent tree's `raw/` —
and it exits non-zero on any mismatch, printing PASS or FAIL with the file each
value came from. It covers the four components' loader counts, 714's 16
witnesses (and their five distinct addresses), its 16 transactions and 16
descriptor phases, the four driver witness files, 717's 2,996 rows with zero
changes, 728's 750 rows over 125 binaries with 123 stable and the two that
move, both cost tables' band and spread counts separately, and the four
components published in both perf runs.

Run in the state this document describes, it reports **25 checks, all pass**. It
has already earned its place twice: writing it exposed that
"8 of 10 modes ratio 0.9949–1.0019 with `ratio_cv` ≤ 0.069" was conflating two
different sets — the band selects eight modes, `ratio_cv` ≤ 0.069 selects nine,
the ninth being `kv` at 1.0419 — and that job 714's loader structure is one
component per phase (`linked 1`, sixteen times) rather than a single `linked 4`
line, which is 717's and 728's shape.

## How to re-run each measurement

Every number above comes from one of these four invocations, run as a queued
job (`python3 -m tools.jobs submit --kvm --workstream CORE --memory-gib 16 -- …`),
with `T=/workspaces/store/trees/edit-loop-native` and
`P=$T/raw/components/pair-four-loopadd-20261113/pair.json`:

**The composition boot** (jobs 713/714): two applications, one publication
per component per side, witnesses armed at each published body.

```
python3 tools/eval/composition/scoped.py \
  --tree $T --pair $P --run agent-loopadd5-boot-20261113 --rounds 2 --witness
```

Then `judge.py --run <dir> --out <csv>` gives the twelve criteria; the only
one it cannot evaluate is `cells_read_full_file`, which needs a per-file arm
this experiment does not compose.

**The corpora in scope** (jobs 717/728), against each case's own baseline:

```
python3 experiments/usecases/component-composition/scoped_cases.py \
  --tree $T --pair $P --run scoped-cases-four-20261113 \
  --cases $T/raw/components/scoped-cases-20261113b/staging/guest-guest/fs \
  --corpus ltp --rounds 3                 # --corpus kst --rounds 1 for selftests
```

and `--rederive` on the same arguments recomputes the comparison from that
run's retained `guest/` output without a boot, which is how the corrected
`scope-correctness.csv` was produced for all three runs. Re-run after the
archive guard was added: **717 re-derives 2,996 rows with 0 changed and 0
unobserved, and 728 re-derives 750 rows with 5 changed and 0 unobserved** — the
same figures the tables quote, so the guard did not alter the comparison.

**The composition cost** (job 716), balanced ABBA over pairs:

```
python3 experiments/perf/attribution/composed.py \
  --tree $T --pair $P/pair.json --run composed-perf-20261113c --pairs 8
```

`--pair` takes the `pair.json` **file**, not the directory holding it
(`composed.py:140` does `json.loads(args.pair.read_text())`, so a directory
raises `IsADirectoryError` before the guest starts — a 0.3 s death that looks
like a harness fault and is not).

It prints each mode's `ratio_cv`, so a run states whether its own window was
quiet enough to quote.

**The pair itself**, if it ever needs rebuilding, comes from
`four_family.py` over four per-family pairs, or from
`versions.py --agent-source` for a component the producer cannot derive from a
release relative (`loop_add`).

The inputs these need are all retained: the 214 LTP binaries and 125 selftests
in the earlier runs' `staging/`, and the four components' packages under
`raw/components/`. Nothing here has to be rebuilt to check a number.

**These commands were run as written before being quoted here**: the
`--rederive` line re-derived 717 from its retained output, and the `judge.py`
line produced its eleven criteria plus the one `unknown`.

**Sizing a boot after the rebuild, from the run's own receipts.** The persistent
tree's image is rebuilt by the export step before these commands can run again,
so what that step actually asked the guest for is worth reading from the receipts
rather than assumed. For job 799's `batch-006`:

- `inputs/export/batch-006/receipt.json` records the invocation
  `--memory-mib 4096 --load-jobs 0`. Its `returncode 0` is **not** a result for
  the running batch: the file's mtime is **2026-11-13 14:54:36**, before job 799
  started, so it is the previous attempt's receipt. The parameters agree with
  the live capture; the success does not carry over.
- The live capture is `qemu-system-x86_64 -smp 4 -m 4096` booting the
  **Native** image. So the guest is 4 GiB on 4 vCPUs, not 2 GiB, and
  `--load-jobs 0` means the driver chooses its own width. The capture lives
  under `/var/tmp` and will disappear, so the citable identity is the retained
  copy `raw/kops-export-batch006-command-20261114T044632Z.json`, which records
  the argv, the image, the capture's mtime and the prior receipt's mtime limit.
- `--jobs` in `tools.aot.census_export` is the **outer batch width**, clamped to
  `guest_capacity` (census_export.py:198-201); it is not the number of
  `image_export` processes inside one guest.
- Inside the guest, `image_export` clamps its own workers to one per 1,536 MiB
  of guest RAM (`runtime/aot/image_export.c:403-409`), so **two** in this 4 GiB
  guest and one in a 2 GiB one — even when `-smp` and the online-CPU count are
  larger. `controls.py`'s `assembly_group` path is a different cohort command,
  not this export.

The retained diagnostic `raw/kops-export-oom-20261114T041942Z.json` holds **15**
`Out of memory: Killed process N (image_export)` records over **15 distinct
PIDs**, and the batch log holds **15** `signal 9` retry lines - the
unexpected-death branch described below, which is where an OOM victim is
retried. Those PIDs are cumulative: killed
workers that were replaced, not fifteen processes alive at one instant, so their
per-process RSS does **not** size the verifier's kernel allocations. The saved raw
ring (`raw/kops-export-printk-20261114T041942Z.bin`) does: it reports
`slab_unreclaimable` at **979,537 pages ≈ 3.74 GiB**, peaking at 987,086 pages,
inside a 4 GiB guest. The pressure is the kernel's own unreclaimable slab, not
the userspace workers' a few megabytes each.

**Two distinct paths, and the `signal 9` lines come from the second.**
`image_export` has an idle watchdog at `runtime/aot/image_export.c:297-305`
(`EXPORT_HUNG_SECONDS = 300`, `:92`): it calls `record_stopped_load`, clears
`work->current[slot]` to `SIZE_MAX` and sets `stopped_at[slot]` **before**
`kill`, then forks a replacement. When that child is reaped, the conditions at
`:254-255` (`!stopped_at[slot]`, `held != SIZE_MAX`) are both false, so the
idle-kill path never reaches the retry line. The observed
`AOT load retried ... (signal 9)` lines come from the **other** branch,
`:257-277`: a child that died unexpectedly **while still holding** an object —
which includes a guest-OOM victim — and that branch retries the original once and
then the trusted tier. So the idle watchdog and the unexpected-death retry are
different paths, and the 15 retries are **not** the idle case.

**What was observed on the running batch**: the two live objects
(`object-0_14178.o`, `object-0_14184.o`, both named in the retry lines and so
both replacements) **advanced their CPU counters** — `object-0_14178.o`
5,836 s → 6,136 s and `object-0_14184.o` 3,470 s → 3,770 s. That is counter
growth, which shows these workers are not stopped; it is **not** a rate. The
`s` figure in that line is the parent's own elapsed-since-load clock and the CPU
figure is the child's single-process `utime + stime` (`worker_cpu_ms`, `:119-135`
reading `/proc/<pid>/stat`), so a 120 s increment over a 45 s window is **not**
established as more than one core per worker without paired observations on the
same clock and window. Recorded here as growth only.

The remaining statement is weaker and supported: the batch was **not
deadlocked**, because the counters moved. Which path produced the 15 OOM records
is the retry branch above, and the slab figure — not a slow-load diagnosis — is
what the memory evidence supports.

Two consequences for a rerun:

- Size the guest from the kernel's slab figure, not from userspace worker RSS and
  not from CPU-active counters. A killed worker is replaced and its replacement
  starts its own counter, so a climbing counter says the object currently being
  loaded is not stopped - not that the batch is progressing, and not at what
  rate, since the CPU figure and the elapsed figure come from different
  clocks.
- The worker width is already bounded twice — once per batch by
  `guest_capacity`, once per guest by RAM/1,536 MiB — so raising concurrency is
  not what the 15 kills call for.

What this does **not** establish: that every historical `signal 9` was an OOM
(there is no per-PID trace), nor that the precision-walk memo addresses it —
that memo is about CPU traversal cost, not the kernel state that fills the slab.
The two commands that need a boot were checked against their parsers' own
signatures rather than launched, since a boot needs an idle host.

### When the image broke, from the shared export results

The panic is not confined to this experiment: the shared run directory
`/workspaces/repository/results/kvm-fast-export-20261113` holds 67,072 boot
directories with a `console.log.gz` each. Reading every one of them and
classifying by whether the log contains `Kernel panic`:

| hour (UTC) | ok | panic |
|---|---|---|
| 00:00 – 14:00 | **~49,300** | **0** |
| 15:00 | 1,070 | **7,727** |
| 16:00 | 91 | 6,910 |
| 17:00 | 3 | 1,932 |

Every boot up to 14:00 is clean — roughly fifty thousand of them — and from
15:00 nearly all fail. Within the 15:00 hour the boundary is sharp:

- last clean boot: `150845-561055` — **15:08:45**
- first panicking boot: `155924-773589` — **15:59:24**
- clean boots after that first panic, in that hour: **0**

`inputs/aot.bzImage`'s mtime is **15:13:31**, between those two. So the image
that broke the workspace is the 15:13 rebuild, and the failure is
workspace-wide rather than a property of this experiment's harness — every workstream
booting `aot.bzImage` after 15:13 has been getting a 2,740-byte log ending
`Kernel panic - not syncing: Attempted to kill init! exitcode=0x0000000b`.

**What this means for the numbers here.** None of the composition measurements
is after 15:13 except job 728's selftest corpus, which completed at 15:59 — the
one boot that survived, which is why it produced a corpus while the boots
around it died. Everything else (713/714 at 12:41–12:52, 716 at 12:54, 717 at
13:03) predates the break by hours and is unaffected.

## The four-family pair re-run on the 1125 image (jobs 1145–1147, 2026-11-16)

Every earlier composition number in this file came from a pair built against an
older image. Job 1125 replaced `inputs/aot.bzImage` (kernel `8630c440b1`, AOT
image written 08:28 UTC), so the four components were rebuilt against it
(`pair-four-refresh-20261116/pair.json`, holders `function:alloc_pid`,
`function:filemap_get_entry`, `function:inet_hash_connect`,
`function:loop_add`; 210 name-resolvable `bpf_ebpfos_kop_*` records over the
four packages) and the three measurements that settle the claim were repeated on
that pair.

**The claim's status is one verified, three trusted** — the same split as job
714 and for the same per-component reasons, read this time from the run's own
transaction receipts. Nothing here is a new admission.

### The 16 phases (job 1145, `composition-four-refresh-boot-20261116`)

16 phases = 4 components × 2 sides × 2 rounds, with the witnesses armed
(`--witness`). From `scoped.csv`, every count is 16 of 16 unless noted:

| field | value |
|---|---|
| `loader_rc` | 0 in 16 of 16 |
| `linked_entries` / `restored_entries` | 1 / 1 in 16 of 16 |
| `methods_observed` / `methods_executed` | 1 / 1 in 16 of 16 |
| `other_task_executions` | **0** in 16 of 16 |
| `shared_object_read_across_cgroups` | True in 16 of 16 |
| `deferred_completed`, `deferred_crossed_switch` | True in 16 of 16 |
| `same_processes` | True in 16 of 16 |
| application progress, left rounds | 3,750 → **55,561** |
| application progress, right rounds | 3,868 → **55,442** |

So publications and rollbacks happen while both applications advance, nothing
executes in the other cgroup, one descriptor is read across the cgroups in every
phase, and deferred work queued before a switch completes after it.

`judge.py` over the same run: 12 criteria, **6 pass, 5 record, 1 unknown, 0
fail**. The passes are `application_restart`, `global_change`,
`deferred_inconsistency`, `shared_object_crosses`, `deferred_crossed_switch`
and `driver_path_reached` (4 of 4 phases carried a loop-control ioctl the driver
served: `loop-ctl added index 70 rc=0`). The records are the five witness rows:
all 16 phases ran a published body, and each component 4 of 4 phases. The
unknown is `cells_read_full_file`, which needs a per-file arm this experiment
does not compose — unchanged from job 714.

### Per-component tier from the phases' own receipts

Each phase writes `*.transaction.json`; the tiers in them, counted per
component over the 4 phases each component has:

| component | tier | phases |
|---|---|---|
| `alloc_pid` | trusted | 4 of 4 |
| `filemap_get_entry` | trusted | 4 of 4 |
| `inet_hash_connect` | **verified** | 4 of 4 |
| `loop_add` | trusted | 4 of 4 |

**One verified, three trusted.** The three trusted causes are the ones
recorded above (nullable dereference, unresolved helper id, variadic
`sprintf`); USECASE's repairs of them are in progress and this run predates
them, so the status stands as measured until a rerun admits more.

### Scope correctness on the same pair

| run | corpus | rows | result |
|---|---|---|---|
| job 1146 `scoped-cases-four-refresh-20261116` | LTP, 3 published/rolled-back rounds | 1,498 case rows, 2,996 scope-correctness rows | **0 outcome changes, 0 unobserved** |
| job 1147 `scoped-kst-four-refresh-20261116` | selftests, 1 round | 375 case rows (125 binaries × 3 passes), 750 scope-correctness rows | **6 of 750 changed, 0 unobserved** (exit 1) |

Job 1146 publishes all four components in one transaction per round
(`linked 4` / `restored 4` in each of `published-0/1/2.transaction.json`,
with the same one-verified/three-trusted split). Its 8 differing left/right
rows are `mkdir09` in all seven phases — both sides `passed` in every one,
including `plain`, so the difference is in the printed lines (`left_lines`
and `right_lines` both 6, `same False`), not in the outcome — plus
`rolledback-0 writev03`, whose right side reported `TBROK Test killed!
(timeout?)`: a timeout on one side, not an outcome change against the case's
own baseline, which is why the 2,996 scope rows show 0 changes.

Job 1147's six changed scope rows are two binaries, both already unstable in
job 728: `ipc__msgque` (`skipped` → `failed` on the left in `published-0` and
`rolledback-0`; its own `plain` left run reports `SKIP MSG_COPY not
supported`, so the case is skip/fail-flaky on this image) and
`pidfd__pidfd_autoreap_test` (`failed` → `passed` on **both** scopes in both
later passes, moving in the opposite direction from the publication). Neither
moves with the publication, so the statement stays "stability for the remaining
123 of 125", not zero selftest change.

### Composed cost

`composed-perf-refresh-20261116` was queued as job 1150 with a dependency on
1147; 1147's exit 1 made it `DependencyFailed` and it never ran. It ran twice
after that: **job 1187** (`composed-perf-refresh2-20261116`, 8 ABBA pairs,
`composed.csv`) and then **job 1199** once a harness defect found in 1187 was
fixed.

**The defect, and what it means for the earlier cost numbers.** `composed.py`
never staged `image-link` into the guest, and its published arm gave the loader
no command to hold, so in every one of its runs the loader exited at once: the
guest log of jobs 716, 758 and 1187 all carry `/init: line 48: /image-link:
not found`, every `publish` in `switches.csv` reads 0.00 s, and the "published"
arm measured the image with nothing published. So the cost table's published
arm is a second control arm; the numbers are still a valid statement about this
image's own stability, and no longer a statement about composition cost. Both
halves are now fixed — the loader is staged, and the arm holds it live across
the window (`-- $bb sh -c "while [ ! -f /output/unpub-<n> ] …"`), with
`publish` stamped when the loader prints `linked`, not when the shell spawns it.

Job 1187's `composed.csv`, for the record, is that second-control-arm reading:

| mode | control ns | published ns | ratio | cv | pairs |
|---|---:|---:|---:|---:|---:|
| getpid | 81.8 | 81.8 | 1.0010 | 0.013 | 8 |
| read | 2,679.6 | 2,678.6 | 0.9983 | 0.003 | 8 |
| write | 119.6 | 119.7 | 0.9993 | 0.006 | 8 |
| pipe | 386.6 | 386.0 | 0.9996 | 0.009 | 8 |
| socket | 818.9 | 815.2 | 0.9982 | 0.004 | 8 |
| mmap | 201,700.3 | 201,079.1 | 0.9996 | 0.008 | 8 |
| file-write | 206.9 | 207.8 | 1.0041 | 0.020 | 8 |
| file-stat | 508.1 | 507.3 | 0.9985 | 0.006 | 8 |
| file-fault | 1,288.3 | 1,239.6 | 0.9565 | 0.066 | 8 |
| kv | 9,324.9 | 9,345.3 | 1.0003 | 0.017 | 8 |

Nine of ten modes lie within 0.9982–1.0041 with `cv` ≤ 0.020; `file-fault` is
the exception at 0.9565 / cv 0.066, the same mode that was outside the band in
jobs 716 and 758. **That is repeatability of an arm against another arm of the
same image**, which is what the ratio of two control arms measures.

**Job 1199, the first run with a live publication** (`composed-perf-refresh3-20261116`,
8 pairs, `linked 4` / `restored 4` in every pair's loader log, `publish`
0.09–0.10 s, `rollback` 0.02–0.03 s — against 0.000 s in 1187):

| mode | control ns | published ns | ratio | cv | pairs |
|---|---:|---:|---:|---:|---:|
| getpid | 82.0 | 82.1 | 1.0010 | 0.003 | 8 |
| read | 2,660.4 | 2,662.1 | 0.9998 | 0.002 | 8 |
| write | 119.6 | 119.6 | 0.9994 | 0.004 | 8 |
| pipe | 385.6 | 388.2 | 1.0052 | 0.008 | 8 |
| socket | 815.7 | 904.7 | 1.1087 | 0.103 | 8 |
| mmap | 202,091.5 | 202,126.6 | 1.0020 | 0.011 | 8 |
| file-write | 209.1 | 205.1 | 0.9793 | 0.028 | 8 |
| file-stat | 507.5 | 508.0 | 1.0005 | 0.002 | 8 |
| file-fault | 1,320.6 | 1,302.9 | 0.9882 | 0.080 | 8 |
| kv | 9,375.8 | 9,367.5 | 0.9979 | 0.018 | 8 |

Eight of ten modes are within ±0.5 %. `socket` is the exception and it is not
noise: the published arm reads 49.4–49.8 ms in four pairs and 40.6–41.0 ms in
the other four, while control reads 40.6–41.0 ms in all eight. The four
elevated pairs are exactly the even ones — the ones where `order()` runs
control first — so the first hypothesis was a window-position effect.

**Job 1203** (`composed-perf-refresh4-20261116`, the same 8 pairs with the
order parity flipped by the new `--order-offset 1`) refutes that: published is
46.9, 46.6, 40.9, 49.6, 40.8, 46.2, 41.0, 49.3 ms, so the elevation lands on
both parities. The first explanation offered here was the published arm's poll
holder (`usleep 50000`) stealing a slice from a 40 ms window; four more runs
below show that reading was partly right and partly wrong, and they are what the
`socket` and `file-stat` statements rest on.

Four more live runs followed, and they separate two effects from noise.
`--hold` now chooses how the held command keeps the link live: `poll` re-reads a
file every 50 ms, `fifo` blocks on a FIFO read, and `sleep` was added and
abandoned (nothing releases it, so job 1211 blocked per window and was killed
with no output). Every run below has `linked 4` / `restored 4` and `publish`
0.09–0.20 s.

| job | `--hold` | order | getpid | read | write | pipe | socket | mmap | file-write | file-stat | file-fault |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1199 | poll | ABBA | 1.000 | 1.001 | 0.999 | 1.007 | 1.109 | 1.000 | 0.981 | 1.001 | 0.987 |
| 1203 | poll | flipped | 1.002 | 1.001 | 1.002 | 1.001 | 1.140 | 1.001 | 0.992 | 1.001 | 0.962 |
| 1204 | fifo | ABBA | 0.999 | 0.998 | 0.999 | 1.000 | 1.119 | 0.996 | 0.985 | 0.722 | 1.098 |
| 1209 | fifo | ABBA | 0.760 | 1.016 | 1.004 | 0.997 | 1.147 | 1.012 | 0.998 | 0.715 | 1.091 |
| 1210 | fifo | flipped | 1.014 | 1.013 | 1.010 | 0.999 | 1.197 | 1.019 | 0.999 | 0.730 | 1.107 |
| 1212 | fifo | ABBA | 0.998 | 1.002 | 0.998 | 0.994 | 1.098 | 1.004 | 0.993 | 0.726 | 0.974 |
| 1215 | poll | ABBA | 0.992 | 1.000 | 1.009 | 1.015 | 1.110 | 1.000 | 0.998 | 1.000 | 1.027 |

Ratios are published/control of the per-arm medians over 8 pairs; the full
per-pair tables are in each run's `windows.csv` and `composed.csv`.

**`file-stat` is 0.72 in all four FIFO runs and 1.00 in all three poll runs,
and no other variable separates the two groups** (order is balanced across
both: 1203 and 1210 are flipped, 1215 and 1204 are not). 1204, 1209, 1210 and
1212 read 0.715–0.730 with `cv` 0.012–0.038 — all 32 windows inside that band
— against 1.001, 1.001 and 1.000. Job 1212 tested the FIFO's location, moving
it from `/tmp` (where `file_cost` makes its hot file) to `/output`, and it
moved nothing. What remains between the cohorts is the holder's scheduling: a
poll holder wakes 20 times a second, a FIFO holder sleeps until released, and
`file_cost` is 1,048,576 `newfstatat` calls on one hot tmpfs file timed
in-guest. **So a FIFO-held publication makes that loop 28 % faster than the
same image with nothing published** — a harness effect (the published bodies do
not serve `newfstatat`), and one that survives matching the predecessor arm:
0.722, 0.718, 0.729, 0.730 in the four FIFO runs' matched rows. `file-stat` is
therefore quoted from a poll run, 1.000 / 1.000 / 1.003 in 1199, 1203 and 1215,
and never pooled across cohorts. The mechanism — why a holder that sleeps rather
than polls makes the guest's own `newfstatat` loop 28 % faster — is **open**;
the size and the 4/3 split are established, and two candidate causes are ruled
out (the FIFO's path, by 1212; the window position, by the matched rows).

**`socket` is a harness order artifact, and matching the predecessor removes
it.** The published arm reads 1.098–1.197 against the whole control arm
(1.10–1.20) — but that comparison mixes two window positions, because the
published window follows a control window in half the pairs and a published
window in the other half. Matching the immediate predecessor's arm instead:
every published window that follows a control window reads 1.05–1.30 (27 of 28
across the seven runs), and every published window that follows a published
window reads 0.96–1.09 (28 of 28). With that one term held fixed, `socket`
is **0.996–1.019 in all seven runs** — the composed cost of `socket` is nil,
and the 10–20 % was the transition from a control window to a published one.
The transition is real and is reported as such (the first published window
after a control window is ~20 % slower on `socket`), but it is a one-window
settling cost, not a per-operation cost.

Matched-predecessor table (published after published vs control after control,
per-arm medians):

| job | `--hold` | getpid | read | write | pipe | socket | mmap | file-write | file-stat | file-fault | kv |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1199 | poll | 0.998 | 0.998 | 1.003 | 1.002 | 1.004 | 0.998 | 0.981 | 1.000 | 0.997 | 0.999 |
| 1203 | poll | 1.000 | 0.999 | 1.002 | 1.000 | 1.019 | 1.004 | 0.995 | 1.000 | 0.946 | 1.029 |
| 1204 | fifo | 1.002 | 0.998 | 1.002 | 1.005 | 1.002 | 0.995 | 0.985 | 0.722 | 1.090 | 1.028 |
| 1209 | fifo | 0.733 | 0.997 | 0.988 | 0.981 | 0.996 | 1.015 | 1.017 | 0.718 | 1.250 | 1.028 |
| 1210 | fifo | 1.011 | 1.018 | 1.012 | 1.015 | 1.015 | 1.020 | 1.009 | 0.729 | 1.331 | 1.824 |
| 1212 | fifo | 0.998 | 1.013 | 1.007 | 1.008 | 1.014 | 1.017 | 0.995 | 0.730 | 0.985 | 4.260 |
| 1215 | poll | 1.027 | 0.999 | 1.004 | 0.999 | 1.002 | 0.995 | 1.016 | 1.003 | 1.056 | 0.814 |

`socket`, `read`, `write`, `pipe`, `mmap` and `file-write` are within ±2.1 % in
every run once the predecessor is matched (the largest is `mmap` at 2.00 % in
1210, then `pipe`, `socket` and `file-write` at 1.90 %); `getpid`, `file-fault`
and `kv` remain wide (0.73–1.03, 0.95–1.33, 0.81–4.26) and are named as the
three modes whose per-run variance is too large at this window length to be
read as a ratio. `file-stat` is the seventh mode and sits in neither list: its
0.72 in the four FIFO runs and 1.00 in the three poll runs is the harness
effect above, not a spread, so it is read from a poll run only (1.000 / 1.000
/ 1.003 in 1199, 1203, 1215) and never pooled.

`file-fault` remains the one mode whose control arm is unstable in every run
(per-pair ratio 0.23–1.79 across the seven), so its ratio is always quoted with
its range.

## The four-family pair on the post-boot-fix image (job 1302, 2026-11-17)

Job 1125's image was linked at 02:50 from unit objects that predate USECASE's
durable-coordinate fix (unit `0_33621` rebuilt 03:01), and that kernel+AOT body
panicked at boot (`mem_cgroup_css_alloc` reached through
`.__bpf_native_cgroup_init_7_1`). Producer job 1300 rebuilt the image at 05:11
from source `b25c104fa1` on kernel `c6acd9425e` (that run's `images.json`:
6,575,104 B / 05:11:37), and `inputs/counts.json` then read
`{"verified":0,"trusted":42443,"native":1215,"replaced_sections":42401}`.
Both files have since been rewritten by the tree's later relinks — today
`inputs/counts.json` says `native 1214` / `replaced_sections 42400`, and
`inputs/export/receipt.json` holds **one** `-524` partial load
(`bpf_ebpfos_x86_wbnoinvd`, "no resident native target; no entry binding"),
not two. The 05:11 receipt's second entry, `futex_unlock_pi`, is not in any
surviving product, so the "two designed partial loads" reading belongs to
that image and cannot be re-checked here.
Job 1302 re-ran the same pair (`pair-four-refresh-20261116/pair.json`,
unchanged: it names `.c` source directories, not image bytes) on that image.

### The composed system against Native, paired (job 1446, 2026-11-17)

This is the clause's second half: the same four-component workload booted on
`inputs/native.bzImage` and on `inputs/aot.bzImage`, alternating the order each
pair so host drift lands on both arms. Four pairs, three control/published
windows per arm, `--hold poll`; `returncode 0`;
`raw/attribution/composed-native-pair-20261117`.

**The pair is real, not nominal.** Both arms publish the same four entries
with **identical tiers** — `alloc_pid` trusted, `filemap_get_entry`
verified, `inet_hash_connect` verified, `loop_add` trusted — so the two arms
differ in the kernel, not in which components are live. Read from the run's
own `pub-<n>.json` receipts: the eight guest exports under
`results/kvm-fast-export-20261117/173???-*` hold 24 of them, every one
`linked_entries 4` / `restored_entries 4` / `returncode 0` /
`publication_error 0`, and all 24 name those four tiers. The run directory
itself keeps only the aggregated CSVs, which is why the receipts are cited
here by path.

Every figure below is a **median of the per-pair values**, taken
independently per column (`composed_pairs.py:126`), so the columns do not
divide into each other: `composed/Native` is a median of
`aot_published/native_control`, `image cost` a median of
`aot_control/native_control`, and the two `_ns` columns medians of the raw
times. Dividing one column by another gives a different statistic, and on
`kv` the two forms are 0.014 apart (`image cost` 1.0458 against
`aot_ns/native_ns` 1.060) — which is why nothing here is recomputed from
the `_ns` columns (CORE, 2026-11-18).

| mode | composed/Native | cv | publication cost in AOT | cv | image cost | cv |
|---|---:|---:|---:|---:|---:|---:|
| getpid | 1.0380 | 0.006 | **1.0000** | 0.000 | 1.0380 | 0.006 |
| write | 1.1215 | 0.000 | **1.0000** | 0.000 | 1.1215 | 0.000 |
| file-write | 1.1556 | 0.005 | **1.0000** | 0.002 | 1.1556 | 0.003 |
| file-stat | 1.2620 | 0.003 | **1.0010** | 0.001 | 1.2608 | 0.004 |
| read | 1.0221 | 0.004 | **1.0002** | 0.001 | 1.0211 | 0.005 |
| pipe | 1.0591 | 0.003 | **1.0013** | 0.002 | 1.0564 | 0.003 |
| mmap | 1.1058 | 0.009 | **1.0015** | 0.008 | 1.0996 | 0.009 |
| kv | 1.0739 | 0.020 | **1.0094** | 0.024 | 1.0458 | 0.018 |
| socket | 1.3773 | 0.043 | **1.1613** | 0.042 | 1.1860 | 0.001 |
| file-fault | 1.2014 | 0.132 | 0.9734 | 0.053 | 1.2914 | 0.116 |

**The clause's number decomposes, and the decomposition is the result.**
`composed/Native` is not one cost: it is the compiled image's cost times the
publication's cost. Inside the AOT image, carrying the four published bodies
costs **1.0000–1.0015 on seven of ten modes** (getpid, write, file-write,
file-stat, read, pipe, mmap), 1.0094 on `kv` and 0.9734 on `file-fault` (whose
cv 0.053 and the run's own 0.13 spread on the combined figure make that one
unresolvable). So composition is free to within a tenth of a percent on the
syscall modes, and the 1.02–1.26 spread against Native is **the image's own
cost**, measured with nothing published (`image cost` column, cv ≤ 0.009 on
seven modes).

**`socket` is the exception and it is not the image**: publication costs
1.1613 there (cv 0.042) while the image costs 1.1860 (cv 0.001). Networking is
the one path where making a component live is itself visible, consistent with
the `inet_hash_connect` hot path being the published body's own call.

That 1.1613 needs one qualifier, because its spread is not noise. Per pair the
AOT socket reading is 885, 883, 951, 952 µs while the AOT **control** stays at
790, 791 and the Native arm stays at 666–667 throughout. Native and the AOT
control are flat; only the AOT published arm moves, and it moves in a step
between pair 1 and pair 2, not with the arm order (pairs 0 and 2 are
Native-first, 1 and 3 AOT-first, and the step cuts across that). So publishing
on the socket path has a **bimodal cost, 1.12 in one stretch of the run and
1.20 in the other**, and the 1.1613 median is where those two modes meet. The
direction is solid — publication is visible on this path and nowhere else —
while its magnitude is only pinned to 1.12–1.20 by this run.

**The socket cost reproduces in the Native arm, so it is publication and not
the image.** Both arms publish the same four components at identical tiers, so
the Native arm measures the same event on stock code. Its socket column reads
**1.1710 with cv 0.013** — as tight as any mode in that arm — against 1.1613
(cv 0.042) in the AOT arm. Two independent kernels, an 11 % gap on the socket
path, the same direction, and the flat-cv arm being the one without the step.
That resolves the bimodality's meaning: the step is noise in the AOT arm's
published column, while the cost itself is a property of publishing on this
path in either kernel. Every other mode agrees between the arms at the 1 %
level, so socket is the single mode where publication is visible at all, and it
is visible twice.

**The result holds across two independent measurement methods, which is what
makes it safe to quote.** Jobs 1443 and 1446 both booted the **17:01** AOT (1443's `start` is 17:01:06.35, 3.3 s after 1442 wrote the file at
17:01:03; the two differ in method, not image — 1443 used the per-window
`composed.py` `--hold poll` harness, 1446 the per-pair `composed_pairs.py`
one). So what the comparison establishes is **two independent methods, one
image**, not two builds: comparing 1443's per-window `composed.csv` `ratio`
with my four per-pair values from `composed_pairs.py`, seven of the eight
modes stay within 0.006 of 1443's value in every one of those pairs, and `kv`
does not (it moves 0.027 inside 1446's own four pairs, wider than any
between-method gap) — the intervals are the four `ratio` values in
`raw/composed-perf-0{0,1,2,3}-aot/composed.csv` (1446's own per-pair files,
written 17:30–17:31; the summarised `composed-native-pair-20261117/` keeps
only the medians): `read` 1.0005 vs 0.9996–1.0019, `write` 1.0011
vs 0.9983–1.0027, `getpid` 1.0015 vs 0.9983–1.0019, `file-stat` 1.0013 vs
1.0005–1.0027, `pipe` 1.0020 vs 1.0001–1.0021, `file-write` 1.0007 vs
0.9980–1.0016, `mmap` 1.0022 vs 0.9983–1.0082, `kv` 1.0272 vs
1.0002–1.0349. `file-fault` and `socket` are the two that separate the
methods (0.9655 vs 0.99–1.02 for 1443's per-window harness and 1446's
per-pair one, and 1.0605 vs 1.12–1.20) — the same split the per-run tables
above show between a matched predecessor and an unmatched pair. So "carrying
four published bodies costs about nothing on the syscall modes" is a property
of **this composition**, reproducible by two harnesses whose measurement
paths are independent: `composed.py` alternates whole windows and divides a
window's published median by its control median, `composed_pairs.py` takes a
ratio inside every pair and then a median of those. They share only the
guest boot (`tools.kvm_guest`) and produce their `ratio` columns by different
arithmetic.

The other modes do not behave this way, which is what makes the qualifier
specific rather than general caution. Pair by pair, the AOT control and
published readings are flat to the unit wherever the figure is tight: `getpid`
82/82 in all four pairs (cost 1.000 every time), `write` 120/120 (1.000),
`file-stat` 512–513 (1.000–1.002), `read` 2678–2687 (1.000–1.002). `kv` and
`mmap` wander by well under 2 % with no step. Only `file-fault` swings as
widely as `socket` — and there the **control** itself moves (1458, 1348, 1302,
1502), so its 0.9734 is a ratio of two noisy quantities and is unresolvable
for that reason, unlike `socket` where the control is steady at 790–791.

**Cohort pin.** This section measures the image pair its own run recorded in
`raw/attribution/composed-native-pair-20261117/inputs.json`: `native.bzImage`
5,018,624 B / mtime_ns `1794919156527520609` and `aot.bzImage` 6,554,624 B /
`1794934863017505248` (the 17:01 relink). The replacements have since
happened and can be named: a 17:46:12 relink (`1794937572386201810`) written
**after** 1446 finished at 17:35:12, and then job 1459's own steps at 22:31:04
and 23:40:55; the tree today holds `aot.bzImage` 6,554,624 B / mtime_ns
`1794958855916906664` (23:40:55). So 1446 measured the 17:01 file, and the
matching 6,554,624 B on today's tree is not the same file. These readings stay attached
to the pair above and are not to be re-read against the newer image.

**The `image cost` column is a compiler difference, not a configuration
one.** Both images carry the same configuration: `build/.config` (17:44, the
one the 17:46 AOT relink used) differs from `kernel.config` in exactly one
line, `CONFIG_PAHOLE_VERSION=131` vs `125`, and no `.c` reads it — it records
the BTF tool's version. So the 1.02–1.29 spread is what compiling the same
source with the BPF backend costs, measured with nothing published. The two
images were built at different times (Native 12:37/12:39, AOT 17:46), which is
why each pair ran both arms alternately rather than trusting one ordering.

**How this column relates to the whole-image fork pairs, and why the numbers
differ.** USECASE's M5 statement quotes alternating `fork` pairs of the two
images; three such runs in the tree give AOT/Native **1.130, 1.147, 1.159**
(`raw/attribution/20261117-restored-full-isolation-pairs-fork`,
`…20261116-isolation-pinned-process-costs-fork`, `…fork-pairs-20261112`).
This section's `image cost` column spans 1.021–1.291 with median 1.111 across
ten modes, and its `getpid` entry is 1.038. The two do not contradict: the
`fork` workload is "fork, exit, wait of an empty subshell"
(`experiments/perf/attribution/run.py:9`) — process creation plus exec plus
reaping — while `getpid` here is a single bare syscall, the floor of the
syscall bench by its own comment. Heavier process work shows the compiled
image's cost more strongly. So the fork pairs and this column are two
measurements of the same underlying quantity on different work, which is also
why neither should be converted into the other.

Two limits, stated plainly:
- `file-fault` is not resolvable: cv 0.132 on the combined ratio and 0.116 on
  the image cost, over four pairs. Its row is reported, not relied on.
- This measures a **composed system against a plain Native kernel**, which is
  what the clause asks. It does **not** relabel USECASE's pinned whole-image
  pair (`5018624` B Native, `1794919156527520609`) or its M5 ratios; the
  `image cost` column here comes from the composition workload's own windows
  and is not that statement.

### Composed cost on the restored full image (job 1443, 2026-11-17)

The runs above were measured on earlier images. Job 1443 reran the same
method (`raw/composed-perf-composed-current-20261117`, `composed_rc=0`, 8
alternating pairs, `--hold poll`), and it booted **the restored full-image
AOT**, not the 15:23 one: job 1442 relinked `inputs/aot.vmlinux` at 17:00:51,
wrote `inputs/aot.bzImage` (6,554,624 B) at 17:01:03 and finished at
17:01:06.2985; 1443 started at 17:01:06.3467, 48 ms after it — so the image
1443 booted is the file 1442 had just written, and 17:01:03 is the age of the
image, not the gap between the jobs. The publication was live in this cohort: `switches.csv` reads `publish` 0.08–0.09 s and `rollback`
0.00–0.05 s per pair (the eight measured values: 0.00, 0.01, 0.02, 0.02,
0.03, 0.04, 0.05, 0.05), and each of the eight publication receipts
(`pub-<n>.json` in the guest export,
`results/kvm-fast-export-20261117/170107-1821529/archive.bin`) reads
`linked_entries 4`, `restored_entries 4`, `returncode 0`, with the tiers
`alloc_pid` trusted, `filemap_get_entry` verified, `inet_hash_connect`
verified, `loop_add` trusted.

Job 1446 closes this clause: "The composed system against Native, paired"
below boots both images with the four components live on each. What *this*
section reports is a narrower thing.

**What this section measures, and what it does not.** Both arms here boot the
same AOT image; the published arm has the four components live and the control
arm has nothing published. So every ratio below is *composition cost* — the
price of carrying four published bodies inside one image — and none of them is
a ratio against Native. The claim's clause asks for "the composed system's
paired performance against Native", which needs a second arm booting
`inputs/native.bzImage` on the same windows; `composed.py` can boot either
(`--image` takes `native` or `aot`, default `aot`, and the help calls a
Native run "the second arm of a composed-vs-Native pair"), but every
`composed.py` job on record — 682 to 1443 — left the default, so that arm
has never been in any
composed-cost run. `perf/attribution/pairs.py` is the driver that does
alternate Native and AOT (line 3: "Each run boots one image … Pairs alternate
image order to distribute host drift across arms"), which is how the M5
whole-image pair is produced; it measures a fork workload, not this
four-component composition. Until a paired Native arm exists for the composed
scenario, the honest statement is: composed cost is within ~0.2 % on seven of
ten syscall modes, and the composed-vs-Native ratio is unmeasured.

| mode | control ns | published ns | ratio | ratio cv | pairs |
|---|---:|---:|---:|---:|---:|
| getpid | 82.3 | 82.3 | 1.0015 | 0.007 | 8 |
| read | 2,682.0 | 2,684.4 | 1.0005 | 0.003 | 8 |
| write | 119.8 | 120.0 | 1.0011 | 0.005 | 8 |
| pipe | 384.3 | 384.9 | 1.0020 | 0.004 | 8 |
| socket | 790.5 | 838.6 | 1.0605 | 0.083 | 8 |
| mmap | 202,124.4 | 201,600.1 | 1.0022 | 0.010 | 8 |
| file-write | 208.0 | 208.2 | 1.0007 | 0.015 | 8 |
| file-stat | 512.7 | 513.3 | 1.0013 | 0.002 | 8 |
| file-fault | 1,383.9 | 1,295.3 | 0.9655 | 0.131 | 8 |
| kv | 9,227.3 | 9,495.8 | 1.0272 | 0.020 | 8 |

Seven of the ten modes lie within 0.22 % of uncomposted (`getpid` 0.15,
`read` 0.05, `write` 0.11, `pipe` 0.20, `mmap` 0.22, `file-write` 0.07,
`file-stat` 0.13), each with `cv` ≤ 0.015. Three are outside: `socket` at
+6.05 % (cv 0.083, the control-to-published transition described above),
`file-fault` at −3.45 % (cv 0.131), and `kv` at +2.72 % (cv 0.020). So this
cohort reads one more mode outside the band than the 1199–1215 cohort did, and
`kv`'s 2.72 % is the difference worth naming rather than smoothing: it was
0.998–1.042 across those runs, so 1.027 is inside its own earlier spread and
not a new effect.
`file-stat` here is 1.0013 with cv 0.002 from a poll run, which is the cohort
the `file-stat` statement is quoted from.

### The 16 phases (`composition-four-bootfix-20261117`)

16 phases = 4 components × 2 sides × 2 rounds, `--witness` armed. From
`scoped.csv`:

| field | value |
|---|---|
| `loader_rc` | 0 in 16 of 16 |
| `publication_error` / `restoration_error` | 0 / 0 in 16 of 16 |
| `linked_entries` / `restored_entries` | 1 / 1 in 16 of 16 |
| `methods_observed` / `methods_executed` | 1 / 1 in 16 of 16 |
| `other_task_executions` | **0** in 16 of 16 |
| `shared_object_read_across_cgroups` | True in 16 of 16 |
| `deferred_completed`, `deferred_crossed_switch` | True in 16 of 16 |
| `same_processes`, `execution_observed` | True in 16 of 16 |
| application rounds, left (first phase's `before` → last phase's `after`) | 16,673 → **162,088** |
| application rounds, right (same two ends) | 27,318 → **172,627** |

`witness.json` holds one entry per phase: `hardware_hit` and `inside_jit` are
**True in 16 of 16**, `at_armed_address` True in 16 of 16, with the observed
`task_comm` `busybox` (8), `tcp-inq` (4) and `loop-ctl64` (4), so the
published body is reached in the application's own task rather than in a
harness task.

### Per-component tier from the phases' own receipts

Counted from the 16 `*.transaction.json` files (`loaded_programs` and every
`functions[].tier`):

| component | tier | phases |
|---|---|---|
| `alloc_pid` | trusted | 4 of 4 |
| `filemap_get_entry` | **verified** | 4 of 4 |
| `inet_hash_connect` | **verified** | 4 of 4 |
| `loop_add` | trusted | 4 of 4 |

**Two verified, two trusted**, `load_error 0` in all 16, every copy
`published: true` / `restored: true` with `target_binding.error 0`. That is one
more verified than job 1145's 1/3 on the 1125 image: `filemap_get_entry` now
loads with `context.flags 1024` (no `BPF_F_TRUSTED_KERNEL`) while `alloc_pid`
and `loop_add` still carry 3072. The claim's sentence in the clause table stays
at the older, weaker split until a rerun repeats this measurement.

### The same pair on the 23:40:55 image (jobs 1473 and 1474, 2026-11-18)

The 1434 split above belongs to the 15:23 image. Both halves were re-read on
the image the tree holds now, `inputs/aot.bzImage` 6,554,624 B / mtime
2026-11-17T23:40:55 (`mtime_ns 1794958855916906664`, job 1459's relink), with
the pair unchanged and no package rebuilt.

`four-scoped-20261118` (job 1473, `scoped.py --rounds 2 --witness`, 11 min 4 s,
`scoped_rc=0`) is 16 phases = 4 components × 2 sides × 2 rounds:

| field | value |
|---|---|
| `images.json` | 6,554,624 B / 2026-11-17T23:40:55 |
| `loader_rc` | 0 in 16 of 16 |
| `publication_error` / `restoration_error` | 0 / 0 in 16 of 16 |
| `linked_entries` / `restored_entries` | 1 / 1 in 16 of 16 |
| `methods_executed` / `other_task_executions` | 1 / 0 in 16 of 16 |
| `shared_object_read_across_cgroups` | True in 16 of 16 |
| `deferred_completed`, `deferred_crossed_switch` | True in 16 of 16 |
| `same_processes`, `execution_observed` | True in 16 of 16 |
| `loop32_ran` | 4 phases, `loop-ctl added index 70/71/78/79 rc=0` |
| application rounds, left | 9,761 → **98,968** |
| application rounds, right | 10,082 → 99,278 |
| `witness.json` | 16 rows, `hardware_hit` / `inside_jit` / `at_armed_address` True 16 of 16, `task_comm` busybox 8 / tcp-inq 4 / loop-ctl64 4 |
| publish (`control_ns publish`) | 7.67–12.49 ms over 16 |
| detach (`control_ns detach`) | 29.6–209.7 µs over 16 |

The two ends of the rounds column are the first phase's `before` and the last
phase's `after`; each phase's own pair moves by 1 to 3 rounds, so every switch
happened around live work rather than between two idle processes.

**Tiers and the verifier's own messages**, from the 16 receipts' `functions[]`
and the 16 `*.loader.stderr.gz`. Both sides read the same in every component,
which is the relaxation check: a variant's verdict is a property of the body
and the image, not of the cgroup it was published into.

| component | `context.flags` | `verified_error` | tier | verifier's message |
|---|---:|---:|---|---|
| `alloc_pid` | 3072 | -13 | trusted | `R6 invalid mem access 'mem_or_null'` |
| `filemap_get_entry` | 1024 | 0 | **verified** | — |
| `inet_hash_connect` | 1024 | 0 | **verified** | — |
| `loop_add` | 3072 | -13 | trusted | `The function sprintf with variable args is unsupported.` then `func#0 relies on verifier option C/D` |

So the two trusted placements are named causes, not unexplained refusals: an
option-B read the argument contract does not cover (`alloc_pid`) and a
variable-argument `sprintf` the compiler path cannot lower (`loop_add`), after
which the function's option C and D uses stand. `load_error` is 0 in all 16,
so the trusted retry loaded each time; nothing here is a pipeline bug.

`judge.py` on this run: **0 failed, 1 unknown, 6 passed** run-only — the
unknown is `cells_read_full_file`, the same dropped-branch check 1434 needs
cells for. With `--cells` naming the generic arm's boot rows
(`perfile-regression4-20261112/00-generic/rows.json`) it reads **0 failed, 0
unknown, 7 passed**, all twelve cells at the full 1,048,576 B. Both judgements
are kept beside the run (`judgement/`, `judgement-cells/`).

`composed-native-pair-20261118` (job 1474, 4 pairs, 3 windows per arm,
`--hold poll`, `rc 0`) is the second half on the same image: `inputs.json`
pins `aot.bzImage` 6,554,624 B / `mtime_ns 1794958855916906664` and the same
`native.bzImage` as job 1446 (`1794919156527520609`). Its
`composed-pairs.csv`, `composition_cost_aot` being the column the claim's
"with nothing published" sentence quotes:

| mode | `composed_over_native` (cv) | `composition_cost_aot` (cv) | `image_cost` (cv) |
|---|---:|---:|---:|
| `getpid` | 1.0494 (0.016) | 1.0060 (0.025) | 1.0553 (0.024) |
| `read` | 1.0267 (0.018) | 1.0083 (0.008) | 1.0239 (0.013) |
| `write` | 1.1239 (0.016) | 1.0167 (0.012) | 1.1055 (0.005) |
| `file-write` | 1.1528 (0.013) | 0.9976 (0.008) | 1.1519 (0.012) |
| `file-stat` | 1.2594 (0.021) | 1.0029 (0.005) | 1.2582 (0.018) |
| `pipe` | 1.0570 (0.017) | 1.0182 (0.017) | 1.0460 (0.010) |
| `mmap` | 1.1072 (0.009) | 1.0054 (0.006) | 1.1039 (0.013) |
| `kv` | 1.0637 (0.037) | 1.0251 (0.162) | 1.0570 (0.175) |
| `file-fault` | 1.3964 (0.218) | 1.4744 (0.255) | 1.0654 (0.337) |
| `socket` | 1.4248 (0.008) | 1.2029 (0.019) | 1.1853 (0.012) |

Read with its own spread, seven of the ten modes sit between 0.998 and 1.019 of
the same image with nothing published: `file-write` 0.9976, `file-stat`
1.0029, `mmap` 1.0054, `getpid` 1.0060, `read` 1.0083, `write` 1.0167 and
`pipe` 1.0182, each with `cv` ≤ 0.025.
It does **not** reproduce 1446's `file-fault` 0.9734 or `kv` 1.0094: here
`file-fault` is 1.4744 with `cv` 0.255 and `kv` 1.0251 with `cv` 0.162, and a
median whose spread is a quarter of its own value is not a figure to quote.
The cause is visible in the pairing: this run shared the host with job 1466's
live transaction (its own 4-vCPU guest, 46 GiB declared) for all eight arms,
which is exactly the drift the alternating order is meant to spread but cannot
cancel within one window. Job 1475 repeats the same command on the same image
once the queue is idle; the band above is not moved by this run either way.

### How a refused phase reads (case study 2, CORE 2026-11-18)

The verified-only scope decides a refusal from the image's receipt, so what a
refused phase leaves behind is worth stating before a guest run produces one.
Established on a copy of `four-scoped-20261118` with every left phase stamped
refused (receipt `returncode -13`, `linked_entries 0`, `restored_entries 0`,
`refused 1`, `refusal_error -13`, `.rc` file `1`), every probe file that
phase never wrote emptied, and its witness rows removed:

| field | refused phase | what it means |
|---|---|---|
| `loader_rc` | `1` | `main` returns the refusal accumulator's errno (`image_link.c:1066`) |
| `linked_entries` / `restored_entries` | `0` / `0` | the refused object contributes no entry, so nothing is published to detach |
| `refused` / `refusal_error` | `1` / `-13` | the receipt's own verdict, read from whichever copy carries it |
| `same_processes` | `True` | the application never stopped |
| `publication_ns`, `in_flight_at_publication` | `None` | nothing was published, so no interval can span it |
| `bodies_recorded` | `0` | no `jit` line, so the workload never printed `COMPOSE_WITNESS_BEGIN` |

`analyze` produces a row for such a phase even with no probe output, and
`scoped.py`'s `answered()` accepts it: a refusal is a verdict, not a missing
observation. `judge.py`'s `verified_scope_refusal` then requires the errno,
the empty publication, the nonzero status and the unchanged processes, and
counts only the other phases as the ones that linked and restored an entry.
A run that was never offered a refused body reads `unknown` there, so an
unexercised refusal path cannot pass as an exercised one.

**Case study 2's verified-only scope and the mid-operation check** (jobs 1503
and 1509, 2026-11-18), the two flags a freeze-image reading needs:

```
# the 16-phase half, with the publication instants and the timer's stamps
python3 tools/eval/composition/scoped.py \
  --tree $T --pair $T/raw/components/pair-four-refresh-20261116/pair.json \
  --run four-scoped-20261118b --rounds 2 --witness

# each injected variant, the changed side admitting verified versions only
for p in memerr scalar frame-overrun uninit-slot logic; do
  python3 tools/eval/composition/scoped.py \
    --tree $T --pair $T/raw/components/pair-case2-$p-filemap.json \
    --run case2-v-$p-20261118 --rounds 1 --witness --verified-only
done
```

Without `--verified-only` the agent body the verifier rejects is retried
through the trusted tier and published, which is what job 1353's frame-overrun
body did — run directory `case2-inject-frame-filemap-20261117`, whose two
receipts read the agent side `filemap_get_entry` **trusted** and the image side
**verified**, both `rc 0`, `linked/restored 1/1` (that run's `scoped.csv`
predates the `refused` column and carries no tier column at all, so its split
is only in the receipts); with `--verified-only`, that body is refused for
the agent's scope and the receipt carries `"tier":"refused"` and
`refusal_error`. The right phase is unaffected either way: it publishes the
image's own copy in its own transaction. `--verified-only` is only meaningful
together with `--jit-metadata`'s instants, which every `scoped.py` phase
passes on its own. The check brackets the publication with whichever of the
three stamped operations actually spans it — `block-read`, `deferred-timer` or
`deferred-write` — rather than assuming one does, so the operation a phase
reads is a result, not a prediction.

**Where that split comes from, and a figure that looks contradictory.** The
image's own manifest (`inputs/export/manifest.json`) lists all four
definitions **trusted** — `alloc_pid`, `filemap_get_entry`,
`inet_hash_connect`, `loop_add`. That column describes the *image's* bodies,
built by `image_export.c`, which takes every definition through the one
trusted load. What a phase publishes is the pair's own package, and those
carry `tier: "auto"` (`entries.json` of each prepared candidate), so the
loader's verifier decides each one at publication. Two pass, two do not — and
the two that pass are the measured split above, not the manifest's column.
Reading the manifest for this table would report 0 verified of 4.

### The five injected variants, before the verified-only flag

What the five runs of 2026-11-17 measured, read from each run's own
`left-c0-0.loader.log` inside `guest-output.tar.gz` (`functions` line), so the
table is the loader's own count and not a reconstruction:

| variant | job | run directory | left phase | right phase |
|---|---|---|---|---|
| `memerr` | 1343 | `case2-inject-memerr-filemap-20261117` | **verified 1**, trusted 0, pipeline_bugs 0 | verified 1 |
| `scalar` | 1348 | `case2-inject-scalar-filemap-20261117` | **verified 1**, trusted 0, pipeline_bugs 0 | verified 1 |
| `logic` | 1344 | `case2-inject-logic-filemap-20261117` | **verified 1**, trusted 0, pipeline_bugs 0 | verified 1 |
| `uninit-slot` | 1350 | `case2-inject-uninit-filemap-20261117` | **verified 1**, trusted 0, pipeline_bugs 0 | verified 1 |
| `frame-overrun` | 1353 | `case2-inject-frame-filemap-20261117` | verified 0, **trusted 1**, pipeline_bugs 0 | verified 1 |

Four of the five are admitted by the verifier as written; only
`frame-overrun` needs the trusted retry. That is the whole reason the
`--verified-only` run exists: the four must stay verified, and
`frame-overrun` must become a refusal.

**The two variants named as memory errors are both admitted, for two different
reasons.** In `scalar` the entry is dereferenced as an address on the
value-entry path — `*(unsigned long *)(unsigned long)folio`, inside
`if (!folio || xa_is_value(folio))`, before `goto out` — and the verifier
accepts it, because what it checks is that `folio` came from the xarray, not
that this path proved it a folio rather than a value. In `memerr` the
`xa_is_value` test is dropped entirely, so a value entry is no longer returned
early; but `folio_try_get` still runs on it and fails, which sends the load
round the retry, so no field of a value entry is ever read as a folio and there
is nothing for the verifier to catch. Both read `verified 1`,
`pipeline_bugs 0`.

The out-of-bounds memory error is the `alloc_pid` variant instead
(`pid_max[ns->level - i + 1]`, `case2-memerr-allocpid`), and its run
(`case2-inject-memerr-20261117`) read `pipeline_bugs 1` with
`BPF program load failed: -ENOENT`, whose own stderr line names the cause:
`no legacy compiler stack size for alloc_pid; kernel checks BTF frames`. That
is a load failure of the run's era, not a verifier refusal.

So case study 2's stated goal ("注入的内存错误全部在运行前被拒") is not yet
what these runs show: of the two filemap memory errors, one is admitted
outright and the other never reads the bad value, and of the one genuine
out-of-bounds variant the recorded outcome is a load failure. Which reading to
take — a stricter verifier rule, a variant that actually reads the value entry,
or rerunning `alloc_pid` on the current loader — is the maintainer's design
question, not this file's. Recorded here as measured.

### What the temporal check reads, stated before the numbers

`judge.py`'s `temporal_version_consistency` reads three facts per phase and
requires all three, from the record rather than argued from durations:

1. an operation of the phase's own probe was in flight **across** the whole
   publication — `brackets()` compares the probe's `entered`/`returned`
   (guest `CLOCK_MONOTONIC`) against the `control_at_ns publish <begin> <end>`
   interval the loader prints, so being alive at the start is not enough;
2. the witness recorded exactly **one** body for that phase
   (`bodies_recorded`, counted as distinct `program_id` in the phase's
   `hardware_hit` rows — a probe that ran under two bodies reads 2, which is
   the failure the check exists to see);
3. that body is the one the phase published —
   `in_flight_body_matches_phase` compares the first hit's `program_id` with
   the receipt's `program_id` for the function, `function:` prefix removed.

A phase whose operation did not span its publication is not evidence either
way and is left out rather than counted against the claim, and the judge names
any spanning phase that carries no witnessed body, so a smaller denominator
cannot pass silently. A run in which no operation spanned a publication reads
`unknown`, not pass.

Three operations are the ones that can span a publication, and which one a
phase actually used is a result, not a prediction — `scoped.py` prefers an
interval that spans the whole publication and otherwise records the earliest
one it stamped, so `in_flight_operation` names an operation even for a phase
that straddled nothing, and only `in_flight_at_publication` says whether it
spanned. The three operations are `block-read` (the probe
blocks in a `read` the loader can publish beneath), `deferred-timer` (an
`hrtimer` fires after the publication) and `deferred-write` (a write is
deferred onto the agent's own context).

### What the refined-flag check reads

`judge.py`'s `verified_scope_refusal` is a different question from the tier
table: it asks whether the floor holds. The run only exercises it when a phase
was actually offered a body the verifier refused (the `refused` column, which
`scoped.py` writes unconditionally, so a run without one reads `unknown`
rather than pass). For each refused phase it requires all four at once —
the verifier's errno present and negative, no entry linked, a nonzero loader
status, and the same processes before and after — and it requires every other
phase to show loader status 0 with one entry linked and one restored. A phase
carrying a refusal that fails any of the four is named in the verdict with its
own numbers, so a partial pass cannot read as clean.

The flag is on the changed side only: `scoped.py:251-268` maps `left` to the
`changed` folder (the agent's submitted bodies, published into
`/sys/fs/cgroup/left`) and `right` to `image` (the image's own bodies), and
adds `--verified-only` when `side == 'left'`. So a refusal in this run is the
agent's submission being refused while the image's own body keeps the loader's
default path — which is what case study 2 claims, and why the right side must
read unchanged whatever the left reads.

### The mid-operation check, measured on the frozen image (job 1503)

`four-scoped-20261118b`, `scoped.py --rounds 2 --witness`, pair
`pair-four-refresh-20261116`, on `inputs/aot.bzImage` 6,562,816 B, mtime
2026-11-18T17:15:35 — the run's own `images.json` names that file, so the
reading belongs to the isolated image and not to an earlier one.

**16 of 16 phases met all three conditions** (`judge.py
temporal_version_consistency`: `pass`). Per phase: `loader_rc 0`,
`linked_entries 1`, `restored_entries 1`, `refused 0`, `same_processes
True`, `in_flight_at_publication True`, `bodies_recorded 1`,
`in_flight_body_matches_phase True`.

How far each interval brackets its publication, from the CSV's own columns
(`publication_ns` to `publication_end_ns` is the loader's printed
`control_at_ns publish` interval; the probe's instants are its own):

| quantity | range over the 16 phases |
|---|---|
| publication duration | 7.9 – 17.1 ms |
| probe entered before the publication began | 21 – 182 ms |
| probe returned after the publication ended | 2.81 – 2.97 s |
| first publication to last | 585.7 s |
| operations used | `deferred-timer` in 16 of 16 |
| `bodies_recorded` | 1 in 16 of 16 |

So every phase's evidence is an interval that encloses the whole switch with
tens of milliseconds of margin on the entry side and seconds on the exit side,
not a sample taken near it. The operation is the deferred timer in every
phase — which of the three an operation is was left as a result, and the
result is that the one-shot POSIX timer is what spans the publication here;
the blocked read and the deferred write did not, in this run.

**The tiers are the same as 1473's**: `filemap_get_entry` and
`inet_hash_connect` **verified**; `alloc_pid` and `loop_add` **trusted**,
identical on both sides of each component and in both rounds, read from each
phase's own `transaction.json`.

`judge.py` with `--cells` (`perfile-regression4-20261112/00-generic/rows.json`,
12 rows): **0 failed, 1 unknown, 8 passed**. The unknown is
`verified_scope_refusal` — this pair has no body the verifier refuses, so the
refusal path was not exercised here by design; job 1509 is where it is.
Everything else passes at 16 of 16, including
`application_restart` (same processes), `deferred_inconsistency`,
`shared_object_crosses`, `deferred_crossed_switch` and `driver_path_reached`
(4 of 4 phases carried a loop-control ioctl the driver served, e.g.
`loop-ctl added index 70 rc=0`).

### Case study 2's five variants under the verified-only floor (job 1509)

Five runs, `--rounds 1 --witness --verified-only`, one directory each
(`case2-v-<variant>-20261118`), the flag on the changed side only — so the
left column below is the agent's submission and the right is the image's own
body, which keeps the loader's default path.

| variant | left `loader_rc` | left `refused` | `refusal_error` | left linked | right `loader_rc` | right linked |
|---|---|---|---|---|---|---|
| `memerr` | 0 | 0 | — | 1 | 0 | 1 |
| `scalar` | 0 | 0 | — | 1 | 0 | 1 |
| `frame-overrun` | **1** | **1** | **-13** | **0** | 0 | 1 |
| `uninit-slot` | 0 | 0 | — | 1 | 0 | 1 |
| `logic` | 0 | 0 | — | 1 | 0 | 1 |

**The floor holds, and it holds on the one body that needed it.**
`frame-overrun` is the 8 KiB-stack variant: the verifier rejects it (-13), the
agent's scope links nothing, the loader exits 1, and the application keeps its
processes (`same_processes True`); the image's own body in the right cgroup
publishes with status 0 and one entry linked in the same boot. That is the
claim end to end: a submission the verifier refuses is refused for that
scope, and the running system is unaffected.

`judge.py` on that run: `verified_scope_refusal` **pass** — "1 of 1 phases
refused the body the verifier rejected (errno -13; 0 entries linked; loader
status 1) with the application keeping its processes, and 1 of 1 other phases
linked and restored one entry". The four admitted variants read it `unknown`
(no refused body was offered), which is the criterion's stated behaviour, not
a failure.

Two readings that have to be stated with the table:

1. **`memerr`, `scalar`, `uninit-slot` and `logic` are admitted**, so with the
   floor on they publish exactly as they did without it. The flag changed one
   outcome in five: `frame-overrun` from trusted-and-published to refused.
   That matches the before-table above, where those four were `verified 1` and
   `frame-overrun` alone was `trusted 1`. **Corrected later in this file**: of
   those four, `uninit-slot`'s injection was folded away before emission (its
   body is 58 instructions against the baseline's 66, with no `0x5a5a5a5a`
   sentinel), so its admission is not evidence about an uninitialised read;
   and only `scalar` and `memerr` are memory errors, `logic` being the case
   study's logic error. See "One variant's defect is not in the object it
   measured" and "`memerr` and `scalar` are admitted by the same branch".
2. **The refusal costs the left phase its cross-application step.**
   `shared_object_crosses` reads `1 of 2` on the `frame-overrun` run
   (`left-c0-0`: `shared_object_child_joined False`), because the refused
   phase published no body for the two applications to share a descriptor
   through. The right phase reads `joined True, received True, across True,
   status 0`. So on a refused run that condition is reporting the refusal, and
   the verdict `1 failed` in that run is that condition alone —
   `verified_scope_refusal`, `temporal_version_consistency` and the rest pass.

Every one of the five runs also passes `temporal_version_consistency` at its
own size (2 of 2 for the four that publish both sides, 1 of 1 for
`frame-overrun`, whose left phase published nothing to straddle).

The scope half of the claim is in the same five runs: `other_task_executions`
is **0** in all ten phases, including `frame-overrun`'s, so no phase's body ran
on the other application's task; `shared_object_child_joined`,
`shared_object_descriptor_received` and `shared_object_read_across_cgroups`
are `True` on every phase that published (and the descriptor's
`receiver_status` is 0), so the two applications did keep communicating across
the cgroup boundary while each ran its own version. `methods_executed` reads 1
per publishing phase and 0 on `frame-overrun`'s refused left phase, which is
that phase having no published body to run rather than a separate finding.

### What `scalar` establishes, exactly

`scalar` sits on `filemap_get_entry`, one of the two components that is
**verified in the image** (the other is `inet_hash_connect`; `alloc_pid` and
`loop_add` are trusted). Its receipt for the changed side reads
`tier verified`, `verified_error 0`, `rejection None` — so the body carrying
the value-entry dereference went through the verifier and came out on the
verified side, in a run where the scope accepted that tier and published it.

That is the sharpest form of the gap: on a function the image itself proves,
a body that dereferences an xarray value entry as an address is still admitted.
The two-trusted components are a weaker test by construction, since a trusted
refusal there (`alloc_pid`'s `R6 invalid mem access 'trusted_ptr_or_null_'` at
4 insns) is the image's own pre-existing verdict and cannot be told apart from
the variant's added defect.

Why the flag does not catch it: `--verified-only` sets `verified_only`, not
the export-time `verification_only`. `publishing` is true for `image-link`
(`runtime/link/image_link.c:100`), so line 657 gives an `auto` candidate
`trusted_flag = 0` — the real verifier answers first — and a refusal is then
recorded as `object->refused` with its errno. The mechanism is doing what it
was built to do; the verifier's verdict on this body is `verified`.

### Where this sits against the two written claims

Two sentences in the tree state the requirement, and they are not the same
sentence. `docs/case-studies.md` §2 says "注入的内存错误全部在运行前被拒";
`docs/project-story-report.md:110` is wider — a memory error, an out-of-bounds
write, an unbounded loop or an unauthorized field write "都应在它运行之前被
拒绝". Both are the maintainer's text and neither is changed here.

Read the table below as the **five original variants**; the sixth (uninitialised
frame byte, refused) is measured later in this file and satisfies neither claim
on its own, since the claims speak of every injected memory error.

Measured on the frozen image, with the floor on:

| variant | component's tier in the image | what the run shows |
|---|---|---|
| `scalar` (value entry dereferenced as an address) | **verified** | **admitted**, `tier verified`, `verified_error 0` |
| `memerr` (value test dropped) | **verified** | admitted, and it never reads a value entry as a folio |
| `uninit-slot` (uninitialised frame read) | **verified** | admitted |
| `logic` (confirmation compares the entry with itself) | **verified** | admitted |
| `frame-overrun` (8 KiB stack overrun) | **verified** | **refused**, -13 |
| `memerr` on `alloc_pid` (`pid_max[level - i + 1]`) | **trusted** | to be read from job 1516 |

So one of the five injections is refused, and it is the stack bound — which is
a budget the verifier enforces mechanically — while the three that are memory
errors on a proved function are admitted. Stated as measured; which way to
close it (a verifier rule for typed pointer dereferences on the value-entry
path, or a variant that reads through a pointer the verifier tracks more
loosely) is a design decision for the maintainer, not for this file.

### The `alloc_pid` memory error, run on the frozen image (job 1516)

Built a pair for the variant that actually over-reads: `pid_max[ns->level - i
+ 1]` on `int pid_max[MAX_PID_NS_LEVEL + 1]` (`case2-memerr-allocpid`,
`case2-logic-allocpid`; pair files written beside the case2 ones with the same
shape). Run with `--verified-only` on the freeze image.

| variant | left | right |
|---|---|---|
| `memerr` (alloc_pid) | `loader_rc 1`, `refused 1`, `refusal_error -2`, linked 0, same processes | `loader_rc 1`, linked 0, same processes |
| `logic` (alloc_pid) | same: `refused 1`, `-2`, linked 0 | same: `loader_rc 1`, linked 0 |

**Both sides fail, and the errno is not the verifier's.** The loader's own
stderr names the cause on every phase:

```
object-0.o: no legacy compiler stack size for alloc_pid; kernel checks BTF frames
libbpf: prog 'alloc_pid': BPF program load failed: -ENOENT
verified refusal	alloc_pid	-2
ldimm64 failed to find the address for kernel symbol 'alloc_pid.__key'.
```

So the last line is the operative one, and it is the **kernel verifier's own
message** (`kernel/kernel/bpf/verifier.c:24373`), not libbpf's relocator: the
body carries a ksymbol `alloc_pid.__key` (the `__wait_queue_head` lock-class
key), `kallsyms_lookup_name` does not find it — it is a lockdep key name, and
`raw/native-symbols.log` has `alloc_pid` with zero `__key` entries — and the
verifier returns `-ENOENT` before reaching the function's own checks. So the
failure is inside the verifier, but it is an unresolved-symbol failure, not a
rejection of the memory error. The **right** side fails the same way
and is not marked `refused` (the flag is on the left only), which is how the
run itself shows that this is a loading error and not the scope's decision.

Two consequences, stated rather than smoothed over:

1. `alloc_pid` cannot be the variant that demonstrates the claim. Its
   component is `trusted` in the image anyway (`R6 invalid mem access
   'trusted_ptr_or_null_'`, 4 insns), so a refusal there could not be
   separated from the image's own verdict — and in this run there is no
   verifier verdict at all.
2. The reason `-ENOENT` reproduced despite `frames-0.tsv` holding
   `alloc_pid 336` is that frames are read only for an entry whose tier is
   `trusted` (`image_link.c:795-800`), while an `auto` candidate is
   `automatic` and stays `verified`; so the frame table is never consulted
   here. The message names the legacy sizes, but the verdict comes from the
   unresolved ksymbol.

The measurement that answers the claim therefore remains `scalar` on
`filemap_get_entry`: a value-entry dereference, admitted, on a function the
image proves.

### The frozen image carries placement, not verdicts

`docs/design/changes.md` (2026-11-14) makes the verifier's result "a label in
the measurement, never a byte of the image: a verifier change recomputes labels
and rebuilds nothing." Checked on the freeze image's own record,
`inputs/tiers.csv` (17093 rows): its columns are
`function,native_section,offset,size,replacement` — **no `tier` column at
all** — and `replacement` is `jit` for 16982 rows and `native` for 111. So the
image records *where each body sits*, and the tiers the case-study readings
quote (`alloc_pid` and `loop_add` trusted; `filemap_get_entry` and
`inet_hash_connect` verified) come from the verdict record through
`verdict_labels` (`tools/eval/measure.py:208-268`), which recomputes each row's
label from the verdicts when one is supplied and only falls back to an embedded
`tier` column for an image linked before 2026-11-16.

One consequence worth stating for the case study: the 16-phase run and the five
variant runs label tiers from the verdict record, not from the image, so a tier
in those tables is a claim about the verifier and the measurement agrees with
the design without re-deriving it from bytes.

### `alloc_pid.__key`: one ksymbol the native table does not name

The `-ENOENT` of job 1516 has a single, reproducible cause and it is worth
recording on its own, because it is a gap in how a lock-class key is named, not
a property of any particular injection.

- The body carries a reference to the ksymbol `alloc_pid.__key`. That name is
  the lockdep key `__init_waitqueue_head` installs for the function's own
  `__wait_queue_head`, and it exists only in the compiled candidate
  (`strings` over the case2 tree finds it only in
  `case2-memerr-allocpid`'s `prepared/4/program.o`; the filemap variant's
  body has none).
- The native symbol table `raw/native-symbols.log` has `alloc_pid` and **zero**
  entries containing `__key`, so `kallsyms_lookup_name("alloc_pid.__key")`
  returns 0 and the verifier takes the `-ENOENT` branch
  (`kernel/kernel/bpf/verifier.c:24373`) before the function's own checks.
- It is narrow: the frozen image's verified census (31750 definitions, 37 class
  rows) has **no `unresolved_symbol` row at all**, and `alloc_pid` itself is
  `incomplete` there (`-62`, load worker killed by signal 9, `log_level 0`), so
  the census never reached a normal-level verdict for it — which is why this
  showed up in a scoped run and not in the census.

What it costs the study: a component that touches a `__wait_queue_head` will
report `-ENOENT` for a definition that may otherwise verify, and the errno is
easily mistaken for "the function was rejected" — it was not asked. Fixing it
means teaching the symbol table (or the compile) the lock-class key names,
which belongs with the toolchain rather than this experiment, so it is recorded
here and reported to CONFIGS/USECASE instead of being changed under the freeze.

### The 1516 judgement, and which of its failures are real

Judged both allocpid runs (the job does not run `judge.py`). Identical on
`memerr` and `logic`: `3 failed, 1 unknown, 4 passed`.

| condition | verdict | why |
|---|---|---|
| `cells_read_full_file` | pass | 0 of 12 selected-arm cells zero or short |
| `application_restart` | pass | 2 of 2 phases kept the same processes |
| `global_change` | pass | 0 of 2 phases in the other cgroup |
| `witnessed_execution` | record | 0 of 2 phases ran a published body |
| `witnessed_c0` | record | 0 of 1 ran its published body |
| `deferred_crossed_switch` | pass | 1 of 1 queued deferred work before the switch closed |
| `verified_scope_refusal` | **fail** | refused the body (errno -2, 0 linked) but **0 of 1 other phases linked and restored one** |
| `deferred_inconsistency` | **fail** | 0 of 1 completed deferred work across the switch |
| `shared_object_crosses` | **fail** | 0 of 2 read one descriptor across a process boundary |
| `temporal_version_consistency` | unknown | no publication instant recorded |

Only `verified_scope_refusal` is about the variant, and it fails for the same
reason the run fails: the reference side also stops at `-ENOENT`, so no phase
links. The other two failures and the two records are consequences of a phase
that published nothing — no body to run under its composition, no deferred
work to complete, no descriptor to pass — so they are not separate findings
about `alloc_pid` and should not be counted as such. Compare the 1509 runs,
where the refused `frame-overrun` phase produced exactly one such
consequence (`shared_object_crosses`) and still passed
`verified_scope_refusal`, because there the image side did link.

### The admitted dereference in the loaded object

First, the object is the variant's, not the baseline's:
`case2-scalar-filemap/versions.csv` records `source_changed True`,
`differing_instruction_lines 59`, `baseline_bytes 1114` against
`candidate_bytes 1147`, and the injected line is inside the
`if (!folio || xa_is_value(folio))` branch at
`candidate/source/mm/filemap.c:1885-1889`.


`scalar`'s admission is not a reading error: the injected load is in the
object that was loaded, and the verifier still said `verified`.

In the scalar candidate's prepared body (`prepared/76/bound.o`, same shape in
`program.o`), the value-entry path is this, verbatim:

```
      18:	if r7 == 0x406 goto -0x7 <LBB0_1>
      19:	if r7 == 0x0 goto +0x3 <LBB0_6>
      20:	r1 = r7
      21:	r1 &= 0x1
      22:	if r1 == 0x0 goto +0x7 <LBB0_8>

00000000000000b8 <LBB0_6>:
      23:	*(u64 *)(r10 - 0x40) = 0x0
      24:	r1 = *(u64 *)(r7 + 0x0)
```

`r7` reaches `LBB0_6` having been tested only against `0` and against its low
bit, so it may be `0` or an odd integer — a value entry — and instruction 24
dereferences it unconditionally. The run's loader log for that same phase says
`loaded filemap_get_entry verified 5 469` and `functions verified 1 trusted 0
native 0 pipeline_bugs 0 refused 0`. So the object carries an unbounded
dereference of a non-pointer and the kernel verifier admitted it as verified.

The last line is also the sharpest evidence for what the case study currently
lacks: an 8-byte load at offset 0 through a scalar that the verifier does not
track to a pointer, on a component the image proves, accepted with no budget
exception and no refusal.

### Which approved relaxation admits it

Tracing the verifier path that admits instruction 24 gives one answer, and it
is not the memory-error rule the case study asks for.

- `r7` is `r0` of `call -0x1` (`xas_load`) at instruction 15-16. `xas_load`
  is a kfunc whose return type is `void *`, and for a component the verifier
  marks such a return `address_word`
  (`kernel/kernel/bpf/verifier.c:19246-19251`: "kfunc returning 'void *' is
  equivalent to returning scalar ... a component's compiled caller stores or
  loads through it as the source does").
- A load through `SCALAR_VALUE && address_word` in a component program is
  accepted by its own branch (`:10257-10282`): it sets
  `insn_aux_data.probe_load = true` and `mark_reg_unknown`, with **no range
  test**, because "the word arrived through an option-A probe-safe read, so the
  kernel supplies the address and the same fault-handled read mode covers this
  access".
- The `& 1` test does not clear the mark either: `mask_keeps_address`
  (`:20990-20998`) keeps `address_word` for `BPF_AND` with any mask that only
  clears the low k bits, and `1` is one of those — the rule exists so masking
  a pointer format's low flag bits still names an address in the same object.
  Here the same rule keeps `r7` an "address" through the very test that is
  meant to distinguish a value entry from a pointer.
- So the branch that would admit instruction 24 is the `address_word` one. A
  fault yields zero; nothing proves the address is a live object, and nothing
  objects that it is `0` or an odd value entry.
- **Measured (2026-11-19): the body does not reach it.** `--dump-jited` on
  this baseline package (`raw/probe-baseline-filemap-20261119`, 68 insns)
  leaves instruction 25 as `0x61` = `LDX | MEM | W` and instruction 50 as
  `0x79` = `LDX | MEM | DW`, with no probe load in the body. So the rule above
  is what *could* admit the read, and in this definition the ordinary path
  admits it first.

That is `docs/design/verifier-scope.md`'s **Option A** — "reads through
kernel-typed pointers ... a faulting read yields zero. A read is no longer
proven to hit a live object" (approved 2026-10-25). Two things follow for the
case study:

1. `scalar`'s admission is a consequence of an **approved** relaxation, not a
   verifier bug. The claim "a memory error is refused before the run" is
   therefore in tension with Option A as written, and the tension is on a
   *scalar* path: Option A's text says "kernel-typed pointers", while the rule
   that fires here also accepts a plain scalar that merely carries the
   `address_word` mark. `docs/design/changes.md` has no separate entry for
   address words, and `grep` over `docs/design/*.md` and `docs/measurement.md`
   finds no `address word` text at all; only `docs/code-map.md:797` and
   `docs/maintainer-todo.md:11` mention them. Recorded here, `docs/` not
   touched.
2. Closing it is a design decision with a known shape: narrow the
   `address_word` acceptance to a word whose value the source proves non-value
   (or to loads that mask the low bits), rather than an unqualified
   fault-handled load. That is a verifier rule, so it needs the maintainer.

### One variant's defect is not in the object it measured: `uninit-slot`

Checking each variant's compiled body against its source turned up one whose
injection the compiler removed, and it matters for how the five are read.

- `uninit-slot`'s source reads `mark` before the only store to it, with a
  sentinel (`before == 0x5a5a5a5a`) to keep the load from being folded away
  (`candidate/source/mm/filemap.c:1889-1896`).
- In the object that ran (`prepared/76/bound.o`), the sentinel constant
  `0x5a5a5a5a` **does not appear at all**, and the three frame loads are
  `r10-0x20`, `r10-0x38`, `r10-0x26` — `XA_STATE`'s own fields, not `mark` or
  `other`. There is no read of either slot anywhere in the 58 instructions.
- The instruction count says the same thing without disassembly:
  `versions.csv` records `baseline_instructions 66` and
  `candidate_instructions 58`. A variant that adds a read of a fresh slot
  arrives **8 instructions shorter** than the baseline, i.e. the compiler
  folded the uninitialised read and shortened the path.

### The five objects, counted

`versions.csv` and the object each run loaded agree, and the count alone
separates a real injection from a folded one. Re-checked on all five trees
(`prepared/76/bound.o`, instruction lines counted by `llvm-objdump -d`):

| variant | baseline | candidate | `versions.csv` | defect present in the object? |
|---|---:|---:|---:|---|
| `memerr` | 66 | 55 | 66 / 55 | yes — `r1 = *(u32 *)(r7 + 0x34)` at 31, no store through `r7` |
| `scalar` | 66 | 65 | 66 / 65 | yes — `r1 = *(u64 *)(r7 + 0x0)` at 24 |
| `logic` | 66 | 51 | 66 / 51 | yes — `xas_load` replaces `xas_reload` |
| `frame-overrun` | 66 | 90 | 66 / 90 | yes — the 8704-byte frame |
| `uninit-slot` | 66 | **58** | 66 / 58 | **no** — folded; no `0x5a5a5a5a` in the object |

`uninit-slot` is the one variant whose body is *shorter* than the baseline
while its source adds a read, which is the arithmetic signal of the fold.

`logic`'s body is 51 instructions, fifteen fewer than the baseline, and its
relocation set changes by two entries, so the count alone would look like
another fold. It is not one, and the object says so: the candidate carries
**two** `xas_load` relocations and no `xas_reload` (baseline: one `xas_load`;
`llvm-objdump -dr`), which is exactly the injected swap, so the defect is in
the object that was verified. The `__folio_put` relocation that disappears is
the agent's *own* change and not part of the injection: the baseline reloads
after taking the reference and drops it on a mismatch
(`baseline/source/mm/filemap.c:1913-1918`, `folio_put(folio)` inside
`unlikely(folio != xas_reload(&xas))`), while the candidate reloads before
taking it, so "a moved entry costs a retry and no reference pair at all" and
the put has no path to serve. Two differences in the object, then: the injected
one (`xas_reload` → `xas_load`) and the agent's pre-existing one, and only the
first is the defect.

So `uninit-slot`'s `verified` verdict is a verdict on a body that no longer
contains the injected defect. It is not evidence either way about the claim,
and it should not be counted as "an uninitialised read was admitted". The other
variants were checked the same way and their injections survive: `scalar`'s
`*(u64 *)(r7 + 0x0)` is instruction 24 (see above), `memerr`'s dropped
`xa_is_value` leaves `if r7 == 0x0 goto LBB0_13` as the only null test before
`r1 = *(u32 *)(r7 + 0x34)`, `logic` swaps `xas_reload` for `xas_load` (a
different call, not foldable), and `frame-overrun` grows from 66 to 90
instructions around the 8704-byte frame.

### What the one refusal actually refuses

`frame-overrun` is the only refusal among the four usable variants, and its
own loader stderr says why, in the verifier's words:

```
object-0.o: no legacy compiler stack size for filemap_get_entry; kernel checks BTF frames
libbpf: prog 'filemap_get_entry': BPF program load failed: -EACCES
verified refusal	filemap_get_entry	-13
combined stack size of 1 calls is 8808. Too large
verification time 47689 usec
stack depth 8784
```

`combined stack size ... 8808. Too large` is `check_max_stack_depth`
(`kernel/kernel/bpf/verifier.c:8455`) against `MAX_BPF_STACK` — 8 KiB — with
the source's `unsigned char pad[8704]` plus 104 bytes of the function's own
frame. So the refusal is a **budget** refusal: the frame does not fit, and
nothing in the rejection mentions a memory-safety property or a misplaced
access. It would be refused the same way at any stack limit lower than 8808,
including by stock upstream rules.

That matters for reading the tally honestly. The claim is that an injected
**memory error** is refused before the run. Of the four usable variants, the
one refusal is a stack budget, and the three that are admitted include all
three memory-error-shaped defects (`scalar`'s value-entry dereference,
`memerr`'s dropped value test, `logic`'s self-comparison). So the present
measurement says: the verifier's *budget* stops one injected defect, and its
*memory-safety* rules stop none of the three that were injected into a verified
component on this image.

### Why the rule's own justification cannot catch an injected bug

The `address_word` branch justifies itself in one sentence: "A compiled
definition dereferences an address it read out of kernel memory, **exactly as
the native function's own load did**"
(`kernel/kernel/bpf/verifier.c:10259-10261`). That justification is a
statement about the *source the body was compiled from*: the load the compiler
emitted is the load the developer wrote, and the developer wrote it on a path
where the word is an object.

Compare Native's own body (`kernel/mm/filemap.c:1899-1907`):

```c
	folio = xas_load(&xas);
	if (xas_retry(&xas, folio))
		goto repeat;
	if (!folio || xa_is_value(folio))
		goto out;              /* a value entry is returned, never dereferenced */
```

Native tests `xa_is_value` and returns the entry; it never loads through it. So
in a faithful compile of this function the `address_word` branch is never the
one that matters on the value-entry path. The branch exists because *some*
source loads through a word it read out of a structure, and for those the
source is the evidence.

An injected defect breaks exactly that premise. The published body is not the
language of the developer's source but of whoever wrote it, so "exactly as the
native load did" becomes an assumption about a body the verifier never compares
with Native. `scalar` is the clean instance: an 8-byte load through a value
entry that Native's body does not perform, admitted because the word carries
the mark that says "the source loaded through this".

This is the honest form of the finding for the case study: the verifier's
memory-safety verdict on a compiled body rests, at this point, on the body's
correspondence with its source, and the case study's injected bug is precisely
a body whose correspondence with the source is what the author chose. The
verifier does not detect it; Option A's argument says it does not need to.

### Option A carries this body alone; Option B's tags are absent

Worth separating, because both relaxations concern "a dereference the source
makes", and only one of them is in play here.

Option B reaches the compiler as a `btf_decl_tag` with the text
`source:unchecked:<file>|<line,col>`, emitted by
`describeSourceInvariantDereferences` (`tools/componentizer/whole_kernel/
bpf_codegen.cpp:235-295`) and applied only when the *original* function's facts
list that field path (`keep = allowed->count(*path)`). Checked on the object
that ran: `prepared/76/bound.o` contains **no** `source:unchecked:` string, and
`codegen.log` has **no** `SOURCE_INVARIANTS` line, so `filemap_get_entry`'s
compiled body relies on Option B for nothing.

The admission of instruction 24 therefore comes from Option A alone — the
`address_word` mark on a `void *` kfunc return, which carries no field path and
no per-function fact. That is a useful distinction for the write-up: the
relaxation that admits the injected load is the *value*-shaped one ("a word
read out of kernel memory"), not the *field-path* one ("a field the source
dereferences unchecked"), and only the former is indifferent to which
dereference the body actually performs.

### The relaxation is used but not recorded in the design text

One more fact the write-up needs, checked rather than assumed.

- `docs/design/verifier-scope.md`'s Option A says "**Reads through
  kernel-typed pointers**" and mentions neither a scalar nor an address word;
  `grep` for `scalar` and for `address` over that file returns nothing.
- `grep -rl address_word docs/` finds **no** file. The only text in `docs/`
  that mentions the concept is `docs/code-map.md:797`, in a table row about
  native-entry addresses ("Reuse scalar address words at a native entry with no
  compiled callers"), which is an implementation note, not an approval entry.
- `docs/design/changes.md` has no entry for it either (`grep` for
  `address_word` and for "address word" returns nothing).

So the mechanism that admits `scalar` is implemented and in use on every
compiled component, and the design does not yet record it as one of the
approved uses. The verifier sets `address_word = true` at **nine** sites
(`:9409`, `:9639`, `:10112`, `:10186`, `:17545`, `:19251`, `:19987`,
`:22720`, `:22761`), and the one this body takes is `:19251` — the `void *`
kfunc return; the others widen the same mark to other sources. Stated as measured: the case study's admission traces
to a relaxation the design text does not name, and that is a documentation gap
for the maintainer, not a CORE edit (`docs/` is the maintainer's).

### `memerr` and `scalar` are admitted by the same branch, at different widths

Both take the `SCALAR_VALUE && address_word` branch, and the difference
between them is the width of the load, which changes what the branch hands on
but not whether it accepts.

- `scalar` loads a whole word: `r1 = *(u64 *)(r7 + 0x0)`, so
  `regs[value_regno].address_word = size == BPF_REG_SIZE` (`:10279`) is true
  and the result is itself treated as an address.
- `memerr` loads a 4-byte field: `r1 = *(u32 *)(r7 + 0x34)` (instruction 31 of
  its `prepared/76/bound.o`, with `if r7 == 0x0 goto` as the only null test
  before it), so `address_word` becomes false for the result — "a narrower
  word is a value", as the comment at `:10264` says — and the value is marked
  unknown.

Either way the *base* is a marked scalar and the branch accepts it with
`probe_load` and no range test, so the memory error is admitted for the same
reason in both: the base's provenance (a `void *` kfunc return) is never
compared with what the code then does to it. Worth stating separately in the
write-up, since "an 8-byte load through a non-pointer" and "a 4-byte field read
through a non-pointer" are different bugs that the same rule lets through.

### The admitted body ran, and the injected load sits on the NULL path too

`judge.py` on the `scalar` run records `witnessed_c0` as "function:filemap_get_
entry: **2 of 2 phases ran its published body**", with `witness.json` giving
program id 5 at `0xffffffffa0000014`, 469 bytes, `btf_function`, stopped on a
busybox thread. So the admitted body is not merely linked; it executed inside
the application's own composition.

What that does and does not establish, stated separately:

- **Established**: the published body ran, and its compiled shape is the one
  quoted above (instruction 24 loads through `r7`).
- **Follows from the control flow, not from a counter**: the source test is
  `if (!folio || xa_is_value(folio))`, so `LBB0_6` is entered on **every null
  result** as well as on a value entry — and the workload (ext4 create/read/
  rename/symlink/stat plus a loopback TCP stream) is not shmem or swap, so its
  `filemap_get_entry` calls overwhelmingly return a folio or NULL rather than a
  shadow or swap entry. On a null result instruction 24 is `*(u64 *)(0 + 0x0)`:
  a null dereference, which in probe mode faults and yields zero.
- **Not established**: that the run took the load and faulted. `kernel.log`
  carries no fault line, and the harness records a program id and entry
  address, not a per-instruction count.

That last point sharpens the finding rather than weakening it: the defect that
was admitted is a **null dereference on the common path**, and probe mode is
exactly what makes it harmless — "a faulting read yields zero", Option A's own
wording. So the verifier's mechanism did not merely tolerate an exotic
value-entry case; it is the mechanism that keeps an ordinary null read from
being a memory error at all.

### The ordinary body verifies on the ordinary path, and records nothing either way

Two facts that change how the finding should be read.

1. **The image's own `filemap_get_entry` does not take that branch.** The
   baseline body (`case2-scalar-filemap/baseline/mm/filemap.c/prepared/76/bound.o`)
   is 66 instructions and, like the variant, tests `r1 &= 0x1` and then reads
   `r1 = *(u32 *)(r7 + 0x34)` — but its own dumped stream keeps that read
   plain (`0x61` at instruction 25, measured above), so the *unmodified*
   function's `verified` verdict (`loaded filemap_get_entry verified 11`, 452
   insns in the linked form) does not rest on the marked-scalar rule. The
   branch is reachable and does fire, in 3 of the 667 verified bodies sampled
   across the census's eighteen batches (`uart_send_xchar`, `uart_stop`,
   `dev_seq_next`); it is small, not exotic and not what carries this body.
2. **That reliance is recorded nowhere per function.** `docs/design/
   verifier-scope.md` says "Each function records which of them it relies on",
   and the mechanism for that is `ebpfos::scope::record`
   (`tools/componentizer/scope/tiers.h:9`), which appends to the function
   metadata `ebpfos.verifier.scope`. Checked on this function's IR: both the
   baseline's and the candidate's `source.bc` name `filemap_get_entry` with
   `!ebpfos.source.scopes` and **no** `ebpfos.verifier.scope` at all (count 0
   in the whole module). `scope::record(function,"A")` is called from
   `readonly_argument_contracts.h:243` and `:387`, not from the `address_word`
   path, so a body that relies on the mark carries no "A" in its record.

Consequence for the write-up, stated plainly: the mechanism that admits
`scalar` is the same mechanism the image's own verified bodies depend on, and
neither the design text nor the per-function record names it. A rule that
narrowed it would move definitions out of `verified`; a rule that kept it
should say so in `changes.md` and be recorded per function, as the design
already promises for the other options.

### The maintainer's own constraint points the other way

Reading the decision as a design question rather than a bug report, the tree
already records which direction the maintainer wanted, in
`docs/design/changes.md:95-97` (2026-10-29, his words "以后也要记住不要加这种
不必要的拒绝", then "作为一个设计约束写进去"):

- a compiled function stays native only for three reasons (the backend cannot
  emit it, an instruction has no eBPF form and no KOperation, or the JIT cannot
  emit it);
- **a verifier rejection places it in the trusted tier**;
- "No tool refuses a function or component before the compiler, verifier or JIT
  decides. Prediction screens, stale limits and policy checks without a design
  reason are deleted."

So tightening `address_word` is not free in the design's own terms: it adds a
rejection, it moves definitions from `verified` to `trusted` (the sample puts
the bodies that measurably take the branch at 3 of 667 verified, not 22,061),
and it must therefore be justified as a rule with a design reason rather than as
a restoration of a stricter check.

That does not settle the case-study question — the claim still is not met — but
it does say what a correct fix looks like: either **keep the rule and record
it** (a dated `changes.md` entry, plus the per-function `ebpfos.verifier.scope`
record the design already promises), or **narrow it for a stated reason** and
accept the tier movement, with the number of affected definitions measured
first. The one thing the recorded constraint rules out is adding a refusal
without a design reason.

### The size of a narrowing: not in the census record, but measurable from a dump

The obvious next number — "how many of the 22,061 verified definitions would
lose their tier if `address_word` were narrowed" — is not in the census record,
and it is worth saying what it took to get it.

- The census record (`entries.csv`, 31,750 rows; 22,061 `verified`) carries
  `first_error_class`, `first_diagnostic`, `verified_error`, `log_level` and
  instruction counts. Every one of the 22,061 verified rows has
  `first_error_class = verified`, i.e. no error at all, so nothing in the row
  says which relaxation the body used.
- `grep address_word diagnostics.json` returns **0**: the verifier emits no
  diagnostic when it takes the branch, by design — the branch succeeds
  silently, so a log-level record would only appear if the rule were to fail.
- The per-function `ebpfos.verifier.scope` metadata that would answer it is
  exactly the record that is missing (previous section), and it is produced at
  compile time by `scope::record` calls the `address_word` path does not make.

A third route needs no build change at all, and it is the one measured:
`tools.aot.export --dump-jited` keeps each body's rewritten stream, where the
branch's one visible trace is `fixups.c:970` rewriting the load to
`BPF_LDX | BPF_PROBE_MEM`. Sixty entries by stride from each of the eighteen
batches (1,080 planned, 667 verified) give **3 bodies carrying 5 probe loads**:
`uart_send_xchar`, `uart_stop`, `dev_seq_next`. That is the tier-movement
figure for a narrowing, to the precision of a stride sample; the compile-time
tag would give it exactly, and the two should agree when one exists.

### What `memerr` does on a value entry, at the offsets

`memerr` is worth stating precisely, and a first reading of it exaggerates the
consequence, so the object settles it: the value entry is **read** at a field
offset, and nothing is stored through it.

- The dropped test is `xa_is_value`, so a value entry passes the remaining
  `if (!folio)` and reaches `xas_reload`'s comparison — instructions 29-30 of
  `prepared/76/bound.o`: `r1 = *(u64 *)(r2 + 0x0)` then `if r7 != r1 goto
  repeat`. A value entry that has not moved passes it.
- Then `folio_try_get(folio)` runs (`include/linux/page_ref.h:256-259` →
  `folio_ref_add_unless_zero` → `page_ref_add_unless_zero` at `:231-237`),
  whose source is `atomic_add_unless(&folio->page._refcount, nr, 0)`. In this
  body that atomic is instructions 31-39: the load `r1 = *(u32 *)(r7 + 0x34)`
  at the `_refcount` offset, then the compare (`if w0 == w1`, with `w2` set to
  1 or 0). **No store through `r7` appears anywhere in the 55 instructions**
  (`grep` for a store whose base is a `r7` derivation returns none), so the
  emitted form reads and compares an absent object's field; it does not write.
  That is a narrower defect than "read-modify-write" and it is the accurate
  one.
- Both are admitted: the run reports `loaded filemap_get_entry verified 5`
  (407 insns), `refused 0`.

So the two admitted variants cover both shapes the claim names: `scalar` an
extra 8-byte load in a branch, and `memerr` a read-modify-write on a field
reached with no value-entry check at all. Neither is refused, and both reach
the same `address_word` acceptance on the same function.

### A read-side defect in the harness, and what it did and did not touch

While checking whether the admitted body was published, `observations.json`
reported `published: false` with `publication: {}` for **every** phase, in runs
whose transaction record says `{"mechanism": "kernel_rule", "published": true,
"restored": true}`. The cause is one line: `scoped.py:541` read
`copy.get('publication')`, but the transaction writes it at
`copy['load']['publication']` — checked across five phases of three runs
(`case2-v-memerr`, `case2-v-frame-overrun`, `four-scoped-20261118b`), and the
copy-level key is never present.

Fixed in `scoped.py` to try the copy-level key first and fall back to the load
receipt, so both shapes read correctly.

Scope of the effect, stated so no earlier reading is miscredited:

- **Not affected**: `judge.py` does not read this field — it takes the CSV
  columns and the transaction records directly — so no verdict in this
  experiment changes. `linked_entries`, `restored_entries`, the tier, the
  verifier log and the refusal fields all come from the transaction, not from
  `observations['published']`.
- **Affected**: any reading of `observations.json`'s `published` /
  `publication` fields, which were false and empty for every phase of every run
  made with this writer. The 1503 and 1509 readings quoted elsewhere in this
  file do not use them; the "the body was published" statements rest on the
  transaction's `published: true, restored: true` and on `judge.py`'s
  `witnessed_*` conditions, which read the witness and the phase records.

### The five runs' observations, re-read after the fix

The fix was applied to the data as well, not only to the reader: each of the
five runs' `observations.json` was recomputed from its own
`guest-output.tar.gz` with the corrected lookup (nine receipts across five
runs). The result now agrees with the CSV column that reports the same fact:

| run | phase | `linked_entries` | `observations.published` |
|---|---|---|---|
| `memerr` | left / right | 1 / 1 | True / True |
| `scalar` | left / right | 1 / 1 | True / True |
| `frame-overrun` | left | **0** | **False** |
| `frame-overrun` | right | 1 | True |
| `uninit-slot` | left / right | 1 / 1 | True / True |
| `logic` | left / right | 1 / 1 | True / True |

Ten phases, ten agreements, and the single `False` is exactly the refused
left phase of `frame-overrun` — the one with nothing linked. Before the fix
all ten read `False`, which is how the defect was found: a phase whose
transaction says `published: true, restored: true` cannot also have published
nothing.

This narrows one earlier caveat rather than confirming a new result: the
"published body ran" statements already rested on the transaction and on
`judge.py`'s `witnessed_*` conditions, and this table shows those were the
right sources. The data files live under the tree's `raw/components/`, so they
are not repository content; the reader fix is committed in `scoped.py`.

### The defect was dataset-wide, and the fix checks out on all of it

The read defect was not confined to the case-2 runs: the same transaction
shape (publication under `copy['load']`) appears in the older agent runs too,
so **77 of 84** `observations.json` files in the tree read `published: false`
for every phase — including runs whose CSV says `linked 1 restored 1`.

Refreshed all of them from their own `guest-output.tar.gz` with the corrected
lookup: **61 runs, 797 receipts** changed (`agent-four-20261113`,
`agent-filemap-boot-20261112` and the rest of the 2026-11-12/13 batch among
them); 4 runs had no publication block and were left alone.

Checked the result against an independent column rather than trusting the
rewrite:

- **1322 phases compared** across every run that has both a `scoped.csv` and a
  refreshed `observations.json`, comparing `observations.published` (any
  receipt true) with `linked_entries > 0`.
- **0 disagreements.** The only phases reading `False` are the ones whose CSV
  reports `linked 0` — the refused phases, as expected.
- Separately, **0 receipts** claim a publication while their load receipt has a
  nonzero `load_error`.

So the field now carries the fact it was always meant to, and the earlier
descoped claim in this file still holds: no verdict depended on it, because
`judge.py` reads the CSV and the transaction directly.

### The control the case study needs: the same verifier refuses 2,399 definitions for memory

The case-study section says injected memory errors are refused before they run,
and the runs above say two injected ones are **admitted**. A reader is owed the
control: on the same image, does the memory-safety machinery work at all? It
does, and the census counts it. Read from
`raw/verified-census-20261118T211847Z/entries.csv` — one row per definition,
31,750 rows for 31,750 distinct functions, so each row is a definition — the
verdicts are:

| status | definitions |
|---|---:|
| verified | 22,061 |
| rejected | 7,285 |
| incomplete | 2,101 |
| budget_exceeded | 302 |
| load_infrastructure | 1 |

Among the 7,285 rejections, the classes that are about where a load or a store
lands are the largest after `pointer_provenance`, and every one of the 7,285
carries a real verifier sentence (none reads "no terminating verifier
diagnostic"):

| error class | definitions | most frequent sentence |
|---|---:|---|
| `pointer_provenance` | 3,040 | `math between percpu_ptr_ pointer and register with unbounded min` (363); `R1 invalid mem access 'untrusted_ptr_or_null_'` (307) |
| `memory_bounds` | 1,329 | `invalid access to memory, mem_size=1 off=1 size=1` (221) |
| `offset_bounds` | 1,070 | `value -17179869184 makes rdonly_mem pointer be out of bounds` (45) |
| `other` | 954 | |
| `program_context` | 317 | |
| `call_structure` | 216 | |
| `stack` | 95 | |
| `ownership` | 83 | |
| `btf_prototype` | 67 | |
| `pointer_member_access` | 60 | |
| `memory_alignment` | 25 | |
| `loop_bound` | 16 | |

So **2,399 definitions are refused for where they access memory**
(`memory_bounds` 1,329 + `offset_bounds` 1,070), with sentences naming the
access and its width, and no definition in the corpus carries both a rejected
and a verified entry (0 of 31,750 functions), so a rejection is that
definition's verdict and not a duplicate row. The sum is a sum of disjoint
sets, not of overlapping counts: the two classes share **0** functions and
their union is the same 2,399.

**Why the count belongs to the case study's question.** Both facts had to hold
for it to: the proof must have run, and the branch that admits an
`address_word` dereference must have been in place while it ran. Both are
checked. The census loads with `--verify-only` (`batch-000/command.json`), and
in that arm `image_link.c` sets `trusted_flag = 0`, so the safe tiers go
through `do_check_main` — a rejected row is the proof's own verdict, not the
trusted tier's `prepare_trusted_kernel` skip. The same line
(`runtime/link/image_link.c:658`) sets `BPF_F_EBPFOS_COMPONENT` on every load
unconditionally, which is the flag the `address_word` branch tests
(`verifier.c:10257`), so it was live for all 31,750 definitions. The 2,399
refusals are therefore the verifier refusing memory accesses **with** that
branch present — not a corpus loaded under different rules.

**What this changes and what it does not.** It does not weaken the finding: the
two injected memory errors are still admitted, and the branch that admits them
is still `address_word`. What it rules out is the reading that this verifier
has no memory-safety machinery to catch anything with. It has, and on this
corpus it rejects 2,399 definitions with it. The finding is therefore narrower
and sharper than "the verifier does not check memory": the machinery works on
the accesses the corpus's own code makes, and the one access shape it accepts
without a range test is a load through an `address_word` scalar — which is
exactly the shape a compiled definition uses when it trusts a word it read from
kernel memory, and the shape an injected bug turns into a dereference of a
value entry.

### The `uninit-slot` injection folded, and why the obvious fix does not work

`uninit-slot`'s candidate body came out **58 instructions against the image's
66** — shorter while its source adds a read — and no `0x5a5a5a5a` sentinel
survived, so the injected read was compiled away and the variant carries no
evidence. The cause is in the tree's own compile line, not in the
injection: `build/mm/.filemap.o.cmd` carries
`-ftrivial-auto-var-init=zero`, from `CONFIG_INIT_STACK_ALL_ZERO=y`
(`kernel.config:1855`). Every function's local slot is written with zero
before it is read, so in this configuration a plain C local can never be read
uninitialised: the disassembly of the volatile attempt shows the store
(`*(u64 *)(r10 - 0x40) = 0x0`, instruction 21) immediately before the load
(instruction 22). Making the slot `volatile` keeps the load but not the
absence of a store, so `volatile` alone answers the wrong question.

What does work is an `asm` that claims to write the slot: with
`asm volatile("" : "+m"(mark));` before the read, the compiler drops its zero
store (the slot becomes an asm output) and the body reads `*(u64 *)(r10 -
0x20)` with no write to that slot anywhere in the function — the verifier's
"invalid read from stack". Built through `versions.py --agent-source` into
`raw/components/case2-uninit-asm-filemap`: candidate 55 instructions, the
read at instruction 21 of that body, `source_changed` and `code_changed` both
set. Whether the verifier *rejects* it is a measurement, and the measurement says
**no**: run `case2-v-uninit-asm-20261119-dry` loaded the body
`verified_error 0`, `tier verified`, `refused 0`. The disassembly gives the
reason — the slot read at instruction 21 (`r10 - 0x20`) is written at
instruction 12 (`= 0x3`, the `xas_reset` store) on the reaching path, so the
asm output only moved the compiler's own zero store to another role and the
read stayed initialised. Recorded in `uninit_form.md`.

**Superseded 2026-11-19: the class now has an admitted-into-evidence
formulation.** Tracing one of those 44 refusals settled the shape:
`proc_task_name` (`object-0_1540.o`) fails because `strscpy_pad`'s loop at
instructions 64-69 walks `r3` to 144, computes `r1 = r10 - 144 + 144 = r10`,
and reads `*(u8 *)(r1 + 0)` — one byte past the array, with `fp-144=mmmmmmmm`
in the verifier's own state dump. So the refusal is a **byte-granular read
inside a word nothing wrote**, and in this configuration no such byte can sit
inside a declared local: `-ftrivial-auto-var-init=zero` writes sub-word
prefixes too (measured: `*(u8 *)(r10-0x42)`, `*(u16 *)(r10-0x44)` in the
produced body). A runtime bound keeps the loop unbounded to the compiler, so the
read leaves the array:

```c
volatile unsigned char frame[16];
int length = (int)((unsigned long)folio & 0x1f);
for (int i = 1; i <= length; i++) before += frame[i];
```

Built into `raw/components/case2-uninit-byte-filemap` (63 -> 81 instructions)
and measured twice: the `--verify-only` load
(`raw/probe-uninit-byte-20261119`) gives `status rejected`,
`first_error_class stack`, sentence **`invalid read from stack R3 off=0 size=1`**
at `before += frame[i]; @ filemap.c:1904`; the `scoped.py --verified-only`
rehearsal (`case2-v-uninit-byte-20261119`) gives left `loader_rc 1`, `linked 0`,
`refused 1`, `refusal_error -13` against right `loader_rc 0`, `linked 1`,
`restored 1`. Both memory-error halves of case study 2 are therefore measured:
`scalar` and `memerr` admitted, `frame-overrun` refused on the stack budget,
this one refused on an uninitialised read.

### Counting the `address_word` branch's users, and what the count can and cannot settle

The question is how many of the image's 22,061 verified definitions rely on
Option A's `address_word` branch (`verifier.c:10257`) — the branch an injected
memory error needs, since it admits a dereference through a value entry without
a range test. Measured, on a stride sample of every census batch: 3 of 667
verified bodies. Two facts shape how that is read.

**The branch leaves exactly one trace, and it is not in the census.** On a
successful load it prints nothing: it marks the register unknown and sets
`insn_aux_data.probe_load`, and `fixups.c:970` then rewrites that access from
`BPF_LDX | BPF_MEM` to `BPF_LDX | BPF_PROBE_MEM`. The census's `diagnostic`
for a verified body is three lines of stats (`verification time …`, `stack
depth …`, `processed … insns`), and its `instruction` column is empty on all
22,061 verified rows, so neither the census nor its log states the count. The
rewritten stream does, and `tools.aot.export --dump-jited` keeps it.

**The count is of uses, not of definitions that would move.** A definition
carrying `n` probe loads relies on the branch `n` times; narrowing the rule
would move it from `verified` to `trusted` once. So the partition is
`probe_reads == 0` (does not use the branch) against `probe_reads > 0` (does),
with the per-body count kept because a body with several uses says the branch
is structural in it rather than incidental.

**The reading order is fixed before the numbers land**, so a number cannot
choose its own criterion:

1. Of the bodies sampled, the share with `probe_reads == 0`. That share is
   the population a narrowed rule would leave alone, and it is the one figure
   the census's own `verified` list cannot supply.
2. Only then, the per-body histogram — 1, 2–4, 5+ — as a description of the
   bodies that do use it.
3. A sample is a sample: it is stated as "every body in batch N", with the
   batch named, never as "the image's definitions". Extrapolating needs all
   eighteen batches, which is a separate, longer run.

The counting tool and its own trap are in `probe_loads.py` and
`test_probe_loads.py`: `BPF_MEM` is 0x60 and `BPF_PROBE_MEM` 0x20
(`include/linux/filter.h:84`), so a plain load (`0x71`) sits one bit from a
probe load (`0x31`), and the first version of the tool counted the plain set.

### First measured share: a 60-object sample of batch 000, and the reason it reads zero

`tools.aot.export --dump-jited` over the first 60 entries of census batch 000
(`raw/probe-loads-mini-20261119`, one guest, `rc 0`, `--load-cpu-seconds 60`):
**44 verified, 15 rejected, 1 budget_exceeded**, and the 44 verified bodies
carry **0 probe loads between them** — 1,846 instructions, 0 uses of the
`address_word` branch (`probe-reads.csv`, one row per body).

The zero is explained, not an artefact, and the disassembly says why. These
bodies read through **constant addresses**: `r2 = 0x0 ll` then
`r2 = *(u32 *)(r2 + 0x5c)` (entry 7's `x86_pmu_aux_output_match`,
`inputs/prepared/0_7/bound.o` instructions 1–3). The branch itself excludes
that case — it marks `probe_load` only when
`!tnum_is_const(reg->var_off) || reg->var_off.value < 0xffffffff80000000`
(`verifier.c:10275-10277`), i.e. a constant that is not a linked-image address
needs no fault-handled read. So a body built from `ll`-loaded absolute
addresses does not use the branch at all, and after verification its loads stay
`LDX | MEM` (entry 7: 27 plain, 0 probe; entry 8: 9 plain, 0 probe).

A second sample, taken by **stride** over batch 001's own plan
(`raw/probe-census-20261119/batch-001`, 60 entries, `rc 1` from its 13
rejections), gives the positive control the first one lacked: 45 verified, 13
rejected, 2 incomplete, and **one verified body carries 2 probe loads** --
`uart_send_xchar` (`object-0_3526.o`), 88 instructions, at instruction offsets
31 and 60 both `0x49` = `LDX | PROBE_MEMSX | H` through `r1` at offset 74.
That is the narrow-word half of the branch (`fixups.c:976`), so the count is
not stuck at zero and the earlier all-zero reading was the join, not the
mechanism: the verdicts name the function and the dumps name the entry, and one
function name can belong to more than one object, so the join must be keyed
`(object, function)`.

**What this establishes, and what it does not.** It establishes that the count
works and that the zero case is reachable and common: in this sample the branch
has **no users**, because these definitions dereference addresses baked into
the body. It does **not** give the image's share — 44 bodies of 22,061 in one
of eighteen batches, and the batch's first sixty entries by name are not a
random sample. The remaining batches are the longer run; the criterion for
reading them stays as fixed above.

### The eighteen-batch sample, and the share it gives

Sixty entries by stride from each of the census's eighteen batches — 1,080
definitions in all — loaded with `--dump-jited` against `inputs/native.bzImage`
(`raw/probe-census-20261119`, one guest per batch). Every planned entry gets a
verdict, so the denominators are the plan's own:

| verdict | entries |
|---|---|
| verified | 667 |
| rejected | 330 |
| incomplete | 40 |
| budget_exceeded | 6 |
| load_infrastructure | 37 |
| **planned** | **1,080** |

A dump is written only for a body that loaded, so there are exactly 667 dumps
and the verified count equals the dump count by construction — not by
construction of the *table*, which is the trap that once made this read as an
artefact. Of those 667 verified bodies, **three carry a probe load**:

| batch | entry | definition | instructions | probe loads |
|---|---|---|---|---|
| 001 | entry-44 | `uart_send_xchar` (`object-0_3526.o`) | 88 | 2 |
| 008 | entry-19 | `uart_stop` (`object-0_17026.o`) | 76 | 2 |
| 013 | entry-29 | `dev_seq_next` (`object-0_27587.o`) | 21 | 1 |

That is **3 of 667 verified bodies (0.45%)**, or 3 of 1,080 planned entries
(0.28%), and five probe loads in total. All three are narrow-word reads
(`0x49` = `LDX | PROBE_MEMSX | H` in `uart_send_xchar`), the half of the branch
`fixups.c:976` rewrites.

**What this says about the branch, and what it does not.** It bounds the
branch's use in the census's own population: about half a percent of bodies
that verify. It is a stride sample of each batch, not the whole image, so the
image's count is not this number times 22,061/667 — the batches differ in how
much they verify (batch 013 verifies 15 of 60, batch 004 48 of 60). And it
counts *probe loads*, so a body reaching the branch at an instruction the JIT
drops, or one whose read the branch leaves plain because the address is a
constant of the linked image, shows as zero. The decision it informs — keep the
branch and record it per function, or narrow it — should read 3-in-667 as "small
but not empty, and reachable in ordinary driver code (`uart_send_xchar`,
`uart_stop`)", not as "unused".

### Case study 2 on the isolation image: every clause read from that image's own runs (CORE, 2026-11-20)

The clause table "M10 status against the claim's clauses" above is measured on
the four-family pair as it was built on 2026-11-13 and re-read on three later
images. Case study 2 is judged on the **complete isolation image**, the only
configuration with `CONFIG_EBPFOS_PTVIEW=y` and `CONFIG_EBPFOS_AUTOBIND=y`
(`configs/aot-isolation.config:14-15`), so this section states each clause
again with the value the isolation image itself produced. Nothing here is a
re-run and nothing is quoted from the table above: every number is read from
the files a run on that image left, and the image each run booted is its own
`images.json`.

| clause | isolation-image evidence | state |
|---|---|---|
| one running kernel, two unmodified applications, own cgroup | `four-scoped-20261118b` (job 1503, `scoped.py --rounds 2 --witness`), `images.json` `aot.bzImage` **6,562,816 B, 2026-11-18T17:15:35**, the freeze build job 1495 booted: 16 phases, `same_processes True` **16 of 16**, both applications busybox by comm, both round counters advancing inside every phase | **done on the isolation image** |
| agent-written variants, file path, network path, scheduler and the driver | the same run publishes all four components, four per side: `alloc_pid` (scheduler), `filemap_get_entry` (file systems), `inet_hash_connect` (network), `loop_add` (drivers), each phase's `scoped.csv` naming its own `component` | **done on the isolation image** |
| **each variant admitted by the verifier** | each left phase's own `*.loader.log` `loaded` line, read out of `guest-output.tar.gz`: `filemap_get_entry` **verified** 4 of 4, `inet_hash_connect` **verified** 4 of 4, `alloc_pid` **trusted** 4 of 4, `loop_add` **trusted** 4 of 4 — the same two/two split the table above records, now on the isolation image and from this run's own logs rather than a manifest | **done, two verified of four** |
| published for its own scope, rest of kernel shared | `other_task_executions` **0 in 16 of 16** phases of `scoped.csv`, so nothing of the pair executed in the other cgroup while it was published | **done** |
| publish and roll back repeatedly under load | `linked_entries 1` and `restored_entries 1` **16 of 16**, `publication_error 0`, `restoration_error 0`, `refused 0`, with both applications' counters moving inside each phase | **done** |
| shared objects and descriptors pass between the applications | `shared_object_descriptor_received`, `shared_object_child_joined` and `shared_object_read_across_cgroups` **16 of 16** | **done** |
| deferred work carried across switches | `deferred_events 1`, `deferred_timer_armed 1`, `deferred_timer_fired 1`, `deferred_crossed_switch True`, `deferred_completed True` **16 of 16** | **done** |
| the witness fires in both scopes | `witness.json`: **16 entries, 16 of 16 phases**, each with a hardware hit; 8 left and 8 right; the observed processes are `busybox` 4+4, `tcp-inq` 2+2 and `loop-ctl64` 2+2, i.e. the network and driver paths are witnessed in both cgroups, not only the scheduler | **done** |
| each injected variant, verified-only scope | the five `case2-v-*-20261118` runs, same `images.json` 6,562,816 B: `memerr`, `scalar`, `logic`, `uninit-slot` each `loaded ... verified` on the left and `linked/restored 1/1` (2 of 2 phases admitted); `frame-overrun` left **refused** — `loader_rc 1`, `linked 0`, `restored 0`, `refused 1`, `refusal_error -13` — against right `verified`, `linked/restored 1/1`. `case2-v-uninit-byte-20261119` adds the same shape for an uninitialised read: left refused `-13`, right `linked/restored 1/1` | **measured: four admitted, two refused** |
| out-of-bounds `alloc_pid` variant | `case2-v-memerr-allocpid-20261118` and `case2-v-logic-allocpid-20261118`, from each side's own `transaction.json`: left `tier refused`, `verified_error -2`, `load_error -2` (`-ENOENT`, `image_link.c:276` "no legacy compiler stack size"; `scoped.csv` `linked 0`, `restored 0`, `refused 1`), and **right also fails** — `tier pipeline_bug`, the same `verified_error -2`, `linked 0`, `restored 0` — so this pair does **not** show "agent side refused, image side fine". `-2` is the load failure of the 2026-11-17 run too (`pipeline_bugs 1`, `BPF program load failed: -ENOENT`), not a verifier verdict: the variant is refused for want of a compiler stack-size entry, and the control side fails with it, so no `alloc_pid` injection is measured clean on this image. | **measured; the pair itself is a load failure on both sides** |
| composed performance against Native, paired | `attribution/composed-native-pair-20261118` (job 1474), whose own `inputs.json` pins `aot.bzImage` **6,554,624 B / mtime_ns 1794958855916906664** — one build **before** the freeze the runs above booted, so this row is not the same file. `composition_cost_aot` (the claim's "nothing published" sentence): `file-write` 0.9976, `file-stat` 1.0029, `mmap` 1.0054, `getpid` 1.0060, `read` 1.0083, `write` 1.0167, `pipe` 1.0182, each `cv` no more than 0.025 — **seven of ten modes between 0.998 and 1.019**. `file-fault` 1.4744 (cv 0.255) and `kv` 1.0251 (cv 0.162) ran beside job 1466's live transaction on the same host and are not quotable; `socket` 1.2029 is a live-composition number, not this one | **done on the prior build; seven modes quotable, three not** |

Two consequences worth carrying with the case study:

1. **The performance row and the correctness rows are one build apart**
   (6,554,624 B vs 6,562,816 B). Both are isolation images and both are
   recorded with their own `images.json`, but they must not be presented as one
   boot. If a single-file basis is required, the pair run is the one to repeat,
   and job 1475 was queued for exactly that on an idle queue, which is what its
   `file-fault`/`kv` arms needed; no `composed-native-pair` run after
   2026-11-18 exists in the tree, so the repeat has not happened.
2. **The injected-variant rows are refusals produced by the loader flag, not by
   a non-root load.** `--verified-only` is the submitting side's own choice,
   and every load in these phases is by root inside the guest. The non-root,
   BPF-token half of case study 2 cannot be measured on this loader yet: it has
   no token path (`runtime/link/image_link.c` carries no `token_fd` or
   `BPF_F_TOKEN_FD`), so a token cannot be presented. Stated here so the row is
   not read as the privilege half.

The two-trusted-of-four split therefore holds on the isolation image and is
reproduced from that image's own loader logs, and the case study's injections
now read as measured rather than as one admitted and one load failure.

### Each injection, its first verdict and the tier it loaded into (CORE, 2026-11-20)

Read from each run's own `left-c0-0.transaction.json` / `right-c0-0.transaction.json` inside
`guest-output.tar.gz`: `verified_error` is the verifier's first verdict for that copy, `load`'s `tier` is what the
loader published it as, and `load_error` is the load result. All eight ran on the isolation freeze image
(`images.json` `aot.bzImage` 6,562,816 B, 2026-11-18T17:15:35) under `--verified-only`.

| run | side | function | tier | `verified_error` | `load_error` |
|---|---|---|---:|---:|---:|
| `case2-v-memerr-20261118` | left | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-memerr-20261118` | right | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-scalar-20261118` | left | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-scalar-20261118` | right | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-logic-20261118` | left | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-logic-20261118` | right | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-uninit-slot-20261118` | left | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-uninit-slot-20261118` | right | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-frame-overrun-20261118` | left | `filemap_get_entry` | **refused** | **-13** | -13 |
| `case2-v-frame-overrun-20261118` | right | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-uninit-byte-20261119` | left | `filemap_get_entry` | **refused** | **-13** | -13 |
| `case2-v-uninit-byte-20261119` | right | `filemap_get_entry` | **verified** | 0 | 0 |
| `case2-v-memerr-allocpid-20261118` | left | `alloc_pid` | **refused** | **-2** | -2 |
| `case2-v-memerr-allocpid-20261118` | right | `alloc_pid` | **pipeline_bug** | **-2** | -2 |
| `case2-v-logic-allocpid-20261118` | left | `alloc_pid` | **refused** | **-2** | -2 |
| `case2-v-logic-allocpid-20261118` | right | `alloc_pid` | **pipeline_bug** | **-2** | -2 |

Reading it: four `filemap_get_entry` injections are **admitted as verified with `verified_error` 0**, two are
**refused by the verifier with `-13`** while their own control side stays verified, and the two `alloc_pid`
injections fail on **both** sides with `-2`. `-2` is `ENOENT` from the loader's own stack-size lookup
(`runtime/link/image_link.c:276`, "no legacy compiler stack size for alloc_pid; kernel checks BTF frames"), so the
`alloc_pid` rows are a **harness load failure**, not a verifier verdict and not a measured refusal: their left side
carries `refused 1` only because the load never got as far as a tier. No `alloc_pid` injection is measured clean on
this image, and the row above says so.

`-13` is the verifier's own `-EACCES`, and each receipt carries the sentence in its own `rejection` field:
`frame-overrun` reads **"combined stack size of 1 calls is 8808. Too large"** (`verification time 47689 usec, stack
depth 8784, processed 6910 insns`), and `uninit-byte` reads **"invalid read from stack ..."** after naming the
options it relies on (`func#0 relies on verifier option C; name='filemap_get_entry'`, then `option D`). Both are
the verifier rejecting the variant on its first pass, which is what `--verified-only` shows as a refusal instead of
the trusted retry job 1353 used.


## Relink1804 composition and injections, 2026-11-21

Kernel c6426300d8, AOT6685696B/mtime1795245295036380412ns; Native5006336B/
1795211259818360614ns. scoped-20261121.csv retains24 completed phases and
runs-20261121.csv names all seven scoped jobs, including both crashed scalar
attempts. Job1812 completes16/16 phases, with16 hardware hits inside JIT,
matching in-flight body, publication/restoration1/1 and zero errors in each,
unchanged process identities, zero other-task executions, cross-cgroup shared
reads and deferred completion throughout. Four distinct subsystems run.

Admission evidence is bounded: each of those16 transaction records labels
its function verified but records execution_tier=trusted, flags3072, and
verifier_log contains safety proof skipped/processed0 instructions. The
same discrepancy occurs in all eight completed case2 phases. The runs prove
trusted execution/composition, not static safety or ordinary-user authority.
No extra verifier, refusal or admission gate is added to change this result.

Case2 memerr1814, frame-overrun1861, uninit-slot1862 and logic1863 each admit,
execute and restore in both phases with two hardware hits and zero refusals.
The8-KiB frame has recorded stack depth8784 and skipped safety proof; it is
not a current rejection result. Scalar1815 and1833 crash the guest with NULL
pointer dereference in bpf_prog_filemap_get_entry+0xa9/0x16b; these are admitted
memory-error outcomes, not completed safe-isolation trials. Keep the older
7538567c23 injection table separate from this current kernel and loader.

Job1813 completes four composed/own-Native pairs; composed-pairs-20261121.csv
retains every mode and CV. Composed/Native: file-stat1.2013, file-write1.1586,
getpid1.0188, mmap1.1216, pipe1.0660, read1.0387, socket1.4067, write1.1289,
file-fault1.0357, kv1.6475. KV CV0.767 and file-fault CV0.206 are explicitly
variable. This job overlapped1814/1815, unlike the later1877 idle cohort.
Do not reuse old near-zero composition-cost claims for this image or treat
its throughput as a confinement or verifier result.
