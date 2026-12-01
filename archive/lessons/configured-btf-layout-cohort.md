# An L1 image from another configuration had different source layouts

A convenient existing kernel build can have incompatible object layouts when its configuration differs from the canonical IR cohort. A missing description then reflects the setup rather than the memory model.

## What happened

P's [current boundary screen/CSVs](../../experiments/p-asm-files/native-boundary-screen-20261015.md)
repeats this exact route-field mismatch in the243-path `path_mount` promotion.
A pointer-field candidate passes14 generic host controls but its complete
native/source graph comparison refuses `vfsmount`→`dentry`→`inode`→callback
`file`168 versus160. Matching-image BTF confirms160. The candidate is withdrawn
before image generation or KVM; a shared prefix is not a complete type match.
Raw: `results/p-native-boundary-screen-20261015/screen.tar.gz`.

The [original-C retention bulk/CSVs](../../experiments/p-asm-files/native-retain-frontier-20261014.md)
uses newer headers initially, producing two760-byte `x86_pmu` records whose full
graphs differ; the existing native resolver refuses them. The relevant
`include/linux/bpf.h` hashes differ from the retained source tree. Replay uses
the retained image's original source/include tree; all5,537 previous graphs
then match. Raw `results/p-native-retain-frontier-20261014/` retains both records,
header hashes and the failed build. Equal sizes do not authorize deduplication.

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) retained early typed-memory attempts using a NET-enabled L1 build against the NET-disabled canonical cohort. The final control used identical configuration hashes; earlier missing field descriptions are excluded from model verdicts. [The report](../../tests/typed-kernel-memory/README.md) records canonical native `2d3e88d9f`, candidate base `fa4111f7` plus the diagnostic patch, LLVM 18.1.3 and pahole 1.31. Evidence: failed attempts, configs and corrected identities in `results/u-typed-memory-20261010.tar.gz`.

## Root cause

Configuration is part of the source ABI: enabling features can change members, offsets and reachable BTF definitions. Reusing an image did not preserve that ABI.

The [October 13 callback-result readback/CSV](../archive/experiments/sc-static-calls/CALLBACK-RESULTS-20261013.md)
again finds default `pahole` exiting zero with 376 `Unknown kind 17` warnings.
Its diagnostic output is retained as `pahole-diagnostic.log.gz` in that raw
directory; the compiler's libbpf reader supplies the source type evidence.

## Options and trade-offs

Reuse saves build effort and disk but is valid only for compatible source/layout inputs. Building the isolated control from the canonical config costs time; comparing actual layouts remains necessary where source or L1 changes can affect them. Configuration hashes alone are not a layout proof. This protects the observed P4 mismatch, changes no stock verifier rule and supplies no performance gain. Canonical files remain read in place.

## Decision and rule location

[Design Compilation](../../docs/design.md) owns exact configured LTO layouts; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns actual compiler/image identities. The control corrected its cohort rather than adding a product identity gate.

## Notice it early

The [October 12 FPU interface readback/CSV](../../experiments/p-asm-files/native-fpu-boundaries-20261012.md)
records default pahole 1.25 exiting zero while printing 376 `Unknown kind 17`
warnings on canonical BTF. Its layout text is not a complete annotation
readback. The scoped C++/libbpf reader instead retains the six requested
signature graphs and three record descriptions, agreeing across canonical and
L1. Both pahole streams and the reader outputs remain compressed under
`results/p-native-fpu-boundaries-20261012/`; no BTF was regenerated.

The [October 11 GS store control](../archive/experiments/u-imports/percpu-stores-20261011.md)
caught an unintended default pahole 1.25 invocation before BTF generation and
rebuilt with the configured 1.31 global-VAR tool. The first build was terminated,
not counted as a candidate image. Its private source also used a typedef absent
from native field BTF; the unchanged nominal/layout matcher refused it. Fixing
the control's declarations to describe the actual native record recovered the
binding without relaxing product matching. Failed builds and source snapshots
are in `results/u-percpu-stores-20261011/diagnostics/` and later attempt directories.

