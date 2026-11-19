# verifier/

A separate verifier, not connected to anything.

Operator, 2026-11-04: "验证器可以单独做一个, 但是先不接入. 额外的 check 是不是有一个单独的顶层 verifier 文件夹? 有多少顶层文件夹? verifier 文件夹里面可以用 POC, 测试, 可以加上我们 design 需要的 check, 但是不能接入我们现在的链路. 以及任何 check 都必须放在这个新的文件夹里面"

- Every check lives here: verifier, runtime and compiler checks, including the ones the design describes (docs/design.md, "Current state").
- Proofs of concept and tests are allowed here.
- It is disconnected from kernel/, tools/, runtime/, scripts/ and the rung and measurement pipeline. The shared pytest discovery may collect its standalone tests under the coordinator's 2026-11-19 cleanup instruction; that exception connects no check to a product pipeline.
- Nothing here changes what the kernel accepts or how an image is built.
- Its standalone tests are collected by the shared pytest configuration and reported separately; their existing exclusion from the product host-test limit is unchanged.

## Offline safety reports

Build and run explicitly, only from this directory's entry points:

    make -C verifier
    make test PYTEST_ARGS=verifier
    python3 verifier/offline.py --corpus /workspaces/store/trees/edit-loop-native/inputs --out results/safety/offline

Heavy builds/tests/corpus runs use the existing queue with lane SAFETY. The
input tree is read without its lock and is never an output destination.

CLI controls also have specifications in `tests/compiler/cases/` and use the
same pytest entry. They require their original prepared tools through
the shared `--guest-config` (`--compiler-config` is an alias); missing inputs are explicit skips, not successful
checks. The old separate test recipe is retained in
`archive/tests/legacy-verifier-test.mk`. The standalone build target remains
local to this directory and connects no check to the image pipeline.

Standalone effect-comparison commands accept `--cache-root PATH`; the Python
`checker`, `compare`, scalar `certify` and `SourceBatches` interfaces accept
`cache_root`. Omission retains `/var/tmp/ebpfos-effects-cache`; the old
`EBPFOS_EFFECTS_CACHE` selection moves to these explicit inputs. A supplied
checker binary still bypasses cache construction. Comparison rules and C++
implementations are unchanged.

`make -C verifier effects-config-controls OUT=/path/to/raw PYTHON=python3`
uses the existing effect-control program's `--configuration-only` mode. It
intercepts compiler, installation, comparison, source-reader and Lean work,
and records argument-handoff diagnostics under `OUT/effects-config-controls`.
It adds no public test node and supplies no effect-proof or kernel verdict.
The normal control program continues to run its original full fixture when
the option is omitted. The standalone plan entry also uses its current
`verifier.runtime.link.compatibility_batch` import path.

Standalone guest tests use the shared `--guest-config` mapping for `--inputs`
and the context test's optional `--results-csv`. Derived-context fixtures read
`--derived-plugin` and `--derived-tool` from that mapping, retaining their
existing tool build defaults when omitted. These arguments select test inputs;
they add no check to the image pipeline and change no compiled definition.

The reader parses compiled source LLVM IR once per module and reports every
defined function as JSON Lines. An optional --baseline directory supplies
the corresponding original modules; absent originals stay unresolved. This
source-level report supplies no BPF/JIT translation or memory-safety certificate.

- Typed stores compare complete source pointer slots and declared pointee
  types (or a whole NULL), reusing the existing debug/source resolver.
  Pointer origin, caller validity, lifetime, union/alias ambiguities and
  faithful extraction remain conditions.
- Write authority compares direct argument/global byte ranges with the
  original version. Dynamic aliases and bulk writes stay unresolved; a
  field-set match alone gives no value invariant, ownership or lock proof.
- Direct global calls check LLVM signature/calling convention and provable
  nonnull, alignment and dereferenceable preconditions. Callee postconditions,
  incoming caller contracts and indirect targets remain conditions.
- Data operations retain atomic ordering, bulk-copy and decoded MC data-effect
  obligations. Control/register-state and undecoded assembly uses a conservative
  separate bucket, which can also contain unresolved register-only data operations.
  Decoding effects is not a proof that the JIT emitted a correct KOperation.
- Relative checks reuse the retained dependence-slice comparator, including
  writes, removed calls/synchronization/references and ABI preconditions.
  A contained effect is weaker than functional refinement, preservation of
  every peer invariant, or proof that concurrent effects commute.

A trusted writer can break an invariant assumed by a verified reader.
A verified body is conditional on callers satisfying its preconditions,
including callers whose bodies are trusted or native. Every function report
retains these assumptions. Unresolved evidence is never promoted to a pass.

For original corpus authority, add --baseline with the same input root.
Those relative rows are explicitly original-source identity, with no evidence
about a changed version. Use --pairs to discover all retained original/changed
modules under real-fixes, reporting missing pairs rather than selecting names.
Pairing discovers source_filename, target and layout from LLVM; multi-file
changes compare corresponding translation units rather than their Cartesian product.
Removed global exports are reported as caller-contract changes.

Core/DataKOperations.lean proves atomic old-word/value/frame, compare-exchange
success/failure, bit index/carry, and disjoint forward-copy snapshot semantics.
Core/CallerContracts.lean makes caller preconditions and trusted-writer rely
conditions explicit. Both are model results; corpus-to-machine certificates,
consumed flags/ordering and control-state semantics remain open.

After both corpus commands complete, verifier/report.py regenerates
analysis.md and results.csv from their summaries and function reports.
The raw functions.jsonl files retain every (unit, function) disposition and
each unresolved/violated instruction site, without a hand-maintained name list.
