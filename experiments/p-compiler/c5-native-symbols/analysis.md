# Native static function import binding

Question: can a source import bind to the original native function when
independent LTO compilations give its static symbol different suffixes?

The shared compiler matches source checksum, C declaration line and C name
to native DWARF and its concrete ELF function address. A native linkage name
is preferred; a unique function symbol at the recorded address also works
when the producer omitted linkage metadata. Component cuts retain the C name.
Calls and stored function pointers use the same rule. There are no suffix
heuristics, cloned bodies, runtime adapters or extra execution checks.
Absent or ambiguous matches remain ordinary relocations for the actual
loader to resolve or reject; no body is refused by this lookup.

The focused input is retained Linux source IR for cpu_device_create, whose
stored release function names device_create_release.22633. The retained
Linux 7.1.8 export kernel has the same cpu.c declaration under a different
ELF/BTF name. The compiler is the patched upstream LLVM 18 BPF backend.
The reusable guest recipe and exact commands are in config.json and raw
results/compile2-static-functions/. The older kernel image was retained
under static-functions/original-kernel when its superseded build was removed.

| Focused check | Result |
| --- | --- |
| Original spelling in real KVM | Actual libbpf unresolved-symbol failure |
| Rebound spelling in real KVM | Trusted load succeeds; ordinary verifier rejects |
| Calls and stored function pointers | Host compiler controls pass |
| Wrong checksum, wrong line, missing debug, ambiguous header statics | Original relocation retained |
| Missing native DWARF linkage spelling | Unique ELF address recovers the real name |
| Repeated binding and instruction comparison | No further change; source instructions preserved |
| Full make test | Passes on the retained validation source |

This finishes the compiler-consumer step. It does not finish the entire
symbol export item. The old export kernel loads the repaired body but its
older AOT export interface still fails; load success is not execution of
that body. A newer retained native image omits static linkage names from
BTF, so its unchanged loader still reports an unresolved import after the
compiler repairs the ELF spelling. The shared native/AOT producer repair
and the final export-and-bind KVM control remain in progress under the same
claim. No whole-image measurement or coverage gain is reported.

The validation input is the plain main-plus-owned-source archive used for
the preceding completed step, extended by this code. It has no Git worktree
or branch; a separate tool cache avoids shared compiler rewrites, and the
historical tests read explicitly selected Git history. Raw setup failures
are retained: incomplete thin-archive input, a plugin predating its named
pass, and a guest pytest configuration under the wrong checkout path.

The consumer now preserves declaration identity across the observed LTO
name drift. The result establishes focused load behavior only; producer
export and execution evidence are still required before closing C5 symbols.
