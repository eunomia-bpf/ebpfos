# UC1: automatic Linux-source specialization over shared objects

Status, November 19 16:26 UTC: the supported minimal-image file controls
1587 and 1588 pass, with nine and ten exact splice-byte checks respectively.
They establish finite trusted original-method handle lifetimes, including
retention after withdrawal; they do not supply full application execution on
that image, arbitrary pathname/request selection or a Native-beating gain.
See the current-minimal section and
[its handle rows](minimal-file-switch-results-20261119.csv).

The current maintainer order is network, complete isolation, then file systems,
with each configuration measured and retained before the next build. Full
application controls are prepared for isolation with separate Native/AOT
packages and a staged observer; these consumers finish before isolation is
retained and replaced by the file systems configuration. The prepared jobs and
actual dependency bindings live in the
[reader specification](../../perf/attribution/final-isolation-readers-20261119.json).
The older application evidence below keeps its actual images and conditions.
The 08:28 closeout remains history, rather than an instruction against the new
plan; closed requests are not silently revived. Paper, story, design and
benchmark settings stay unchanged.

## Case study 4 retained evidence closeout at 08:28, November 19

The November 19 08:28 maintainer order then stopped rebuilding and rung
switches. Isolation readers 1572–1574 and their preceding recovery chain
never executed and are closed. The current minimal compiled image and
network Native cannot supply the missing isolation confirmation. This
section writes up the completed application controls on their actual older
images; historical preparation and “pending” statements below retain their
original dates and are not instructions to rebuild. Benchmark settings,
paper, story and design are unchanged.

**Outcome.** nginx, Redis and PostgreSQL continue while an unchanged compiled
Linux method is published and withdrawn. Separate process-family and
file-object controls complete. Actual byte-checked splice transfers prove
the selected original-body method's engagement in the file helper. The
selected method is trusted after normal-verifier rejection. The runs do
not establish an application request-boundary selector, arbitrary pathname
selection, every-response correctness, universal concurrent safety, or a
specialization that beats its matching Native.

### Setup, images and completed controls

The existing application controller runs four vCPUs individually pinned to
host CPUs 0–3 and 2 GiB guest RAM. The original five-second warmups,
thirty-second nginx/wrk and PostgreSQL/pgbench windows, Redis four-thread
SET and GET commands (one million requests each), and mid-run switch points
are retained. All three clients start behind the existing barrier; four
snapshots observe continued activity around publish and withdraw. HTTP
index/nonzero-peer bytes and a retained Redis value are sampled, and
PostgreSQL runs pg_amcheck. These checks are bounded observations, not
validation of every benchmark reply.

| Job / control | Actual isolation boot artifact: bytes / mtime_ns | Recorded source / kernel | Observed result |
| --- | --- | --- | --- |
| 1303, nginx server process family | Compiled 6,575,104 / 1794892297194251808 | `16411f1fcf` / `c6acd9425e` | One root and one operations table published/restored; clients and sampled integrity pass |
| 1427, tmpfs target plus ramfs peer | Native 5,018,624 / 1794919156527520609 | `92990b8872` / `4e83a3af00` | Nine exact splice transfers; publication/restoration pass |
| 1428, tmpfs target plus ramfs peer | Compiled 6,550,528 / 1794929003245344062 | `ae3efee472` / `4e83a3af00` | Nine exact splice transfers; publication/restoration pass |
| 1462, two tmpfs inodes | Native 5,018,624 / 1794919156527520609 | `30cce9f282` / `4e83a3af00` | Ten exact splice transfers; publication/restoration pass |
| 1463, two tmpfs inodes | Compiled 6,554,624 / 1794958855916906664 | `2a37146113` / `4e83a3af00` | Ten exact splice transfers; publication/restoration pass |

The five original `configuration.json` and `switch-metrics.json` files were
read in parallel for this closeout. Every row records one root and one
operations table published and restored, zero publication/restoration
errors, and the trusted original-body version. Job 1303 has no file-helper
engagement observation: that helper is outside the selected server ancestry.
The process/thread/peer selection control 1264 uses staged Native code and
stays distinct from compiled-body engagement. Earlier 1271 ran on the
subsequently diagnosed broken image; it is retained historically rather than
substituted for the repaired-image control.

### What the file controls establish

The version is the original `shmem_file_splice_read` body, bound through
the discovered `shmem_file_operations.splice_read` member. In the file
controls, a separate helper inside the nginx server cgroup performs byte-checked
splice transfers through the retained file descriptors while all three
application clients continue. That helper supplies the selected-method
engagement evidence; the application clients' successful statuses and
sampled values supply their separate continuity/integrity evidence.

| Evidence | What it establishes | Remaining limit |
| --- | --- | --- |
| Process-family job 1303: publication receipt and four activity snapshots | Publication and withdrawal complete while the three clients remain active | The helper is outside the selected nginx ancestry in this control; the receipt does not observe each request's compiled entry |
| File jobs 1427/1428 and 1462/1463: descriptor/table observations and exact splice bytes | The selected compiled method executes through the helper's selected handles, including retained handles after withdrawal | This does not observe nginx itself selecting that method for every HTTP request |
| HTTP/Redis samples, worker statuses and PostgreSQL pg_amcheck | The recorded finite integrity controls pass during these runs | These are neither validation of every response nor an application request-boundary selector |

The distinctions above describe the completed runs; they add no selector,
specialization, benchmark setting or new execution result. The later
sections retain their original phase markers, callback observations and
raw paths.

In the owner-repaired 1427/1428 controls, a pre-publication target handle
keeps its original operations, a new target handle selects the version, and
that selected handle retains its table/callback after withdrawal. A fresh
handle then receives the original callback. The ramfs peer remains unbound;
this is a different-filesystem control, not a pathname predicate. Each run
has five exact 4,096-byte target transfers and four exact 35-byte peer
transfers, including selected-method transfers after withdrawal.

Jobs 1462/1463 add two distinct tmpfs inodes sharing the original method.
Old target and peer handles remain original; both handles opened during
publication select the version. Both selected handles retain their choices
after withdrawal; fresh handles use originals. Each run has five exact
transfers per file, including the distinct nonzero peer. This is creation
view and handle-lifetime selection. It does not establish an unselected
new peer in the same matching view or arbitrary per-file predicates.
All three application clients are observed active in every lifecycle
snapshot, worker statuses and sampled integrity pass, and pg_amcheck exits
zero. These finite runs do not exhaust concurrent owner-lifetime races.

Full observations remain in
[switch-controls.csv](switch-controls.csv),
[switch-owner-fixed-results-20261117.csv](switch-owner-fixed-results-20261117.csv),
[switch-same-filesystem-results-20261117.csv](switch-same-filesystem-results-20261117.csv)
and their linked handle CSVs. Each row retains its raw directory; original
receipts, verifier refusal, callback addresses, exact byte markers, app
outputs, pinning and host exposure are not replaced by this summary.

### Performance and unfinished parts

These are concurrent correctness windows, not alternating matched timing
pairs. For example, same-filesystem jobs 1462/1463 observe nginx
55,835.9/46,773.09 requests/s, Redis SET 27,521.67/26,254.3 and GET
117,550.25/110,963.16 requests/s, PostgreSQL
4,062.934135/3,254.658795 TPS. They use different host windows and must not
be divided into an overhead ratio. The method is the original implementation,
not a beneficial specialization. The real per-request application boundary
and a correct specialized body faster than the same configuration's Native
remain unestablished. The stopped nineteen-reader plan supplies no further
evidence. These limits are final for this retained-run writeup; a future
image restoration is not part of the current task.

## Question and outcome

Can unmodified ordinary Linux implementation bodies be specialized automatically under stable assumptions, admitted statically, bound per process over shared objects without added ordinary-call dispatch, and improve repeated operations?

**The full claim is not established.** The existing compiler now generates five real Linux-body specializations automatically; scoped execution and controlled restoration pass in KVM. Every source-generated generic or specialized BPF body in this experiment requires the **trusted** tier after normal verifier rejection. The pristine-stock comparison shows no consistent end-to-end performance improvement. In particular, specialized metadata operations are slower than stock in every pair. This is a boundary result for these constructors, assumptions and host, not a claim that specialization can never help.

Synthesis and Synthetix already specialize file/process operations; Morpheus specializes packet programs. [The prior use-case analysis](../analysis.md) credits those counterexamples. Our tested distinction is generation from ordinary Linux implementation source plus the intended static-admission/scoped-sharing contract. Neither file/process granularity nor adding an agent is new. The static-admission part remains missing here.

## Setup and automatic generation

Start image: `/workspaces/AOTDEMO-inputs/component-aot-fixed.bzImage`, with matching `component-aot-fixed.vmlinux`. It already executes original `ovl_fsync` as AOT eBPF and has working binding rules, per-view mappings and retained handles. The historical AOTDEMO record identifies support-kernel commit `69d81c4f186ef361df0bd9c1e1663b56e9d6c0e0` and its contemporary source overlay. It is not a clean build of today's shared checkout. The four source files containing all five selected bodies compare unchanged between that recorded commit and Linux `v7.1.8`: `fs/read_write.c`, `fs/stat.c`, `net/unix/af_unix.c`, `fs/overlayfs/file.c`.

The existing extractor selects these original functions from retained `native-opt.bc`. The existing `version_object.cpp` now substitutes explicitly stated scalar argument uses in the source LLVM body, retaining the entry ABI. Ordinary LLVM optimization and the shared source compiler, AOT packager, BPF backend and `image-link` generate/load the result. No kernel C replacement is handwritten. The producer adds no guard, wrapper, dispatch or call and removes no lock or user-copy fault handling. This source-transformation property and reuse of the existing mapping mechanism do not imply zero whole-operation overhead.

| Workload | Original Linux function | Stable argument promise |
|---|---|---|
| Hot-cache reads on a long-lived descriptor | `vfs_read` | count = 64 |
| Hot-cache writes on a long-lived descriptor | `vfs_write` | count = 64 |
| Fixed-format local Unix request/reply | `unix_stream_sendmsg` | send length = 64 |
| Repeated metadata operations on stable ext4 | `vfs_fstatat` | flags = 0 |
| Lower-file overlay data sync | `ovl_fsync` | datasync = 1 |

These promises cover **every same-target invocation** in the selected controlled process, including its version owner's 64-byte hold-pipe calls. Workers initialize descriptors/mappings before selection; the unselected controller moves them externally into cgroups and exchanges commands/results through shared atomic memory. There is no worker reporting I/O in the selected timed interval. These are externally maintained promises, not statically inferred facts about arbitrary application code. Knowing a descriptor does not freeze flags, credentials or mounts.

Both worker processes retain the same file object and observe equal inode/device and initial `uc1work` page frames. They alternate timed windows; this is coexistence over shared objects, not simultaneous contending mutations. The timing CSV's PFNs refer to `uc1work`, including in sync rows; the separate functional diagnostic observes the actual inherited overlay sync descriptor's own equal inode/device/PFN. PFN observations are finite setup observations, not a proof against every later migration or interleaving.

