# verifier/

## Manual changed-version obligations

The same command now has a two-input `--package ... --state ...` mode for
the ten composition and load/unload obligations. It reads existing producer
maps and current mechanism state, reports named model premises and external
contracts separately, and returns zero for open rows. No product pipeline
calls it. See [input format, limits and USECASE commands](tools/componentizer/effects/loader.md).

`tools/componentizer/effects/obligations.py` reuses the retained LLVM source
reader, `SourceBatches` and differential C++ comparator. It reports four
independent `discharged`/`open` obligations for each version and every listed
replaced/co-running predecessor. It has no admission result; open rows return
exit 0. No product build, image, loader, verifier, kernel or queue calls it.

    make -C verifier -j$(nproc) obligation-tools
    python3 -m verifier.tools.componentizer.effects.obligations --config experiments/obligations/config.json --reader .build/verifier/source-effects --checker .build/verifier/contract/contract --out results/obligations/inventory
    python3 verifier/tools/componentizer/effects/test_obligations.py --reader .build/verifier/source-effects --checker .build/verifier/contract/contract --work .build/verifier/obligation-tests --out results/obligations/controls-01

The config has `versions`, each with `id`, `scope`, `require_verified`,
`members` and optional `verdict`. Each member has `function`, `old` (all
predecessors), `new`, and optional `owned_addresses`. A source is
`{"ir":"relative/module.bc","function":"entry"}` or
`{"git":{"ref":"HEAD","path":"committed/module.ll"},"function":"entry"}`.
The verdict selects published CSV records with `csv`, exact `where` fields
and a verdict `field`. Paths are relative to the config. Missing source pairs
stay open; `unavailable` supplies their explanation. Versions run in parallel.
The CLI creates a fresh numbered report directory and retains captured IR,
reader/comparator diagnostics, JSON and CSV. It does not compile inputs.

Discharged means only the supported source abstraction under the report's
explicit extraction, binding, lifetime and input assumptions. Equal complete
graphs discharge shared-effect equality and protocol preservation. Disjoint
ordinary integer global footprints discharge commutation (argument roots
are never assumed disjoint). Declared private writes discharge ownership and
unchanged shared state, conditionally on that ownership. A missing call body,
changed protocol or unsupported alias stays open. Write containment and a
legacy comparator's `allowed` result do not prove equality, synchronization
preservation or old-state acceptance. Shared writes leave rollback-state
acceptance open: no old accepted-state predicate is inferred from old write
ranges. These checks are sufficient cases, not complete decision procedures.

Verifier evidence must belong to the changed version selected by the caller.
A receipt tier cannot override `execution_tier=trusted` or `proof_skipped=1`;
a baseline census does not establish a changed candidate's verdict.
The manifest's completeness and correspondence to actual co-running versions
remain supplied. There is no native/compiler/JIT or concurrent trace proof.
`formal/mapping.md` associates the rows with the named model boundaries;
neither old-state acceptance nor verifier correctness is the `retained`
rollback-residency premise.

A separate verifier, not connected to anything.

maintainer decision (2026-11-04)

- Every check lives here: verifier, runtime and compiler checks, including the ones the design describes (docs/design.md, "Current state").
- Proofs of concept and tests are allowed here.
- It is disconnected from kernel/, tools/, runtime/, scripts/ and the rung and measurement pipeline. The shared pytest discovery may collect its standalone tests under the maintainer's 2026-11-19 cleanup instruction; that exception connects no check to a product pipeline.
- Nothing here changes what the kernel accepts or how an image is built.
- Its standalone tests are collected by the shared pytest configuration and reported separately; their existing exclusion from the product host-test limit is unchanged.

## Offline safety reports

Build and run explicitly, only from this directory's entry points:

    make -C verifier
    make test PYTEST_ARGS=verifier
    python3 verifier/offline.py --corpus /workspaces/store/trees/edit-loop-native/inputs --out results/safety/offline

Heavy builds/tests/corpus runs use the existing queue with workstream SAFETY. The
input tree is read without its lock and is never an output destination.

CLI controls also have specifications in `tests/compiler/cases/` and use the
same pytest entry. They require their original prepared tools through
the shared `--guest-config` (`--compiler-config` is an alias); missing inputs are explicit skips, not successful
checks. The old separate test recipe is retained in
`archive/tests/legacy-verifier-test.mk`. The standalone build target remains
local to this directory and connects no check to the image pipeline.

For `test_complete_source.py` and `test_shared_storage.py`, supply
`--reader` with the absolute path to the prepared `source-effects` binary
from `make -C verifier obligation-tools`. Use separate `--work` and `--out`
directories for each case. The complete source control also accepts
`--kernel-build` for an existing configured build containing
`lib/.refcount.o.cmd`. It defaults to `.build/kernel-x86_64`.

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