The [typed-store retry](../archive/experiments/u-imports/typed-store-read-facts-20261010.md)
also selected `task_struct.cgroups` from the stock read-safe field list, but
canonical `CONFIG_CGROUPS=n` removes that actual source field. The runner prints
`prerequisite_missing=1`; no program is submitted. Its extractor originally
had only an admission Boolean, which could label this absence as a rejection.
The new CSV explicitly records **not tested**, separately from 39 real verifier
verdicts. Raw serial, configuration and the adjacent CSV retain this finding.

Compare configuration and relevant BTF fields before blaming a missing type or offset on pointer analysis. Keep mismatched-image failures separate from the deciding control.

## Related lessons

[changed vmlinux](changed-vmlinux.md), [measurement identity drift](measurement-identity-drift.md), [debug type recovery](debug-type-recovery.md).

The 2026-10-12 [V type readback/CSV](../../experiments/v-verifier/WK-TYPE-READBACK-20261012.md)
finds a nested `file` size mismatch in four sampled core input graphs:
source 168 bytes, old and refreshed L1 BTF 160. All seven queried formals
match canonical BTF; five fail the L1 graph comparison. This diagnoses
actual layout disagreement without attributing it to configuration alone.
The initial diagnostic stopped on recursive backedges; tracing the existing
matcher's real failure identifies the size check instead. Source queries
remain in `results/v-type-readback-20261012/raw.tar.gz`; no KVM, layout
relaxation or new pointer contract is claimed.

The [P original-declaration capture/CSV](../../experiments/p-asm-files/native-prototypes-20261012.md)
roots 15 source function-pointer declarations through typed variables. The
configured pahole executable still omits all of them with plain `--btf_encode`;
`--btf_features=global_var` retains all 15. Selecting the right executable alone
does not select its variable-encoding features. Both encodings and readbacks
are retained under `results/p-native-prototypes-20261012/`. The same configured
source omits `copy_mc_fragile_key` with `CONFIG_X86_MCE=n`; expecting an emitted
scalar control was an invalid diagnostic assumption. Clang also exits zero
with 42 ignored context-guard attribute warnings. The captured primitive
prototypes agree with LLVM, but that does not recover ignored context tags or
establish pointer/context authority.

The [October 13 CPU-IPI check/CSV](../archive/experiments/sc-static-calls/NATIVE-CPU-20261013.md)
finds no BTF VAR for `__per_cpu_offset`, so the descriptor cannot supply its
array length through that variable. Four guest CPUs and a rounded CPU-mask
word also do not establish the configured capacity. The generic native list
now emits its actual C count as BTF enum metadata: `NR_CPUS=8` becomes an
index maximum of seven in the same image's original function prototype.
`configured-count.json.gz` and `image-btf.raw.gz` remain under
`results/sc-native-cpu-20261013/`. Zero, negative, mismatched and overflowing
count controls refuse; this capacity contract establishes no online-CPU or
IRQ protocol and the load controls execute no hardware call.

The [V group screen/CSV](../../experiments/v-verifier/OBJECT-USE-SCREEN-20261014.md) finds actual source-patch drift: canonical `file` is 168 bytes with trailing `f_ebpfos_route`, while WK's checked native image has 160 bytes and no such member. Direct libbpf reads confirm both layouts; record names and matching prefix offsets cannot justify declaring whole records identical. The private pointer-call candidate changes 0/69 native-pointee objects and 1/65 scalar objects, while the latter's actual first failure is the unchanged `unmap_desc.first` load/dereference; only its separate `mmu_gather` input changes. It is withheld before KVM; no new admission is measured. The default pahole again warns about kind 17; an initial unnamed-record census is retained separately from the named-layout extract.

