# Native-list predicates and one bitfield reader, 2026-10-06

Two real current-cohort functions now pass the native-list **predicate**
subset: `is_mergeable_anon_vma` and `reusable_anon_vma`. Their complete
original bodies are compiled by existing C++ LLVM passes, stock admitted,
bound and called in place. This is a bounded read/predicate demonstration;
list traversal, container conversion and writable links remain unproven.
One bitfield reader, `tracefs_d_revalidate`, also runs, below the required
paired pilot threshold. No broad rollout or whole-cohort gain is claimed.

## Actual execution

| Function | Idiom | Fresh stock admitted | Default BusyBox compiled calls | Focused compiled calls | Fallbacks |
| --- | --- | ---: | ---: | ---: | ---: |
| `is_mergeable_anon_vma` | Native-list singularity predicate | 1 | 5 | 425 | 0 |
| `reusable_anon_vma` | Native-list singularity predicate; READ_ONCE pointer result | 1 | 14 | 250 | 0 |
| `tracefs_d_revalidate` | `eventfs_inode::is_freed` bitfield read | 1 | 0 | 3,552 | 0 |

The default pipe-and-cat BusyBox workload runs **2/3**, **19 compiled calls**.
The focused workload runs **3/3**, **4,227 compiled calls**, zero fallbacks.
Both have native-equal stdout, workload exit zero and first divergence **−1**.
Each guest uses **four vCPUs / 3 GiB**, reaches `F_GUEST_END`, exits QEMU zero
and has empty console recovery. The separate fresh stock-load guest admits
all three objects. First load-rejection classes **(a)/(b)/(c) = 0/0/0**.

The focused workload retains pipe-and-cat, runs a userspace
[VMA split/merge/fork/fault program](list_predicate_workload.c) for 64 rounds,
and performs 32 tracefs event-directory lookup rounds through
[BusyBox](list-predicate-workload.sh). The same executable and shell script
run before and after binding. The demonstration covers those source-valid
states; it is not exhaustive testing of list shapes, concurrent destruction,
bitfield values or native memory state. Counters cover the workload interval
and its control boundaries, not a call-share denominator.

The list predicates preserve typed head-link loads, empty/singular branches,
raw address comparisons and the source READ_ONCE. They need no iterator or
negative-offset cast. Native callers retain their synchronization; L1 supplies
ordinary typed entry and epoch leases. Readonly layout is not write authority
or an acquired object reference. See the
[list design](../../docs/idioms/lists-container-of.md) and
[union/bitfield limits](../../docs/idioms/unions-bitfields.md).

## Observed Kbuild cache defect and repair

The first image admits all three objects but rejects all three bindings with
`ENOENT`: **3 admitted / 0 bound / 0 running**. Its symbol map still contains
the previous two per-CPU binding records. These actual failed stock-load and
composition guests are retained, not counted as execution.

The LLVM native-entry passes read cohort and ABI inputs from the environment.
Kbuild's unchanged command did not depend on their contents. Recreating the
source with `git archive` preserves old source timestamps, so it did not force
recompilation. The generic native builder now includes a content key for the
cohort, source BTF, ABI, pass binaries and supplied authority/context inputs
in `KCFLAGS`. Kbuild's existing command-change rule then rebuilds the objects.
Python computes build configuration; C++ produces all code. This key fixes
observed cache invalidation and adds no runtime admission rule.

The rebuilt image contains exactly the three requested binding records. All
three freshly recompiled BPF objects are loaded again against its actual BTF,
published, bound and exercised. Original Linux bodies and the stock verifier
are unchanged. The optional guest workload/program inputs are orchestration;
the composer runs the same supplied script in both arms. The load-only control
uses separate output files so composition cannot overwrite its comparison.

## Identities and retention

Source and canonical cohort: **1,012 functions**, Linux **7.1.8** kernel
**2d3e88d9fb7725029ffa85e56a6374b204d77a57**, LLVM **18.1.3**;
`/workspaces/canonical/20261006-2d3e88d9f/`. Compiler C++ is frozen at
**3206638dcbc0d9df33a1fd5560e020b30b8b494e**. Native C is the committed source
snapshot. The three immutable source cuts contain no native imports; source
ABI stays canonical, while BTF IDs, symbols and KOperation data are refreshed
from the actual pilot image.

Final image SHA-256:
`1af78b152dfbf577f398771b303e75662e09fe0d590e80bef9bd7b4ee7d459d6`.
The read-only emitted-form audit passes **3 objects / 7 functions / 3 published
exits**, no sidecars or invalid forms. Prior fixes for the 30 invalid forms
remain at their IR origins. The upstream classifier is unchanged, SHA-256
`e4a20c62e2a46eae253379992da8371ee0a6ea9871f83bdf065b71d5973194ac`.
No verifier budgets, bytecode post-processing or kernel function rewrites.
Arena compatibility provides isolation, not verification; these results use
stock verified components.

Raw evidence: `results/v-list-predicates-2d3e88d-20261006.tar.gz`, containing
both images/ELFs/maps/configs, all six completed guest transcripts, all emitted
objects and source cuts, effective commands, source snapshots, the frozen C++
tools, workloads, the import/ABI reports and the cache-failure diagnosis.
Large whole-kernel IR remains canonical. The one active build variant reuses
its Kbuild output; completed cuts and source snapshots are retired after
archive readback and gzip validation.

Archive SHA-256:
`d8dcb7de492b2f6edcecc2d479b6c9758e2511aa2c917a054be5974ea00ce21b`;
**88,506,535 bytes / 671 files / 670 payload hashes verified**, gzip test pass.
Expanded results, completed cuts and the 1.8 GiB source snapshot are removed;
the active owned build is **730 MiB**.

M2's committed `03192afa` census is frozen with this run: per-CPU **460/344**,
list/tree **260/210**, container candidates **122/94**, stored/SSA tagged
pointer candidates **99/70**, RCU **97/74**, user copies **34/12** (current
roots/projected prior-pin load rejections). Union/bitfield payoff is unranked.
These overlapping candidate counts are not new-pin admissions. RCU, user-copy,
tagged-pointer, general container and union designs remain unproven.

M2 subsequently lands `18bde08e`, adding inlined native API scopes: the direct
type counts above are unchanged, but native-import RCU effects become
**305/229** and the joint bundle grows to **404** candidate roots. The current
[design index](../../docs/idioms/README.md) uses that census; the raw run keeps
the `03192afa` snapshot actually used during pilot selection.

**End counts: 3 accepted / 3 running focused (2 running default), classes
(a)/(b)/(c) 0/0/0. Native-list predicates: 2 admitted / 2 running.**