The controller finishes existing rule detach before changing the call size to 4096 or switching fdatasync to fsync, changes shared open flags and transfers the retained descriptor using SCM_RIGHTS. Correct calls then complete on the restored implementation. A focused additional stat check changes flags from 0 to AT_SYMLINK_NOFOLLOW after detach; both workers again observe the symlink itself, distinguishing restoration from a stale flags=0 body (`results/uc1-specialized/stat-restoration/flags/`). This tests restoration at a known mutation boundary; it does not demonstrate automatic discovery of all foreign mutators or retained selected-handle behavior after transfer.

## Pristine stock baseline and measurement protocol

The first completed cohort used AOTDEMO's matched support-native image. It remains a separate control below. To satisfy the stock-native comparison, UC1 built unmodified tag `v7.1.8`, commit `25c76bea853d0db65b51fb4697a47cbfd9e35e76`, exported with `git archive`: no clone, worktree, branch or source edits. The retained feature configuration passes stock olddefconfig, dropping unsupported eBPFOS settings. The inherited size optimization is replaced by upstream default `CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE=y` (O2). Full LTO and the matching feature configuration remain. [stock.config](stock.config), [stock-config.diff](stock-config.diff) and [stock-build.json](stock-build.json) record the actual configuration, tag, Clang/LLD 18.1.3 and build. The required one whole-kernel baseline build took 841.90 seconds; the AOT image was reused.

The primary cohort runs seven fresh stock/AOT boot pairs, rotating boot order. Within AOT boots, plain-image, unchanged generated/loaded and specialized generated/loaded arms rotate order. Across seven boots this puts generic before specialized in five and the reverse in two, so order/preparation history is not fully counterbalanced. Each cell has seven alternating worker trial pairs, each 20,000 complete operations. The same frozen performance executable from `434615cd48` is used throughout; the additional functional executable is separate. The same KVM host exposes AMD EPYC 7R12; guests use four vCPUs, 2048 MiB, host CPU with PCID/LA57 hidden and PTI off. The existing guest module retains TSC before and after every boot. The shared host remains loaded; no CPU pinning, exclusive slot or new scheduler was introduced. Memory waits occur outside measured operations.

Plain AOT contains AOT `ovl_fsync`; the other four workload targets may still be native until loaded. Therefore **generic-loaded versus specialized-loaded on the identical AOT image** is the specialization ablation. Stock comparisons are end-to-end product comparisons, not attribution to constant folding alone. Plain-image slots run in rotated boot history, so earlier view preparation can persist; they do not isolate every mapping-preparation or AOT-only cost. This is not a whole-image AOT or coverage result.

Latency is complete application-operation wall ns/op, including byte checks and, for RPC, server scheduling and reply. It is not isolated function CPU cycles. Primary statistics first take each boot/load's median of seven trials for worker a, then take medians, inclusive-interpolation quartiles and extrema across the seven boot medians. Within-boot windows are not independent image repetitions. Paired ratios are calculated within each cycle before summarizing; dividing marginal medians produces a different statistic. Worker b's unchanged implementation supplies an additional load/variation control.

## Primary stock-cohort results

All planned boots/cells finish with zero launch/workload status, matching byte/identity checks, successful restoration and TSC retained. Raw individual windows are in [results.csv](results.csv); both workers' boot-median IQR/extrema are in [summary.csv](summary.csv).

Values below are median ns/op [boot-median Q1, Q3]. RPC units are one complete request/reply.

| Operation | Stock native O2 | Plain AOT-image | AOT + generic-loaded | AOT + specialized-loaded |
|---|---:|---:|---:|---:|
| read | 215.77 [213.58, 255.66] | 228.51 [216.03, 239.32] | 223.65 [217.96, 226.16] | 234.01 [223.43, 241.66] |
| write | 233.78 [225.64, 263.54] | 251.15 [247.10, 318.24] | 267.68 [258.32, 329.41] | 276.53 [260.69, 281.24] |
| rpc | 109436.85 [108379.73, 142692.24] | 113116.42 [111321.07, 117275.59] | 109121.40 [108031.03, 121348.11] | 109241.69 [107688.49, 111215.46] |
| stat | 343.23 [336.54, 356.29] | 400.12 [393.13, 406.53] | 401.56 [389.45, 433.84] | 400.31 [390.92, 402.03] |
| sync | 85.67 [84.60, 86.72] | 87.66 [87.39, 89.67] | 87.61 [87.18, 96.10] | 86.33 [86.12, 86.94] |

Paired ratios below 1 favor the specialized arm. Full point ratios, quartiles and peer controls are in [comparisons.csv](comparisons.csv).

| Operation | Specialized/generic median [range] | Faster pairs | Specialized/stock median [range] | Faster pairs |
|---|---:|---:|---:|---:|
| read | 1.0463 [0.6532, 1.0789] | 2/7 | 1.0308 [0.7804, 1.1438] | 3/7 |
| write | 1.0144 [0.5821, 1.0885] | 3/7 | 1.1353 [0.9433, 1.3023] | 2/7 |
| rpc | 0.9800 [0.8596, 1.0577] | 4/7 | 0.9939 [0.7050, 1.0342] | 4/7 |
| stat | 0.9804 [0.8796, 1.0243] | 5/7 | 1.1421 [1.0416, 1.2173] | 0/7 |
| sync | 0.9848 [0.7892, 0.9953] | 7/7 | 0.9988 [0.9873, 1.0670] | 4/7 |

Reads and writes show paired median regressions versus the unchanged loaded body. Metadata specialization's roughly 2% point improvement versus generic does not overcome the full path cost: it is 14.2% slower than stock at the paired median, and slower in all seven pairs (range 4.2?21.7% slower). This is the requested observed no-help case. RPC's favorable generic contrast occurs in only four pairs and includes ratios above one; it does not establish stable improvement. The lower-file sync arm is faster than generic in all seven pairs, with a 1.5% median contrast, but is not consistently faster than stock. Its unchanged peer also shifts by about 1.1% at the median, and output alone does not establish the selected equivalent body's engagement. Do not promote that small contrast into a verified optimization claim.

The lower-file sync case was the planned optimization-opportunity negative control: original Linux returns before the datasync-dependent upper-file work. Smaller source/JIT code or a favorable point ratio need not improve whole calls. Mapping/TLB effects, compiler quality, native boundaries, copying and scheduling remain real costs despite adding no producer dispatch.

## Verifier tiers and independent execution/correctness evidence

| Specialized body | Normal verifier | Executed tier | Selected-body diagnostic |
|---|---|---|---|
| `vfs_read` | reject -13; native sequence | trusted | selected 65-byte call returns 64; peer returns 65 |
| `vfs_write` | reject -13; native sequence | trusted | selected 65-byte call returns 64; peer returns 65 |
| `unix_stream_sendmsg` | reject -13; native sequence | trusted | selected send returns 64; peer returns 65 |
| `vfs_fstatat` | reject -13; incomplete do_getname memory contract | trusted | selected no-follow diagnostic follows link; peer observes link |
| `ovl_fsync` | reject -13; native sequence | trusted | publication/restoration pass; output alone is not an engagement witness |

Trusted logs additionally name incomplete rw_verify_area, put_pid and ovl_path_type contracts. The loader attempts normal verification and retains its real rejection before privileged trusted execution. The rule program's verification is not verification of these Linux bodies or their whole reachable paths. No tool prefiltered these selected functions before compiler/verifier/JIT decisions.

The 65-byte/symlink diagnostics deliberately violate the producer promise after timed windows, use sufficiently large buffers, and are excluded from timing/correctness samples. They distinguish four selected bodies from their unchanged peers, not admission of arbitrary assumptions.

The separate `probe-checks` diagnostic uses the same prepared programs with no timed trials. Selected writes actually change the file to v; the unselected peer reads v and restores u. Read/write preserve EFAULT/EBADF, RPC preserves EFAULT/EPIPE, and metadata preserves ENOENT/EFAULT on selected and peer paths at the stable arguments. Actual sync-descriptor inode/device/PFN agree. All generic/specialized cases retain TSC, finish with zero status and no kernel fault markers. [functional.csv](functional.csv) retains extracts; raw is `results/uc1-specialized/functional/checks/`.

Immediate enumeration can retain program IDs after detach. In that diagnostic one remains at the one-second observation and none at five seconds. This is observed retirement by five seconds, not an exact five-second latency or proof for arbitrary in-flight work; [retirement.csv](retirement.csv). The existing AOTDEMO function check also passes after the shared hold-protocol change (`1 passed`, `results/uc1-specialized/aotdemo-regression.log`); its old return-EAGAIN canary is a regression control, not the automatically generated result.

Host compiler controls check 2048 differential scalar values, retained entry ABI/shared volatile effects, folded argument branches, and malformed/conflicting promise diagnostics. The final producer emits byte-identical assumption IR for all five KVM-tested specializations. [compilation.csv](compilation.csv) and [preflight.csv](preflight.csv) retain compilation and initial load evidence.

## What the fixed-argument transformation actually removed

Post-run reanalysis on 2026-11-03 uses the exact ten retained `program.o` files already listed in [compilation.csv](compilation.csv), without recompilation, another guest or changes to any latency sample. LLVM 18 `llvm-size -A OBJECT` supplies `.text` and `.bpf.native` section sizes; `.text` bytes divided by eight give BPF instruction **slots**, including both slots of wide immediates. These are pre-packaging object sizes, not dynamically executed instructions, final JIT sizes, reachable-native-code sizes or whole-image coverage. The new CSV columns retain each arm separately. The independent timing review below predates this additional code-shape reanalysis.

| Function | Generic BPF bytes / slots | Specialized BPF bytes / slots | Slots removed / text reduction | Native-section bytes generic / specialized |
|---|---:|---:|---:|---:|
| `vfs_read` | 1024 / 128 | 984 / 123 | 5 / 3.9% | 1256 / 1256 |
| `vfs_write` | 1616 / 202 | 1584 / 198 | 4 / 2.0% | 1256 / 1256 |
| `unix_stream_sendmsg` | 2864 / 358 | 2832 / 354 | 4 / 1.1% | 592 / 592 |
| `vfs_fstatat` | 264 / 33 | 184 / 23 | 10 / 30.3% | 0 / 0 |
| `ovl_fsync` | 496 / 62 | 456 / 57 | 5 / 8.1% | 592 / 592 |

The `.bpf.native` sizes describe the native-section package, including its descriptors; they are not a count of native instructions or work executed. Their unchanged sizes do not prove byte identity. LLVM 18 `llvm-nm --undefined-only OBJECT` also finds identical undefined-symbol sets for read, write, RPC and sync. For stat, specialization removes only `__getname_maybe_null` from that set. A remaining import is not evidence that a particular timed operation called it.

Thus these specific argument promises shrink the emitted BPF text by only four or five slots in four cases. Metadata removes ten slots (30.3%), yet its complete specialized operation remains slower than stock in every measured pair. This separates a real automatic code-generation effect from the missing end-to-end benefit; it does not causally attribute the slowdown. Removed instructions need not be on the hot path, and the count does not measure their cost. The producer has not specialized the remaining mutable file/mount context or discharged native memory contracts. More repetitions of these unchanged promises would not fill those gaps. A further UC1 performance experiment should first obtain a source-justified, load-bearing stable assumption and use the general compiler/admission mechanism, while preserving this negative cohort.

## Preparation, invalidation and amortization

