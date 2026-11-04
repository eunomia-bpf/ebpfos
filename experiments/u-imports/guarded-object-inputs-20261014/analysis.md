# Guarded nullable object arguments

The complete 20-function ownership group gains **0 own bodies and 0 complete
loads** in one paired KVM check. One object changes: `free_uid` receives a
checked nullable `user_struct` argument contract. Its unchanged byte-map test
caller fails that contract. A separate literal-NULL caller passes the contract
and reaches the original body, which then fails the native lock argument's
scalar-only type restriction (`max struct nesting depth exceeded`). This is a
later failure, not admission. The other 19 objects and all 20 field-authority
tables are byte-identical. The [CSV](data.csv) retains all 40 verdicts, both
representative caller controls, the source NULL caller and 2,048 comparisons.

Scope comes from WK's [144219Z result](../../../archive/history/wk-runs/wk-busybox-open-scope-20261014T144219Z-result/analysis.md):
52 U failures, led by these 20 ownership failures; no U admission losses from
the preceding scope. The group includes `has_pid_permissions`, absent from the
older 19-function group. Its conditional task pointer has no source NULL check;
this rule supplies no non-null inference for it. Remaining groups include seven
infinite loops. `pcpu_next_md_free_region` still stops on scalar memory access;
`pcpu_chunk_refresh_hint` still stops on the native argument pointee restriction.
Neither allocator function is repaired or newly executed here.

The C++ argument-description rule now follows constant, nonnegative object
member addresses and permits ordinary source reads, writes and memset only
after the argument's own non-null branch edge. It also permits an additional
guarded, ordinary native `void *` input, which contributes no object requirement.
A required typed consumer must still establish the complete compatible source
object. The argument may not escape, merge through a selection, traverse a
loaded pointer, or flow to an unknown/qualified input. Every caller must satisfy
the emitted trusted-or-NULL prototype. No NULL check is inserted or removed;
no pointer field receives a lifetime. Existing conditional context annotations
(`context_try_acquire:`) stay on the original native call and no longer exclude
an otherwise ordinary pointer signature. This supplies no lock context to the
compiled entry. Native prototypes, field authority, verifier budgets and Linux
source instructions are retained. Manual annotations added **0**, cumulative
production total **1**; the one inferred argument contract is compiler output.

The [host controls](../../../tools/componentizer/native_set/test_forwarded_trusted_arguments.py)
pass all **47** cases (24 described arguments), including guarded member reads,
writes, memset, conditional-context calls, and ordinary void forwarding.
Unguarded member reads, value escape, user-qualified void inputs and the earlier
negative cases remain undescribed. Positive function bodies compare unchanged;
opaque source records are completed as before.

The representative `guarded_owner` retains a source NULL branch. Its non-null
branches either read original `task_struct.prio` (offset 108 from retained Linux
debug types) or call original `task_dump_owner` with stack UID/GID outputs. The
entry selects current task or literal NULL. Before the rule, its fixed-memory
description cannot erase typed write authority, so its caller rejects; this is
not a body verdict. Afterward `Func#2 ('guarded_owner')` passes independently,
the complete load succeeds in **49 processed instructions / 4 states**, and
**2,048 complete records** equal a separate native Linux KVM run: 1,024 NULL
returns, 512 priority reads, 512 native owner calls. The native test module calls
the original Linux implementation on its own current task. The BPF runner uses
the full 32-bit return value. The mixed nonzero-scalar/NULL caller rejects
load-only (`typed pointer requires a pointer or literal NULL`); it never runs.
These executions establish the representative's tested contract, not the 20
original functions or a BusyBox closure.

Raw evidence is `results/u-guarded-object-inputs-20261014/` (compressed):
`scope-*` contains the 40 named level-2 receipts/logs and one 4-CPU, 4096-MiB
KVM serial stream; `fixture-*` contains the separate native/BPF executions and
load-only controls (4 CPUs, 1024 MiB); `null-caller-*` contains the extra
load-only source caller. `identity.json.gz`, `prefixes.json.gz`,
`compiler-controls.tar.gz` and `derived-products.tar.gz` retain identities,
pre-type recipes, frozen compiler sources/controls and derived units/objects.
No canonical IR, BTF or image was copied. The matching L1 image is
`c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`,
vmlinux/BTF `3685344d118b69e3f7d322fb32b11f8aac8c5f373292519fd1823f8bd56b3a7d`,
checker `215e4ffe8`. Separate native image:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Loader and other typing stages are frozen WK144219 tools. Both typing arms use
the same earlier U compiler snapshot and differ only in this header, avoiding
concurrent compiler edits; this is an isolated rule pair, not a byte-for-byte
reproduction of every WK144219 typing stage. WK acceptance remains pending;
the queued 163005Z compiler predates this change.

Failed attempts remain explicit. The first representative entry omitted its
named BTF context parameter: optional BTF was discarded and preparation failed,
without independent body verification or execution. Naming that parameter
exposed an entry-context output-store restriction; the transport was corrected
to return the result, leaving `guarded_owner` unchanged. Initial units and
receipts remain in `initial-unnamed-entry.tar.gz`,
`initial-fixture-receipts.tar.gz`, `initial-context-output.tar.gz` and
`context-output-receipts.tar.gz`. An initial host control compile lacked a
declaration; its failed log remains in the controls archive. Final controls and
executions above use corrected inputs; earlier failures receive no admission
credit.

Reproduction: restore the selected pre-type cache blobs with `restore.py`, build
the frozen baseline/candidate type plugins (LLVM 18, `-O1 -g0 -std=c++17 -shared
-fPIC`, LLVM and shared libbpf), then run `prepare.py` and `scope.py`. Build
`fixture.cpp` against LLVM 18 and shared libbpf; provide the retained task-type
unit, native prototype unit and matching vmlinux to produce `fixture-source.bc`.
Run `fixture.py build`, `fixture.py native`, `fixture.py after`,
`fixture.py controls`. `null_caller.cpp` changes only the diagnostic caller of
the actual typed `free_uid` unit to literal NULL; `null_caller.py` records its
load-only check. `report.py` verifies all pairs and writes the extract. Frozen
paths and exact argv are retained with the raw records; no whole-image batch
was run.