The [native-BTF finalizer controls/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-BTF-FINALIZE-20261015.md)
initially invoke default pahole 1.25, which exits 64 on `--btf_features` before
metadata generation. The recorded 1.31 encoder passes the unchanged global-storage
suite through the new finalizer. Both attempts remain compressed; no kernel
layout, pointer contract or admission is inferred from the failed encoder. The [RT credential-output registration rebuild/CSV](../experiments/rt-live/credential-write-source-batches-20261022/analysis.md) repeats the same failure with `/usr/bin/pahole` 1.25; the retained canonical 1.31 encoder accepts the configured feature flags. Its raw image attempts retain both commands and tool versions; an encoder failure supplies no KVM verdict. The [November 3 TREE decl-tag sharing check](../archive/experiments/tree-triage-20261103/analysis.md)
repeats the producer-selection trap: exporting `PAHOLE` in the environment did
not override Kbuild's ordinary `PAHOLE = pahole` assignment. The first completed
Core used version 1.25 and its module lacked the callback-table VAR; the contexts
check stopped with ENOENT before program load. Passing `PAHOLE` as a make
command-line variable selected the maintained encoder wrapper; `PAHOLE_BINARY`
selects that wrapper's encoder, rather than selecting the wrapper itself.
The corrected 1.31 Core and matching module contain the actual VAR and pass
the unchanged contexts KVM check. Both producer attempts remain raw. A built
image or an encoder version alone does not establish the needed BTF facts;
this preparation failure was no compiler, verifier or JIT refusal.


The [SC status-dispatch PoC/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-CHECKED-STATUS-20261015.md)
finds another native graph mismatch when generated LLVM debug records and the
historical test module's header records coexist. Direct registration refuses;
opaque forward-record and BTF-normalization attempts are excluded diagnostics.
Three explicit C test frontends preserve that module's header types and call
the actual product-emitted entries without duplicating dispatch logic. Their
96 matching/288 refused KVM cases establish this protocol only, not direct
registration of every generated source prototype. The unchanged nine full
provider reference conflicts still refuse. Raw final cohort:
`results/sc-checked-status-20261015/kvm-error/`.


The [SC complete scheduler reference check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-REFERENCE-GRAPHS-20261015.md)
reproduces all9 refused symbols behind14 uses in13 callers against P's common
image. Their first actual failed comparison is canonical `file`168 bytes with
`f_ebpfos_route` versus retained native DI160 bytes. Every `file` record reachable
from the nine actual image FUNCs is also160 bytes without that field. Both
configurations disable CFI. Keep all23 matching references and the strict
refusals; ordinary configuration equality does not establish source-patch/layout
identity. A first independent-subgraph walker stopped at recursive parent edges;
instrumenting the unchanged comparison supplies the actual first failed node.
Raw: `results/sc-reference-graphs-20261015/`; no new compiler rule or KVM gain.

The [October 16 per-CPU producer check](../experiments/p-asm-files/cpu-instances-20261016/analysis.md) repeats the variable-feature trap: pahole 1.31 with `--btf_gen_all` emitted no VAR/DATASEC for the native family object. Explicit `--btf_features=var,global_var` exposes its original per-CPU object and makes the complete storage proof pass. The native fixture source and corrected flags are retained in `results/p-cpu-instances-20261016/family-source/`; no missing-variable candidate is credited.

The [October26 ramfs binding/CSVs](../archive/experiments/rt-linking/ramfs-20261026/analysis.md) repeats the configured-module mismatch in a separate native oracle. The bound ORC image accepts a 1,216-byte `struct module` observer, while the archived frame-pointer native image expects 1,152 bytes and refuses it before registration. Prepare fresh headers from the archived native configuration and rebuild that observer, including its module descriptor. `MODVERSIONS` is disabled, so the retained export-name list is reused; actual native loading and 32 functional observations pass afterward. Kbuild skips module BTF without a native vmlinux file, which this diagnostic observer does not need. Replacement modules retain BTF and their usual link checks. The failed pair remains raw and receives no completed native-comparison credit; matching source code or kernel release alone did not establish configuration compatibility.

The [October26 socket descriptor-transfer attempts/CSV](../archive/experiments/rt-linking/socket-transfer-20261026/attempts.csv) repeat this mismatch when an older source-version module is reused with the current ORC image. Its retained bytes match its own earlier archive, but the guest refuses `.gnu.linkonce.this_module` before linking. The [queued-rights continuation/CSVs](../archive/experiments/rt-linking/socket-queue-20261026/attempts.csv) repeats that same selection mistake: both initial interfaces stop at module load with the 1,152-byte descriptor, before creating a view or queued object. The previously exercised configured module has a 1,216-byte descriptor. Both failed boots remain raw. Byte retention alone does not establish SDK compatibility. Use the socket generation already rebuilt and exercised against the current image; keep the older-module refusal separate from transfer results. No module-format check is bypassed and no product identity gate is added.