These are observed source-compilation walls and median control intervals. Publish includes verification/JIT/load/publication/owner readiness; detach includes owner exit and existing restoration. They are not bare mapping-update latency. Cold shared extraction, packaging and other unmeasured work are omitted, so these are partial preparation costs, never a complete zero-overhead cost model.

| Operation | Compile s | Publish ms | Detach ms | Median paired saving ns/op | Optimistic break-even uses lower bound |
|---|---:|---:|---:|---:|---:|
| read | 17.661 | 276.321 | 0.891 | -10.362 | no positive saving |
| write | 20.461 | 332.652 | 0.879 | -3.612 | no positive saving |
| rpc | 29.258 | 312.955 | 2.412 | 2182.123 | 13552367 |
| stat | 20.558 | 68.945 | 1.043 | 7.588 | 2718400063 |
| sync | 15.485 | 233.377 | 0.982 | 1.332 | 11800563273 |

[costs.csv](costs.csv) calculates `(observed compile + median publish + median detach) / median paired saving`, only when that saving is positive. This is an optimistic point-estimate bound, not a demonstrated causal gain or full cold-start accounting. Each specialized arm executes 980,000 timed selected operations; even these optimistic positive bounds exceed that reuse. No measured preparation-amortized win is established. The 841.90-second stock baseline build is comparison setup, not charged as specialization preparation. [controls.csv](controls.csv) retains individual intervals.

## Interruption and cohort separation

At 2026-11-03 05:10:37 UTC the existing Workspace container was OOMKilled and automatically restarted at 05:10:39. UC1 did not restart the Workspace/host or change resource limits. The originating allocation is not established. Completed support pairs 00?02 remain valid exported groups; support 03-aot's unexported prefix is archived and excluded. Missing support labels resumed with fresh guest staging and unchanged inputs. No pair mixes a pre-OOM and post-OOM arm. The shared PVC, main checkout and pushed commits survived; existing Coder SSH recovered after normal startup. Diagnostic fallback used kubectl-home exec into the same owning Workspace. Stale UC1 transports were closed after verifying their remote jobs were gone, without stopping other agents.

[interruption.json](interruption.json), `results/uc1-specialized/interruption-20261103T051037Z/`, and the support CSV's explicit excluded row retain that event. All pristine-stock pairs run later in a separate fresh cohort and are not pooled with support-native values.

## Reproduction and retained inputs

Work from main in `/workspaces/repository`. Durable inputs are `/workspaces/uc1-inputs` (about 3 GiB, below 20 GiB); AOT producer inputs remain under `/workspaces/AOTDEMO-inputs` and `/workspaces/IMAGE-inputs/compiler-20261031-lazy`. Raw primary runs are `results/uc1-specialized/paired-stock/`; support runs are `results/uc1-specialized/paired/`. The source images, native optimized source, selected original bitcode, generic/specialized compiler outputs, prepared objects, frozen executables and launch snapshots are retained.

Build the existing producer with Clang/LLVM 18, then generate a variant with `version-object ORIGINAL.bc ASSUMED.bc '' --share-data --constant-argument=FUNCTION:INDEX:VALUE`. The same `compile_source`, `tools.aot.census.prepare` and `tools.aot.prepare_image_inputs.prepare` libraries used by the AOT producer compile/package it against the matching AOT BTF; no second compiler pipeline exists. The original selected IDs are recorded in `/workspaces/uc1-inputs/source/functions-0.tsv`.

A complete individual primary boot can be replayed through the existing guest library with its retained exact launch snapshot:

```python
from pathlib import Path
from tools.kvm_guest import guest
r = Path('/workspaces/uc1-inputs'); a = Path('/workspaces/AOTDEMO-inputs')
cycle, arm = 0, 'stock'  # choose stock or aot; repeat the recorded rotated pairs
files = {'probe': r/'probe', 'image-link': a/'image-link', 'lower.img': a/'lower.img'}
for name in ['vfs_read','vfs_write','unix_stream_sendmsg','vfs_fstatat','ovl_fsync']:
    for mode in ['generic','specialized']:
        for p in (r/name/mode/'prepared').iterdir():
            if p.is_file(): files[f'bundles/{name}/{mode}/{p.name}'] = p
source_arm = 'native' if arm == 'stock' else 'aot'
image = r/'stock-build/arch/x86/boot/bzImage' if arm == 'stock' else a/'component-aot-fixed.bzImage'
guest(r/'replay', Path('results/uc1-specialized/replay'), image, files,
      (r/f'{cycle:02d}-{source_arm}-launch.sh').read_text(), f'{cycle:02d}-{arm}',
      memory_mib=2048, timeout_seconds=600, retire_staging=True,
      extra_qemu_args=('-cpu','host,pcid=off,la57=off'), kernel_args='pti=off')
```

Use a fresh replay output/staging path. Stock launches use only ordinary Linux interfaces and standard BPF ID enumeration; they never load an eBPFOS-only program/link. Stock image rebuild: immutable `git -C kernel archive v7.1.8`, the recorded effective stock config, and `make O=/workspaces/uc1-inputs/stock-build LLVM=-18 PAHOLE=/workspaces/IMAGE-inputs/pahole -j6 bzImage` from the archived source. The exact source, config and build versions are above.

## Limits and paper decision

No profile proves these producer promises. Arbitrary userspace behavior, foreign flag/mount/credential mutators, all shared-state obligations, every interleaving, retained selected handles after transfer, whole-source equivalence and complete configured-image admission remain unproved. Source generation does not repair the verifier's native-sequence or memory-contract gaps. Trusted execution is not verified admission. No extra ordinary-call guard was added by this producer; zero whole-call cost was not established.

No matching PGO/BOLT baseline or profile was cheaply available: perf/LLVM BOLT are absent from PATH and no existing optimized image was found. Those comparisons remain untested; stock default O2 is actually built and measured. The host is shared, RPC latency includes scheduling, source inputs inherit the retained AOT image's compilation history, and plain-image arms can inherit prior preparation. The paired generic/specialized comparison is a specialization ablation/mechanism control with residual order/preparation confounding, not a fully isolated causal estimate; the reported ranges and peer variation further limit interpretation.

Do not use UC1 as a verified performance headline or claim specialization itself is new. The landed result is automatic source generation, honest trusted-tier execution, scoped coexistence/restoration and a real stock comparison that exposes these boundaries. Next work should address generic native-sequence/argument-contract admission and load-bearing stable assumptions before repeating this same comparison, rather than adding another name for per-file specialization. [Fresh independent result review](result-review.md) finds the run valid and complete, the full hypothesis inconclusive, and the research value supporting a mechanism/workload boundary. It recomputes both cohorts and all primary formulas with no blocking defect.

## Completed matched-support control cohort

This cohort is complete: seven paired native-support/AOT boots, with the interrupted prefix retained separately. It is not the pristine-stock comparison. Each numeric latency below is the median of seven boot medians for worker a; the final column is the median of seven within-cycle specialized/generic ratios. Marginal medians cannot be divided to obtain that paired statistic under the observed host/load variation.

| Operation | Support-native ns/op | Plain AOT-image ns/op | Generic-loaded ns/op | Specialized-loaded ns/op | Paired specialized/generic [range] | Faster pairs |
|---|---:|---:|---:|---:|---:|---:|
| read | 287.35 | 383.05 | 435.88 | 274.99 | 0.9936 [0.6137, 2.0657] | 4/7 |
| write | 304.96 | 271.05 | 254.74 | 252.78 | 0.9967 [0.7036, 2.3519] | 4/7 |
| rpc | 121028.21 | 111490.23 | 129746.52 | 112285.81 | 0.8346 [0.3046, 1.2396] | 4/7 |
| stat | 388.80 | 387.79 | 387.69 | 386.93 | 1.0061 [0.9260, 1.0182] | 3/7 |
| sync | 87.40 | 86.74 | 86.62 | 86.03 | 0.9923 [0.9603, 1.4264] | 5/7 |

Full boot-median IQR/extrema and both workers are in [support-summary.csv](support-summary.csv); all paired ratios and pre/post-OOM strata are in [support-comparisons.csv](support-comparisons.csv). [support-results.csv](support-results.csv) retains each timed window and the excluded interruption row. [support-controls.csv](support-controls.csv) retains actual publish/detach intervals. The shared-host variation prevents interpreting marginal medians or isolated favorable pairs as a robust causal speedup. The pristine-stock comparison is reported separately above.

The normal verifier rejection is a native-instruction sequence for read/write/RPC/sync, and an incomplete native memory contract for do_getname in stat. Trusted logs additionally name incomplete rw_verify_area, put_pid and ovl_path_type contracts. These are compiler/contract boundaries, not scope-selection failures.

## Completed static-admission follow-up, 2026-11-03

The continuation in plan.md compiled the identical ten retained inputs using `/workspaces/verify-inputs/native-sequence-current/profile-after`, captured from c7b29f700950291bdf25027c0a3c0057de678f34; its compiler-inputs.json names the SDK/header identities. A byte-preserving copy of the AOTDEMO BTF ELF and its original native-opt.bc reference supplied the existing source-helper proof lookup. The guest still uses the original component-aot-fixed image, old image-link and the retained functional probe, with four vCPUs, 2048 MiB, no PCID/LA57 and PTI off. The initial adapter incorrectly supplied a tool path where prepare_image_inputs expects a binding dictionary; preparation.json retains that caller error. Retrying only preparation with an empty mapping is correct because compilation and loading target the same BTF image; packaging.json retains its successful correction. No source function, compiler rule or verifier exception was changed.

All ten compile, package, load at the trusted tier and pass the existing scoped functional/restoration checks in one completed guest. [admission-retry.csv](admission-retry.csv) retains each normal rejection and terminal status. Read/write still reject native sequences; their retained lowered IR identifies the runtime_ptr_USER_PTR_MAX captured-value obligation. RPC and sync now clear their earlier native-sequence barrier and reject incomplete native memory contracts, first put_pid and ovl_path_type respectively. Metadata still first rejects do_getname's incomplete memory contract. Thus the generic typed-current-task repair makes source progress but no UC1 body becomes verified. This is dependency-only follow-up, not a new performance result or replacement for the independently reviewed latency cohort. Raw output is results/uc1-specialized/admission-20261103; exact inputs, compiled/prepared artifacts and launch remain under /workspaces/uc1-inputs/admission-20261103. No latency sample was changed or rerun.

The operator subsequently redirected this workstream to generic AOT/compiler cost repair (commit prefix CODEGEN). Stop fixed-argument cases; return to specialization only after a measured real-workload gain and normal verifier admission.
## Whole private chain, measured 2026-11-10

The five fixed-argument cases above answer a narrower question than the
maintainer's use case: they freeze a scalar on one function, and an AOT cost of
the whole path swamps the saving. A whole private call chain is a different
test, and it is now measured end to end on real KVM boots.

`codegen/e2-whole-chain/` compiles a private `__x64_sys_pread64` path from
unmodified Linux source with `vfs_read` inlined and a direct call into the
shmem read callback, under one recorded file-operations assumption, and
publishes it for one cgroup over a long-lived descriptor to a hot tmpfs file.
The [headline report](codegen/e2-whole-chain/headline.md) carries the number:

| Comparison, twenty-five alternating pairs pooled over five cohorts | Ratio | Range |
|---|---:|---:|
| Specialized / matched stock (`-Os`, full LTO), elapsed, ten pinned pairs | 1.0483 | [1.0462, 1.0502] |
| The same comparison, twenty-five pairs on the unpinned host | 1.0512 | [1.0151, 1.1501] |
| Specialized / matched stock, process CPU time | 1.1250 | [1.0000, 1.2000] |
| Specialized / ordinary `-O2` stock, elapsed | 1.1028 | [1.1013, 1.1994] |
| Specialized / its own generic arm, elapsed | 0.9532 | [0.8791, 1.0383] |

So the chain is slower than stock in every pair, while the constant-field
transform itself helps by about 5% against the identical chain without it. The
gap belongs to the image, not to the transform: the bodies grow (`vfs_read`
116 to 181 instructions), the four `pt_regs` window checks each replaced
entry performs cost 2.7 ns per call, and the rest of that image's own overhead
is 1.12 for a hot read and 1.83 for fork ([cost
analysis](codegen/e2-whole-chain/cost-analysis.md),
[image cost](codegen/e2-whole-chain/imagecost-analysis.md)).

Two further results matter for scope, both measured rather than assumed. A
peer process outside the selected cgroup keeps the original path and pays only
the image cost ([selection](codegen/e2-whole-chain/selection-analysis.md)). A
selected process that also reads a file on another file system gets that
handle served by the substituted body, so its reads return zero bytes: the
substitution is keyed by the process, and the recorded assumption must name
every file the selected process can reach ([per
file](codegen/e2-whole-chain/perfile-analysis.md)).

The bodies load and publish at the **trusted** tier; the ordinary verifier
still refuses them. Performance and verification are separate results, and
only the first is measured here.


## Real database feasibility, 2026-11-14

**Status correction, 2026-11-15:** the observations below do not establish
execution of the proposed function body. Candidate receipts record trusted
loads with `attach_btf_id=0` and the diagnostic "no resident native target;
no entry binding". A successful cgroup publication and a program's allocated
JIT address do not witness calls into that address. Conversely, that diagnostic
alone does not prove absence of execution: the current task-view publisher
resolves explicitly supplied target BTF IDs independently of load attachment.
The application runs retained neither an entry-byte comparison nor sampled
execution within the loaded replacement. Their rates remain observations;
the earlier attribution of differences to the policy is unestablished.

The current task excludes cache, fault and readahead policies as the use case.
These completed runs are retained as tuning controls and a negative lesson
about execution evidence. No further run of this candidate is planned.

CS4 now starts with a Native-kernel policy, then uses the shared per-object
publication mechanism. The retained application extract is
[application-results.csv](application-results.csv), with the workload and
controls in [application-plan.md](application-plan.md). These are feasibility
measurements, ahead of the live per-file case and final paired cohort.

Each guest has four vCPUs and 2 GiB, an uncompressed LevelDB with two million
records and two million Zipf-distributed successful reads through upstream
YCSB-cpp, plus a 60-second Redis memtier burst. Both processes overlap for
about 60 seconds; the database's full-run aggregate also includes solo time.
It is a fixed-work completion metric, not a steady co-location rate.

| Native process policy pair | Original ops/s | Candidate ops/s | Original p99 us | Candidate p99 us | Redis original/candidate ops/s | Redis original/candidate p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| Original then candidate, jobs 904/905 | 5811.8 | 31338.7 | 6025.22 | 1699.84 | 203457.72 / 211727.99 | .359 / .335 |
| Candidate then original, jobs 910/911 | 6225.69 | 28778.7 | 5988.35 | 1840.13 | 198789.93 / 212717.85 | .399 / .327 |

Both pairs exceed the requested ten-percent improvement against the original
Native policy; recorded peer metrics improve. Both finish two million reads,
with zero reported read/reply/connection errors and zero failing before/after
SST checksum checks. The second pair uses actual checkout 0ac5481e27 in both
worker headers and the same recorded kernel/base attributes as the first.
Independent database loads have different SST layouts. Two pairs do not
establish a final uncertainty estimate.

A stronger existing alternative is Native with 16 KiB device readahead set
before files open: 28500.4 ops/s and p99 1168.38 us. The first candidate is
9.96 percent faster but has a 45.5 percent worse p99 against that control;
the second also has a worse tail. Thus the new policy has yet to establish
a consistent advantage over existing offline tuning. The sync-only variant
targets the retained large asynchronous windows. The Native-first instruction has been followed by Native-only
case jobs; the compiled-image controls predate that instruction.

Execution loads are trusted. Independent ordinary-only proof attempts on
both Native (909) and compiled isolation (902) reject the original at a
ptr_cpumask variable offset and the candidate at an untrusted nullable
pointer. Exporter success records completed diagnostics, not admission.
Pre-client cgroup publication and post-exit detach do not demonstrate
mid-run replacement, rollback under load, or per-file scope. CORE owns that
publication mechanism. The same-process file trace is a scope witness only.

The older hot-read analysis above attributes four entry-window tests to
individual entries; these are stock JIT probe-load range tests removed
image-wide by VERIFIED. Body growth remains a separate read-path cost.


The third pair (912/913, original then candidate) finishes at 6562.91 versus
28925.3 ops/s, database p99 5824.51 versus 1860.61 us. Redis is 202263.81
versus 211898.48 ops/s, p99 0.399 versus 0.327 ms. Read, terminal reply,
connection and unanswered counts are zero; both SST checks fail zero tables.
The candidate uses the newly required scratch disk path, while the already
running original retained its old raw disk. This host-storage placement
change is an additional confound; retain this pair separately from a final
cohort. The actual worker revisions are in the extract. The application
series also supplies the reported cumulative 60-second counts and p99,
preserved separately from full-run aggregates and Redis bucket percentiles.


### Synchronous-only refinement on Native

Job 919 (actual checkout 095bb76a28, unchanged Native image/base attributes)
completed the two million successful reads at 34268.3 ops/s and p99 949.76 us.
Redis completed 13229170 operations at 220485.85 ops/s, p99 .319 ms. Read,
reply, connection and unanswered counters are zero. SST checksum checks
report 1184/1198 tables before/after, failing zero; ordinary database recovery
may produce more tables. The entire 58.36-second database interval overlaps
Redis's 60.24-second interval. No 60-second database sample exists because
the fixed work finishes earlier. Page-in is 5031740 KiB, compared with
14619368 KiB in the previous candidate's second pair.

Against the earlier Native 16 KiB before-open control, this is 20.24 percent
higher throughput and 18.71 percent lower p99; Redis throughput is 3.81
percent higher and p99 equal. This is one nonadjacent feasibility observation,
with different storage placement and independent SST layouts. A fresh
alternating paired comparison on the shared scratch disk is next. The
per-process policy remains pre-client and trusted; per-file publication,
live rollback and ordinary proof admission remain separate pending evidence.

### Completed alternating controls, retained without a causal claim

Jobs 922, 924, 925 and 926 completed on the same scratch disk path and the
same Native image (5,006,336 bytes, mtime_ns 1794671206446750563). The actual
worker revisions are 0dea10f31c for 922 and 805a46bd00 for the other three;
the intervening change corrects a host compiler control fixture, not this
application driver. Each arm reloads its database, so SST layout varies.

| Jobs / order | Native 16 KiB ops/s | Candidate-labelled ops/s | Native p99 us | Candidate-labelled p99 us | Redis Native/candidate ops/s | Redis Native/candidate p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| 922 then 924 | 28928.9 | 30555.5 | 1092.61 | 905.22 | 212280.5 / 222958.28 | .303 / .303 |
| 925 then 926 | 28780.2 | 31907.0 | 988.16 | 891.90 | 216414.67 / 222376.04 | .311 / .311 |

The observed throughput differences are +5.62% and +10.86%; p99 differences
are -17.15% and -9.74%. The first throughput difference falls below the old
ten-percent target. Both arms complete two million successful reads; recorded
read, terminal reply and connection errors and failing SST checks are zero.
Database/Redis overlap is 60.24/60.19/60.18/60.24 seconds in job order, with
database full-run intervals 69.14/65.45/62.69/69.50 seconds. The fixed-work
aggregates still mix the shared and solo portions.

PERF host controls in job 923 overlapped job 922's first thirteen seconds
(19:48:55–19:49:07 UTC); database timing began at guest uptime 160.40 s,
well after that job's host start at 19:48:54. Timing phase contamination is
not observed, while setup/cache interference remains a limitation. All raw
outputs stay under `raw/usecase-applications/20261114-native-tuned-pair*`;
the tracked extract labels the new rows `retired_policy_observation`.

Independent normal-only job 927 rejects both original and candidate with
errno -13: respectively `ptr_cpumask` invalid variable offset and an
`untrusted_ptr_or_null_` memory access. Exporter return code zero means the
diagnostic completed. Trusted loading, successful publication, application
integrity and proof admission remain distinct observations.

## 2026-11-15 — real application switch preparation

Question: are the existing nginx, Redis and PostgreSQL assets and workload
launches ready to attach CORE's per-file, per-request and per-process switch?

Setup: committed driver `38d618c11c`, the shared application bundle at
`/workspaces/store/apps/static`, and the existing workload commands. This
preparation runs on the host and boots no kernel. The three input maps and
launches are prepared in parallel. The PostgreSQL launch includes the existing
post-workload `pg_amcheck` path; it is prepared, not newly executed here.

| Application | Asset mapping and launch syntax | Live publication |
| --- | --- | --- |
| nginx / wrk | Passed | Pending CORE integration |
| Redis / redis-benchmark | Passed | Pending CORE integration |
| PostgreSQL / pgbench / pg_amcheck | Passed | Pending CORE integration |

Raw preparation is `TREE/raw/usecase-applications/20261116-large-application-switch-preparation/`.
`switch-points.json` records unchanged timed commands, asset paths and the
publish/withdraw boundaries with clients kept active. nginx's current tmpfs
sendfile path requires splice-read engagement; a read_iter specialization
does not establish it. Persistent HTTP/Redis connections can carry multiple
requests, and PostgreSQL client PIDs differ from backend and WAL-writer PIDs.
Those identities remain explicit requirements of the actual switch run.

Conclusion: assets and shell launches are ready for mechanism integration.
This is dependency evidence, with no application execution, live switch,
integrity result or performance ratio from the preparation step. Historical
policy experiments and the old arbitrary ten-percent prerequisite do not
block the approved function-body case.

## Concurrent application switch controller, 2026-11-16

Question: can the prepared nginx, Redis and PostgreSQL workloads stay active
in one isolation guest while the existing loader publishes and withdraws a
body version? This step connects existing applications, binding interfaces
and integrity checks. It changes no approved case, benchmark parameter,
measurement definition, frozen paper or design.

Setup: application_cases.py now warms the three established workloads in
parallel, then releases their clients through one barrier. Each server is
created in its own cgroup before it forks workers/backends; clients stay
outside those cgroups. The original five-second warmups, thirty-second wrk
and pgbench commands, Redis four-thread SET/GET commands with one million
requests per test, four vCPUs and 2 GiB guest memory remain. Redis 7.2.5's
benchmark source resets its completion counter for each benchmark, then
invokes SET and GET separately; the documentation describes that existing
command accurately rather than treating the parameter as their combined
request total. All three application paths still use the prepared /tmp
layout. The existing pinning and ordinary host-contention recorder are
reused with host tracing and instruction sampling disabled.

An optional existing package goes through image-link after clients start.
Its child holds the publication while snapshots record actual server/client
identities, client completion state, cgroup membership and open descriptors.
The loader detaches before the final active-client observation. Parsed
publication/restoration receipts and continued client activity are required
before this controller can call the transition complete. This uses the
existing loader and rule interface, not another publisher.

HTTP response bytes and a Redis value retained across the transition are
sampled in parallel around those phases. HTTP samples cover the unchanged
zero-filled benchmark index and a distinct nonzero peer file on the same
filesystem, so a version returning zeros for every file would fail that peer
check. The connections do not identify the serving nginx worker. Redis's
extra key has a separate namespace from the benchmark's keys. Standard
benchmark error reports remain, and PostgreSQL runs pg_amcheck before its
existing shutdown. These are bounded sampled checks, not validation of every
HTTP/Redis benchmark reply or proof for every file a process might touch.

| Focused control | Job | Result |
| --- | --- | --- |
| Parallel app workers, warmup barrier and phase scripts | 1247 | Host preparation and shell syntax pass, one second |
| Phase integrity probes | 1248 | Host preparation and shell syntax pass, one second |
| Retained original sendfile/tmpfs body and image bindings | 1250 | Host preparation passes, two seconds; root BPF section 1,360 bytes and interior code 4,248 bytes |
| Nonzero peer input and probe scripts | 1251 | Host preparation and shell syntax pass, one second |
| Same concurrent workload without and with mid-run publication | 1249 | Queued after the rebuilt-image proofs; no guest result yet |

Source and actual starting checkout identities come from each queue trial's
worker.log, which already retains the pipeline's git/kernel line. A bare
rg --files can omit these ignored logs; they still exist. The source-kernel
checkout column in switch-controls.csv is a source observation, not an
independent identification of a running guest kernel. No new receipt, hash,
identity binding or source snapshot was added.

The original-body preparation reuses prepare_policy's existing retained-IR
witness branch and backend/image binding path. It neither splices source nor
adds an invariant. The initial input is shmem_file_splice_read, matching the
existing nginx sendfile/tmpfs path; one original-body control is not evidence
that the path was exercised. Job 1249 will prepare it again after the shared
image changes, then run concurrent control and publication arms in the same
image. Its rates will be diagnostic, not new paired Native ratios.

Limits: current per-object file/socket choices are cached at creation and
retained through detach. The isolation image disables CONFIG_EBPFOS_PLT;
the io_uring process/file-descriptor request-control fields belong to that
prototype. A cgroup lifecycle, a connection choice or the old io_uring control
does not establish an HTTP-request/Redis-command boundary in these apps.
Per-file coexistence, application request handoff, exercised version identity
and a real invariant-specialized body remain to complete. The existing
controller does not promote its cgroup observation into those claims.

Conclusion: the application/controller integration is committed and its
host preparation is qualified. Kernel admission, actual live switches,
application integrity and performance remain pending real KVM runs. These
controls are ready to run after the M10 image and focused proofs, while the
current census retains its installed pair. The positive specialization
threshold against this configuration's own Native remains unachieved.

### First concurrent Native control, November 16 at 23:11 UTC

The failed census dependency consumed 1249 without execution. Native-only
job 1260 now runs the existing controller against the newly rebuilt base
while CORE updates the AOT image. Its actual starting source is 8504cab8ec
and kernel checkout 035a7de118. Four guest vCPUs are individually pinned to
host CPUs 0–3; the existing contention record is retained. The three server
cgroups, parallel warmups, client barrier and standard application commands
are unchanged. The target completes in 74 seconds.

| Concurrent Native workload | Observed rate |
| --- | ---: |
| nginx | 43,086.1 requests/s |
| Redis SET | 25,452.42 requests/s |
| Redis GET | 114,194.36 requests/s |
| PostgreSQL | 1,984.243147 transactions/s |

All three workers succeed, the controller records continuing clients in its
phases, sampled HTTP index/peer bytes and the retained Redis value agree,
and pg_amcheck succeeds. nginx reports zero connect/read/write errors,
timeouts and HTTP errors. Raw commands, phase observations and output are
under raw/usecase-applications/20261116-case4-native-concurrent. These are
unpaired diagnostic rates from one concurrent control, not speedups, new
benchmark settings or validated per-request/per-file selection. This run
has no publication. The existing original-body preparation/control targets
now honor the already exposed PERF_SWITCH_IMAGE choice with the unchanged
AOT default, allowing a Native live-publication control before the whole
AOT producer completes. Actual publication and version engagement remain
separate evidence to obtain.

### First live original-body control on Native

Job 1262 prepares the unchanged shmem_file_splice_read body in three
seconds against the rebuilt Native base, then completes the concurrent
publication run in 79 seconds. Actual source starts at 332b5e2ba9, kernel
checkout 035a7de118. The existing loader publishes one entry through the
nginx server cgroup rule and restores it; returncode, publication_error and
restoration_error are zero. The body loads in the trusted tier after normal
verification rejects a variable offset on typed pipe_buffer memory. This
is an honest trusted publication result, not static acceptance.

All three measured clients remain active before publication, during the
published interval, before withdrawal and after withdrawal. HTTP index and
nonzero peer samples, the retained Redis value, all worker statuses and
pg_amcheck pass. Rates are nginx 51,051.05 requests/s, Redis SET / GET
21,193.18 / 76,400.03 requests/s, PostgreSQL 2,767.865922 transactions/s.
Raw output and phase observations are under
raw/usecase-applications/20261116-case4-native-original-publication; both
concurrent controls' rates are retained in application-results.csv. The
independent runs are unpaired diagnostics; their rate difference is not a
causal publication cost or specialization gain.

This establishes live publication/withdrawal overlapping real applications
and the stated sampled correctness controls. It does not establish that
this version executed, same-process per-file coexistence, a request-boundary
handoff, every-response integrity, AOT publication or a specialized-body
gain. In particular the receipt's trusted tier and JIT metadata alone do
not establish source-version engagement. Those remain the next evidence.

### Existing process-tree selection exposed to the application loader

Source 05692dc99d factors the existing ancestry-query instruction emission
into kernel_rule.c. Cgroup selection still uses the same query and enforced
subtree. The new image-link --process-tree PID adapter uses the existing
bpf_kernel_rule_task_under query and optional cgroup enforcement; it adds
no kernel change, context field, hot-path guard or new selection mechanism.
The existing application controller can read the selected server's master
PID and select its process family with --switch-process-tree, leaving all
client commands and parameters unchanged. This process-tree predicate
works in the current isolation configuration without the PLT-only process
context field. It selects the root, its threads and descendants; it is not
an HTTP-request/Redis-command boundary.

Focused KVM job 1264 passes in nine seconds (pytest 5.03 seconds). The real
rule changes getpgid to the staged Native getsid body for one child process
and its newly created thread, while a separate peer retains getpgid's
answer. Both processes return their original answers after detach. Their
distinct process groups make the results distinguishable from a native
fallback. This is a selection/control proof using explicitly staged Native
code, not compiled-body execution or safety admission. The checker builds
in the canonical toolchain, with assertions enabled, and adds one focused
KVM node without adding a host unit node.

Application job 1266 then prepares the original compiled body in three
seconds and completes the real concurrent process-tree publication control
in 160 seconds. Its actual starting source/kernel checkout are
05692dc99d / 035a7de118. One trusted shmem_file_splice_read entry publishes
and restores with zero control errors. All three clients remain active in
all four lifecycle phases; sampled HTTP index/peer, retained Redis contents,
worker statuses and pg_amcheck pass. Observed rates are nginx 28,445.21
requests/s, Redis SET / GET 11,847.64 / 19,540.79 requests/s and PostgreSQL
1,246.071929 transactions/s. The workload runs concurrently with CORE's
shared export; ordinary host contention and guest steal records are retained.
Its different rates and duration are unpaired observations and establish
no causal process-selection cost.

The original-body package's operations.tsv is empty. These successful
function publications therefore do not establish per-file operations-table
replacement or retained distinct choices for two files in one process. The
existing file-owner mechanism consumes prepared operations bindings; an
application per-file experiment still needs that actual component packaging.
The current Native family control, the helper's selected/peer/thread proof
and the still-open actual version-engagement/request evidence remain
separate. AOT application publication waits for CORE's sole image producer.

### Original-body process-family publication on the updated AOT image

CORE's sole producer 1256 installed the new AOT image at 00:25 on November
17. Job 1271 starts at 788656048e / kernel checkout 035a7de118 and runs
the same controller on that image, after preparing its original-body bindings
against the image's own BTF. Preparation takes one second; the real application
control completes in 60 seconds. One trusted shmem_file_splice_read entry
publishes and restores with zero control errors. All three clients remain
active in all four phases; sampled HTTP index/nonzero-peer contents, Redis
retained value, worker statuses and pg_amcheck pass.

Diagnostic rates are nginx 53,638.78 requests/s, Redis SET / GET
26,959.99 / 121,124.04 requests/s and PostgreSQL 4,228.573067 transactions/s.
These are unpaired observations from the newly installed image; the earlier
Native controls had different host exposure and supply no causal speedup
comparison. Commands, parameters, four vCPUs, 2 GiB and individual host CPU
0–3 pinning are unchanged. Raw ordinary contention and guest steal records
remain alongside output.

This closes the pending AOT application publication/withdrawal control.
The body remains trusted, version engagement remains unobserved, and the
package still has no operations map. Per-file coexistence, request-boundary
selection and specialization gain remain open.

### Preparing a real operations map and resolving final-link storage

The current component reader streams a source-selected catalog from active
Native/Source inputs without loading the old large catalog. Initial 1274
finishes in 145 seconds but its existing largest-overlapping-source heuristic
selects blkdev_ioctl, not the desired method. The reader now accepts an
explicit component root for its report selection, leaving discovery, closure
construction, admission and default selection unchanged. Explicit leaf roots
also remain selectable. No function allowlist or admission gate is added.
Job 1275 finishes in 158 seconds and retains the actual
function:shmem_file_splice_read component and its discovered
shmem_file_operations.splice_read binding. The existing image compiler and
packager prepare its complete original closure in three seconds (1276),
including the operations map previously absent from the simple witness.

First live control 1277 fails before publication with -ENOENT. Its final
ELF table offset is 2,315,456 while the provider BTF offset is 676,864; the
local VAR is static and the loader's existing fallback only handles globals.
The kernel already resolves unique resident storage by its actual symbol.
The shared link-time lookup now permits a unique local allocation in the
requested provider section to use that existing resolution path. Same-named
local allocations still require matching coordinates. No kernel code, runtime
I/O wrapper, verifier check or compiled instruction is changed.

Focused host control 1280 passes in eleven seconds (pytest 9.06 seconds),
covering unique local movement, ambiguous stale coordinates, exact duplicate
coordinates and the existing provider checks. Initial 1278 failed to compile
its fixture because added variable names collided with existing cases; those
names were corrected. Dependent 1279 never executed. Real control 1281 then
passes in 58 seconds: one trusted entry and its operations map publish and
withdraw, application workers and sampled integrity/pg_amcheck pass. Rates
are nginx 71,971.42 requests/s, Redis SET / GET 27,514.10 / 133,244.50 and
PostgreSQL 4,499.613639 transactions/s. These remain unpaired diagnostics,
not a specialization gain.

An optional control-plane observer reuses the existing handle fixture and
shared module builder. It adds file table/callback identities and bound-map
observations, with no I/O hook or counter. A helper is intended to keep an
unselected handle, open the same inode under publication, invoke actual
splice on both and compare bytes, retain the selected handle after detach
and open a fresh unselected handle. It runs alongside the existing apps.
Initial 1284 is incomplete after 624 seconds: a phase does not complete and
the original hold script waits indefinitely. This establishes no per-file
coexistence or engagement result. The controller now bounds that phase and
retains helper diagnostics on the existing guest console; bounded control
1285 is the next diagnostic. Current application publication remains proven
separately from that unfinished file-choice assertion.

The maintainer's November 20 12:00 UTC kernel/compiler freeze is observed.
The previously failed dependency chain was replaced by producer 1256 and
real image controls 1271; old failed/stashed IDs are not revived. Per-request
handoff, actual file-choice proof and a positive specialized-body comparison
remain open.

Bounded file observer 1285 completes its failure in 104 seconds and retains
the actual observations. Before publication the old handle has zero bound
operations. During publication a second handle of the same inode has one
bound operation and a different file table. However, the old table's callback
also changes to the selected callback address. The assertion requiring its
original callback fails. This is not a successful per-file isolation or
splice execution result. The package publishes both a task-entry view and
an operations table, which mixes the two scopes.

The next control repackages that same original component through the shared
image preparer with text targets disabled, retaining its actual operations
bindings. No compiler body, kernel, workload or measurement definition changes.
The loader receipt now records linked_operations/restored_operations as well
as the unchanged entry counters, so an operation-only transaction can retain
its actual lifecycle result. Only populated tables count. Preparation 1289
and real file-only control 1290 are the next evidence; their existence alone
establishes no engagement or scope result.

Operation-only control 1290 completes its failure in 121 seconds on Native
kernel 035a7de118. Disabling all task-function targets leaves the same
counterexample: the old handle keeps its original table pointer and zero
bound operations, while its splice callback changes to the selected handle's
callback. Both descriptors name the same inode and different file objects.
The assertion fails before any splice transfer. Thus removal of task-function
entries is insufficient, and neither per-file isolation nor compiled splice
execution is established. Raw observations remain under
`raw/usecase-applications/20261117-case4-file-only-probe`.

The shared cgroup policy currently selects at both task and object contexts.
The kernel prepares operation-table pages in the task view even with no
function targets. This offers a concrete explanation for the old table's
unchanged virtual address and changed contents. The next focused control
uses an object-context policy: task context (object identity zero) selects
the empty set; actual object creation selects the prepared operations set.
This reuses the existing binding-rule context and object-owned table cache,
without changing kernel code, compiled bodies or application workloads.

CORE's 01:05 retained producer analysis also limits AOT control 1271: its
00:25 image contains the assembly-output defect fixed at 5b8d821e80. The
observed publication/withdrawal and sampled application outputs remain real
controls on that image; they establish no corrected complete-image case
study result. Native controls and their failure observations are unaffected.

Object-context policy control 1291 fails in 102 seconds on the same Native
base, with a different and predicted observation. Both old and new handles
now retain the original table and callback, with zero bound operations.
The old callback interference is gone, but new-object selection is absent.
No splice transfer runs because the selected-map assertion fails first.
This narrows the missing mechanism to inheritance of an empty task decision:
AUTOBIND marks operation-only generations has_tasks, and
`ebpfos_rule_task_choices` tests that generation flag without examining the
actual choice. Thus a zero task selection is retained and prevents the
existing object resolver from running with the real object identity.

The generic cold-resolution repair must retain only an actually selected
valid task choice. This changes no compiled method, adds no per-call guard
and needs no function/type allowlist. Its kernel edit and shared-base rebuild
follow the active sole producer 1282 so its captured Native inputs and image
cannot be mixed. The object-context publisher is already committed, while
successful file selection, splice engagement and withdrawal retention remain
open until that kernel repair is built and the same focused control passes.

### Same-inode file choices and actual compiled splice, November 17

Generic kernel fix c6acd9425e retains an enclosing task decision only when a
valid version was actually selected. Zero task choices no longer suppress
object-identity resolution. Parent d58173db8e pins it; job 1294 rebuilds the
single Native base in 261 seconds, then the unchanged concurrent application
and optional file control passes in 69 seconds. No hot-path guard, source
method rewrite or type/function list is added. Native/image pairing is not
claimed while the compiled image still predates this base repair.

The old and selected descriptors identify the same inode and distinct Linux
file objects. During publication the old callback stays
18446744071583198944 with zero bound operations; the new selected callback
is 18446744072101056528 in a distinct table with one bound operation.
After withdrawal, that selected table/callback remains retained while a
fresh descriptor again uses the original callback with zero bound operations.
Actual splice executes on old/selected descriptors during publication and
on old/selected/fresh descriptors after withdrawal: all five return 4096
bytes, exactly matching the retained input. This establishes compiled method
engagement through the selected descriptor, beyond a JIT receipt alone.
The body loads in the trusted tier after the recorded normal rejection;
this is not a normal-verifier acceptance or specialization gain.

All application clients stay active in the four lifecycle snapshots; sampled
HTTP bytes, retained Redis value, pg_amcheck and worker statuses pass.
Unpaired rates are nginx 69,559.82 requests/s, Redis SET/GET
27,523.95 / 124,921.92 requests/s and PostgreSQL 4,124.575713 transactions/s.
The probe runs alongside nginx inside its server cgroup; these observations
do not demonstrate that nginx itself dispatched every request to that
method, an application request-boundary selector, all-response integrity or
a throughput speedup. Raw CSV, phase/transfer console, publication receipt,
ordinary host-contention record and application outputs stay under
`raw/usecase-applications/20261117-case4-empty-task-fixed`.

### Rebuilt image: file choices and actual splice execution

Job 1300 starts at b25c104fa1 / kernel c6acd9425e and completes export in
5756 seconds, AOT link in 1728 seconds, then the same concurrent application
and file-choice control in 70 seconds. The repaired image boots and the
actual test passes. This establishes the focused image execution result
that the earlier panic did not supply.

Before publication the old callback is 18446744071585064528 with zero bound
operations. The new selected descriptor uses callback 18446744072101056536
and one bound operation in a different table; both refer to the same inode
and different file objects. Old stays unchanged during publication. After
withdrawal selected stays retained and fresh returns the original callback.
All five actual splices again return 4096 bytes and match the original bytes
exactly. The root executes trusted after its recorded normal-load rejection.
Application clients continue through the four phases, sampled integrity,
pg_amcheck and all workers pass. Unpaired rates: nginx 59,384.86 requests/s,
Redis SET/GET 27,335.10 / 117,564.08 requests/s and PostgreSQL 4,332.283465 TPS.
These diagnostic rates are not a throughput comparison or specialization gain.

The export receipt still says failed: two retained loads return -524,
futex_unlock_pi and bpf_ebpfos_x86_wbnoinvd. The existing partial collector
records both failures and keeps those definitions native; the actual export,
image link and application control complete. They remain explicit limitations,
not successful exports or unreported transport losses. The manifest omits
those failed loads. This differs from the earlier thousands of assembly
aborts and early boot panic, whose timing observations were qualified.
No six-number coverage result is published here.

Raw observations are under
`raw/usecase-applications/20261117-cpu-coordinate-rebuilt`, with full stage
logs under `raw/steps-cpu-coordinate-rebuild`. Paired performance reader 1301
starts after this job and uses the retained Native/image pair. Its results
remain pending. Per-request selection, every-response integrity and a
positive specialized-body gain remain open. The separate operations-owner
lifetime oops reported by CONFIGS is CORE's active repair; this successful
file-handle control does not disprove that intermittent failure elsewhere.

### Server process-family publication on the restored image

Job 1303 completes the original-body process-family control on the same
restored AOT image in 68 target seconds. It starts at reader source
16411f1fcf / kernel c6acd9425e and replaces the earlier broken-image 1271
observation for this current configuration. One trusted root and its operation
table publish and restore, all control errors zero. All three clients remain
active through four lifecycle phases; sampled HTTP bytes, Redis retained
value, worker status and pg_amcheck pass. No file-helper probe is attached to
this process-family control, because that independent helper is outside the
nginx master's ancestry.

Unpaired rates are nginx 57,445.82 requests/s, Redis SET/GET
22,914.23 / 107,968.04 requests/s, PostgreSQL 3,592.980521 transactions/s.
CORE's independent composed guest overlaps this control. These rates do not
measure a process-selection cost, a specialization speedup or every request's
compiled entry. The distinct selected method engagement is established by
the separate actual file-splice control, not inferred from this receipt.

Its originally queued dependency on 1302 was unnecessary: both read the same
installed image and share no generated output. After paired timings ended,
with 52 GiB available and one of two KVM slots occupied, the already queued
1303 was explicitly started beside 1302, respecting the memory and group
capacity. No extra guest was submitted or repeated. Raw process control
remains under usecase-applications/20261117-case4-good-image-process.

### Same process, selected tmpfs and unselected ramfs files, November 17

Question: can the selected process continue using a file with a different
operations table while its new tmpfs handle receives the compiled version?
This addresses the mixed-file correctness failure of the retired process-wide
tmpfs f_op substitution; it does not restore that invalid specialization.

Source 0f0ee1e22f extends the existing file-choice probe with an optional peer.
The unchanged application controller creates a separate root ramfs data file,
then the same helper in the selected nginx server cgroup opens both types.
The normal three-argument helper keeps its original five transfers. No
production selector, kernel context or method body is changed.

Jobs 1324 and 1325 each finish in 61 seconds on Native and the installed 1300
AOT image, kernel c6acd9425e, using the retained operations-only component.
Both verify distinct filesystem types through fstatfs: tmpfs 0x01021994 and
ramfs 0x858458f6. Both publish and restore one root/operation table, with
publication/restoration errors zero and helper rc zero.

| Same-process observation | Native | Compiled image |
| --- | --- | --- |
| Same-inode old/new target handles | Original / selected, distinct tables | Original / selected, distinct tables |
| Selected handle after withdrawal | Selected callback retained | Selected callback retained |
| Fresh target handle after withdrawal | Original callback, unbound | Original callback, unbound |
| Old/new/retained/fresh ramfs handles | Original callback, all unbound | Original callback, all unbound |
| Target splices with exact bytes | 5 x 4096 bytes | 5 x 4096 bytes |
| Peer splices with exact bytes | 4 x 35 bytes | 4 x 35 bytes |

Two target transfers in each boot execute the selected compiled method; the
remaining three target transfers and all four peer transfers use their
original handles/callbacks. The actual pointer and inode observations are in
[mixed-file-handles-20261117.csv](mixed-file-handles-20261117.csv). All three
clients remain active before publication, while published, before withdrawal
and after withdrawal. Sampled HTTP and Redis integrity, all workers and
PostgreSQL pg_amcheck pass under the existing controller.

Unpaired diagnostic rates are Native/AOT: nginx 72,433.00/59,589.20 req/s;
Redis SET 27,708.51/27,520.16 and GET 128,915.82/124,875.12 req/s; PostgreSQL
4,525.964721/3,703.532860 TPS. These single correctness runs do not establish
a throughput ratio or a specialization gain. The selected method still uses
its original implementation and remains trusted after the recorded normal
pipe_buffer offset refusal. The installed AOT image predates the latest
compiler allocation preference.

The test establishes coexistence of selected and unselected handles and
correct accesses to two filesystem types by one process. It supplies no
arbitrary pathname/inode predicate, per-request selector, ext4 execution or
proof for every file type. CORE's separately observed operations-owner
lifetime defect remains open; these successful runs do not repair it.
Raw receipts, nine FILE_SPLICE_BYTES_OK markers in each serial log and
application snapshots remain at TREE/raw/usecase-applications/
20261117-case4-mixed-{native,aot}. No new base/image was built.

### Mixed-file control after the operations-owner repair, November 17

Question: on the repaired full isolation pair, do a process's original,
selected, retained and fresh file handles preserve their callbacks and exact
bytes across live publication/withdrawal while the three applications run?
The original operations-only component and unchanged mixed-file controller
are reused. Jobs 1427 /1794930448458149237 (Native, actual 92990b8872) and
1428 /1794930457501691152 (AOT, actual ae3efee472) both run kernel source
4e83a3af00 and pass in 72 and 61 target seconds respectively. These are two
real KVM correctness runs; the shared runtime-observer/helper build explains
their sequential dependency. Neither builds a new image or base.

Both use the same repaired pair as the completed performance/control-loop
cohorts: Native 5,018,624 bytes / mtime_ns 1794919156527520609, AOT
6,550,528 / 1794929003245344062. CORE's disassembly confirms the operations
owner lock/unlock in both images; the following results are the actual
transaction checks, rather than an inference from that disassembly.

| Observation | Native | AOT |
| --- | --- | --- |
| Root and operations table published/restored | 1 / 1 each | 1 / 1 each |
| Publication/restoration errors | 0 / 0 | 0 / 0 |
| Old versus selected same-inode target handles | Original / selected, distinct tables | Original / selected, distinct tables |
| Selected handle after withdrawal | Selected callback retained | Selected callback retained |
| Fresh target after withdrawal | Original callback, unbound | Original callback, unbound |
| Old/new/retained/fresh ramfs handles | Original callback, unbound | Original callback, unbound |
| Exact target/peer splice checks | Five / four | Five / four |
| Three clients active in all four lifecycle snapshots | Yes | Yes |
| Workers, sampled HTTP/Redis bytes and pg_amcheck | Pass | Pass |

Each run retains nine `FILE_SPLICE_BYTES_OK` markers. The target's five
transfers return 4,096 exact bytes; the different-filesystem peer's four
return its distinct 35-byte contents. Two target transfers use the selected
callback, including after withdrawal; the remaining target transfers and
all peer transfers use their original callbacks. Observed inode/table/
callback addresses are in
[mixed-file-handles-owner-fixed-20261117.csv](mixed-file-handles-owner-fixed-20261117.csv).
This succeeds for the retained component against both current bases; no
binding failure or native fallback is substituted for a selected transfer.
The selected original-body method still uses the trusted tier after its
recorded normal-verifier pipe-buffer offset refusal; this supplies no new
verification or coverage claim.

Unpaired diagnostic rates are Native/AOT: nginx 69,892.41/59,132.85 requests/s,
Redis SET 26,958.54/27,145.14 and GET 114,116.18/117,467.41 requests/s,
PostgreSQL 4,243.889627/3,864.414571 TPS. These correctness windows are not
paired timing measurements, so they establish neither an overhead ratio nor
a specialization gain. Publication state, active-client observations, image
inputs and those rates are retained in
[switch-owner-fixed-results-20261117.csv](switch-owner-fixed-results-20261117.csv).

This control demonstrates the recorded handle lifetime and selected versus
unselected operations types; two successful runs do not prove the absence
of every concurrent owner-lifetime race. It supplies no arbitrary pathname/
inode predicate, unselected new file in the same filesystem, per-request
boundary selector, every-response validation or ext4 execution. The
original-body version has no measured specialization gain. These limits
remain open parts of case 4 and use case 1. Existing workloads/settings,
paper numbers and design stay unchanged. Raw stays at
TREE/raw/usecase-applications/20261117-case4-owner-fixed-{native,aot}, with
their corresponding steps directories; the older controls remain intact.

### Same-filesystem file lifetimes on Native, November 17

Question: can two distinct inodes using the same original operations method
retain the correct file views before, during and after publication? The
existing control adds a nonzero 35-byte peer at
`/tmp/nginx/html/same-filesystem-peer.txt` beside the 4,096-byte nginx target.
This is an additional correctness input; the nginx, Redis and PostgreSQL
commands, durations and switch points stay unchanged. The same original-body
operations package and helper/controller implementation are reused.

Job 1462 /1794940238226968287 passes in 69 target seconds (one real KVM
guest, 19:55:24–19:56:35 UTC). Requested source is 7e3930f742; actual source
is 30cce9f282 and kernel checkout 4e83a3af00. It boots the retained isolation
configuration Native base, 5,018,624 bytes / mtime_ns 1794919156527520609,
without replacing either image. The Native control was advanced ahead of
the full-image chain because it needs only this base. Its shared
`modules_prepare` resource was protected by briefly holding our own queued
image job; that job was immediately re-enqueued after this control.

| Observation | Native result |
| --- | --- |
| Filesystem type, target / peer | tmpfs `0x1021994` / `0x1021994` |
| Target / peer inode | Distinct, same original callback |
| Old target and peer handles during publication | Original callback, unbound |
| New target and peer handles during publication | Selected callback, bound |
| Both selected handles retained after withdrawal | Published table and callback retained |
| Fresh target and peer handles after withdrawal | Original callback, unbound |
| Exact target / peer splice checks | Five / five, 4,096 / 35 bytes each |
| Root and operations table published / restored | One / one each, zero errors |
| Clients active at all four lifecycle snapshots | All three |
| Workers, sampled HTTP/Redis bytes, pg_amcheck | Pass |

All ten transfers report `FILE_SPLICE_BYTES_OK`; this includes the old peer
after withdrawal. Both old handles coexist with newly selected handles for
the same respective inodes. Publication selects the matching object-creation
view: a peer opened during publication is selected too. This result does
not establish arbitrary pathname/inode selection, an unselected new peer
within the same matching view, per-request selection, every-response byte
validation or the absence of every concurrent lifetime race. The original
method still runs in the trusted tier following its recorded normal-verifier
pipe-buffer offset rejection; this is not a new verification result.

Unpaired concurrent diagnostic rates are nginx 55,835.9 requests/s, Redis
SET/GET 27,521.67/117,550.25 requests/s and PostgreSQL 4,062.934135 TPS.
They are correctness-window observations, not a paired performance ratio or
a specialization gain. Detailed inputs and outcomes are in
[switch-same-filesystem-results-20261117.csv](switch-same-filesystem-results-20261117.csv)
and
[mixed-file-handles-same-filesystem-20261117.csv](mixed-file-handles-same-filesystem-20261117.csv).
Raw output remains at TREE/raw/usecase-applications/
20261117-case4-same-filesystem-native. The compiled-image counterpart
completes separately below. Paper, design and benchmark settings stay
unchanged.

### Same-filesystem file lifetimes on the refreshed compiled image, November 18

Question: does the same lifetime control pass on the new full compiler image
after its paired workloads? Job 1463 /1794940257244549389 passes in
102 target seconds, one real KVM guest, 00:12:24–00:14:06 UTC. Requested
source is 7e3930f742; actual source is 2a37146113 / kernel 4e83a3af00.
It boots the new isolation AOT image, 6,554,624 bytes / mtime_ns
1794958855916906664, and keeps the same original operations-only package,
target, peer and unchanged application commands/durations/switch points.
No new image or base is built for this control.

| Observation | Compiled image result |
| --- | --- |
| Target / peer filesystem type | tmpfs `0x1021994` / `0x1021994` |
| Old handles / new handles during publication | Original unbound / selected bound, for both distinct inodes |
| Retained selected target and peer after withdrawal | Published tables and callbacks retained |
| Fresh target and peer after withdrawal | Original callbacks, unbound |
| Exact target / peer transfers | Five / five, 4,096 / 35 bytes each |
| Root and operations table published / restored | One / one each, zero errors |
| Active clients in all four snapshots | nginx, Redis and PostgreSQL |
| Worker/client statuses, sampled HTTP/Redis integrity, pg_amcheck | All zero |

The eleven exact handle observations and ten byte-success markers agree
with the same creation/lifetime semantics observed on Native 1462. The
selected method loads and executes through the trusted tier after its
recorded normal-verifier pipe-buffer offset rejection. This control supplies
neither new normal verification nor arbitrary pathname/inode filtering,
per-request selection, every-response validation or an exhaustive concurrent
owner-lifetime proof. Both newly created matching objects are selected.

Unpaired diagnostic rates are nginx 46,773.09 requests/s, Redis SET/GET
26,254.3/110,963.16 requests/s and PostgreSQL 3,254.658795 TPS. These
separate correctness windows have different host exposure and supply no
paired overhead ratio or specialization gain. The result and handle CSVs
above now include both 1462 and 1463. Raw remains at TREE/raw/
usecase-applications/20261117-case4-same-filesystem-aot, alongside the
unchanged Native evidence. The original-body control passes both images;
a correct specialized body faster than its matching Native remains open.


### Current minimal image: ramfs lifetime diagnostic, November 19

The operator explicitly permits supported cases on the one existing image,
while retaining the no-rebuild instruction. This follow-up uses the minimal
compiled image from November 19 05:52, 4,404,224 bytes at mtime_ns
1795067538965799182, and its 110,579,552-byte ELF at 1795067531538804813.
It supplies no isolation-configuration or paired Native result: the current
Native is the network configuration. The setup is recorded in
`minimal-file-switch-20261119.json`. Existing application commands, settings
and earlier results above remain unchanged.

The existing discoverer previously always opened the Native ELF even when
`--image aot` was selected. `8abc919c1d` passes the selected ELF and forwards
the existing source/root options through the same make target. The focused
existing host node passes in 2.70 seconds. This is a concrete input repair,
not a new mechanism or definition. First discovery 1581 used my erroneous
`function:filemap_splice_read` root argument and selected no closure; its raw
report remains. Root matching takes the plain `root_function`, so corrected
1582 uses `filemap_splice_read`. It selects the existing closure with actual
`def_blk_fops`, `generic_ro_fops` and `ramfs_file_operations` tables. The root
body's source is mm/filemap.c; the requested ramfs source label alone does not
make it a ramfs-exclusive body or selector.

Jobs 1583 and 1584 prepare that closure from current retained units against
the minimal image's own ELF/BTF, then reuse `prepare(..., text_target=False)`
to keep only its operations bindings. Both finish successfully; these are
host preparation results, not executions or normal-verifier admissions.
The make dry-runs and all component compiler/package outputs remain under
`results/minimal-current-profiles-20261119` and the shared tree's
`raw/usecase-applications/20261119-minimal-ramfs-file-choice-*` directories.

`9a454c0dc9` extends the same application controller with a file-only diagnostic:
ramfs target, tmpfs peer, the existing `file-choice-probe`, and existing
`image-link --objects` without cgroup or network setup. Old handles are opened
before publication; the probe then checks new, retained and fresh handles
around withdrawal with its original pointer and exact splice-byte assertions.
The host controller prepares syntax and records supplied files; its one
existing focused host node passes in 2.71 seconds. Host syntax/mocks establish
no kernel result. This diagnostic does not run nginx, Redis or PostgreSQL,
and does not supply arbitrary pathname or request-boundary selection.

The shared observer previously initialized networking unconditionally.
`c02de2564c` makes that same fixture's networking conditional, preserving its
ioctl layout and real file/inode/table/callback observations. Its file-only
mode explicitly leaves socket observations inapplicable (zero). The default
network fixture behavior remains available. The existing SDK builder accepts
fixture flags and can reuse its prepared state rather than call modules_prepare.
Job 1585 builds only this external observer in the existing observer output;
its log contains its module compile/link/BTF steps, not a kernel/image build.
Its undefined imports are copy_from/to_user, fget/fput, misc registration and
ebpfos_operations_bound, with no networking imports. Existing header warnings
remain in raw output. AOT image and ELF size/timestamp observations remain
unchanged after this build.

The SDK is the current network Native build, not the minimal configuration.
One-time `pahole -F btf` inspections find byte-identical nonempty layouts for
file, file_operations, dentry, inode, miscdevice, module and ebpfos_operations
in the two existing ELFs. These finite inspected layouts are compatibility
evidence for the observer's accesses, not an exhaustive ABI proof. The older
pahole reports unknown-kind-17 warnings; the six follow-up types retain stderr
and exit statuses alongside the layout text in the raw folder. No persistent
layout gate, linter, verifier rule or runtime call-path check was added.

Guest diagnostic 1586 (trial 1795101437830578376) uses the existing minimal
compiled image, four vCPUs pinned to host CPUs 0–3, 2 GiB guest RAM and a 12 GiB
job limit. It overlaps compiled-only fork profile 1579; both record that host
exposure, and neither is a clean-host paired cost. The selected method is the
original body; even a passing finite lifetime control would supply no
specialization gain, normal-verifier guarantee or every-file proof. Its actual
execution outcome is recorded below when retained output becomes available.


First guest 1586 completes its capture with a failed diagnostic. The module
loads and returns actual old-handle observations: ramfs 0x858458f6 and tmpfs
0x1021994, both unbound. The method's normal load rejects an invalid stack
read (`R1 off=0 size=8`); the existing trusted retry loads program ID 5.
The loader then returns -22 before attempting publication: it requires a
nonzero task-entry count even though this package deliberately contains only
operations bindings. The probe times out waiting for the unissued publication
marker and aborts (134); publication shell status is one. This is not a
published version, retained selected handle or successful splice control.
All original receipts, verifier output, probe output and serial remain in
that run. This execution establishes the file observer's real loading/access
path; it does not prove all module or kernel behavior.

`17e5a20ae1` relaxes the existing empty-version rejection generically: populate
operations first, then reject only when both entry and operations counts are
zero. The frozen kernel already independently accepts zero function_count
with nonzero operations_count. No kernel/compiler change, new safety check,
per-function exception, new API or measurement-definition change is added.
The same file diagnostic on the same image/package is the focused KVM proof;
its result follows once executed.


Focused KVM proof 1587 passes on the same original minimal image and prepared
package after this runtime-only fix. It starts at 15:21:27 and ends at
15:21:33 UTC, reader checkout 8ef4e5c8b3 containing 17e5a20ae1, kernel checkout
7538567c23. Its receipt reports returncode zero, publication attempted, three
operations tables published/restored and zero publication/restoration errors.
The console correctly reports `linked 0` / `restored 0` task entries; the
existing JSON `linked_entries=1` / `restored_entries=1` counts its one planned
root record, including the table-only record. These are existing distinct
receipt fields, not a claim of task-entry replacement or changed definitions.

| Finite observation | Existing minimal compiled image |
| --- | --- |
| Target / peer filesystem | ramfs 0x858458f6 / tmpfs 0x1021994 |
| Old target, before and during publication | Original table and callback; unbound |
| New target while published | Same inode, distinct file; selected table; one bound operation |
| Retained selected target after withdrawal | Selected table and callback retained |
| Fresh target after withdrawal | Original table and callback; unbound |
| Old/new/retained/fresh tmpfs peer | Original callback; unbound |
| Target byte-checked splice transfers | Five, 38 bytes each |
| Peer byte-checked splice transfers | Four, 36 bytes each |
| Probe / publication shell statuses | Zero / zero |

The selected callback address `ffffffffa0205154` exactly matches the loader's
JIT metadata for `filemap_splice_read`, program ID 5, 1,375 JIT bytes. Together
with the real selected callback observations and exact splice transfers,
this establishes this finite trusted compiled-method execution. It does not
promote the recorded normal-verifier stack-read rejection to admission.
Nine handle rows are committed in `minimal-file-switch-results-20261119.csv`;
nine byte-success markers, full publication/verifier receipts, input records,
serial and host exposure remain in `...-live-operations-fix` raw. The first
failed run is retained separately, never overwritten.

This short run overlaps long fork diagnostic 1579 on the same host CPUs. Its
single host observation has load1 4.56, guest steal deltas zero and undefined
host marker-window duration/runqueue-wait totals. Do not read the missing
scheduler denominator as zero or claim host exclusivity. This is a lifetime
correctness control, with no timed gain, per-request selector, arbitrary
pathname selector, all-file proof or application throughput result. The other
two discovered operations tables are prepared/published but not exercised by
this ramfs/tmpfs probe. The minimal image and ELF retain their original size
and timestamps; no kernel, unit, configuration, Native or boot image was rebuilt.


The existing same-filesystem peer control also passes on this image: 1588,
trial 1795101870010159021, reader 4c3994cee9 containing 1beaf6efdc, 15:24:30–36
UTC. Both files have different ramfs inodes. Old handles remain unbound;
new handles for both files select the published table and JIT callback. Both
retained selected handles keep it after withdrawal, while fresh handles revert
to the original callback and unbound state. Eleven actual handle rows and ten
exact transfers (five 38-byte target, five 36-byte peer) pass. The selected
callback matches JIT root address ffffffffa020715c. Three operations tables
publish/restore, with zero errors. This directly shows matching new objects
are both selected, rather than claiming a unique pathname or inode filter.
No extra image, source version, package or observer is built for this follow-up.
Its existing host node passes in 2.72 seconds, with real shell syntax checks
for mixed/same filesystem scripts and mocked guest/package inputs; no public
node is added. The same raw and CSV retain actual guest evidence separately.

The second run is too short for the host recorder to capture a sample:
maximum host load, host duration and scheduler wait stay undefined, not zero.
It overlaps fork diagnostic 1579, so no host-exclusivity or performance claim
follows. New case-control CSV `target_seconds` fields now read each retained
`times.txt` (1581–1588: 101,99,2,0,3,78,6,4). Earlier appended fields used queue
wall durations; this correction changes the observer record to its column's
existing meaning. Queue receipts and original logs stay intact. These setup
seconds are not workload timings or paper numbers. The separate fork pilot's
target field is likewise corrected from queue wall eight to target seven.


## Relinked isolation case4 attempts, 2026-11-21 (1853–1858)

Six independent KVM jobs ran at kernel `c6426300d8` on relink1804's image:
1853/1854 Native/AOT same-filesystem application runs, 1855/1856 mixed-filesystem
application runs, 1857/1858 AOT file-only mixed/same-filesystem splice diagnostics.
All six return 2 from the pipeline, with the guest incomplete. Native is
5,006,336 B / mtime1795211259818360614ns; AOT6,685,696 B /
mtime1795245295036380412ns. Each run's configuration.json records its actual
selected image. Raw prefix: `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261121-relinked-isolation-case4-`.

The retained observer loads, then its first file snapshot faults inside
`ebpfos_operations_bound`. Native/AOT application arms pass pointer -1;
file-only AOT arms pass0x26. This precedes publication and supplies no completed
selection, restoration, splice or application-integrity result. Read-only
pahole inspection reports file.ebpfos_operations at offset160 in the Nov19
observer module and176 in the actual AOT ELF; module disassembly at0xbd loads
0xa0(%r14) before calling the kernel helper at0xc9. The old observer is
incompatible with this image's file layout. Other fields and the retained
component's compatibility have not been established by these failed runs.

No source, helper, observer, component or image was compiled. The four app
attempts use the retained Nov17 shmem operations package; the two file-only
attempts use the retained Nov19 ramfs package, not newly compiled objects.
Source119db4d107 (4 additions/7 deletions) makes the application reader consume
installed image-link/file-choice-probe without an implicit SDK build. Syntax
and make previews pass; these failures are the real KVM validation outcome.
The next case4 run needs an already-compatible observer under the no-compilation
instruction. Precise per-request selection and the full large-application case
remain open. Raw failures are retained; there is no successful case4 number
for this relinked image. Job1860 was cancelled as a contended diagnostic after overlapping CORE jobs.
Independent job1877 now runs the idle-host performance cohort; profiles follow
it without dependency chains.


## Correct observer, unsupported operations map: jobs1883–1888

Observer1881 now reads the current file layout at offset176, so all six
new guests pass the old-handle observations without the former page fault.
The four Native/AOT application runs and two AOT file-only runs then fail
before publication: publication.rc1, transaction.returncode-1, zero linked/
restored operations and no program-load context or verifier log. Guest
kernel.log says unsupported map type35 and names map_create in Native or
its AOT native-sequence form. This is not a verifier refusal or a completed
splice/file-selection/integrity result.

The exact current source explains it: runtime/link/btf_slots.h's operations
prepare calls rt_operations_map_create, and kernel/kernel/bpf/syscall.c's
map_create permission switch has no BPF_MAP_TYPE_OPERATIONS case. Its
default warns and retains err=-EPERM before ops->map_alloc. Kernel commit
1627290124 removed that case with the capability gate; old7538567c23 has
it. The November22 maintainer instruction now requests a map_create component version with that one case restored, published through the existing global live entry mechanism while the image stays frozen. No new admission gate or image/Native rebuild is needed for that experiment. Its host evidence and pending preparation are in [map-create-20261122/analysis.md](map-create-20261122/analysis.md); actual publication remains to be measured. The older failed operations-map runs above remain unchanged.

All six attempts used the same retained relink1804 images: Native5006336B/
mtime1795211259818360614ns, AOT6685696B/1795245295036380412ns. The new
observer is210488B/1795276001434661080ns. Every failure is appended to the
existing switch-controls.csv and the reader manifest, with its kernel,
selected image, job and raw path. Raw run suffix is -observer176. Original
1853–1858 faulting attempts remain intact. Precise per-file/request selection
and the large-application case are not established by this image.
