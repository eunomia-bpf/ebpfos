# U, V, P and RT

U: `idioms/binary_call_results.h` is integrated at the end of
`component_link/elf_prepare.cpp`, after partial-loop cleanup. Match integer
CallInst plus exact existing[0,2) metadata and `icmp ne result,0`, then truncate
the result to i1. No function names, inferred ranges, source call removal or
new ABI. Do not immediately canonicalize it back into a compare before BPF
selection. Keep source-produced ranges; unknown/nonbinary values must retain
the full comparison. The old measured named prototype is now generic.

V:143 functions,372 declarations, six complete diagnostic loads; unchanged
checks/budgets. This removes one BPF instruction and four processed verifier
instructions, not a safety condition. Retained image has2048 subprograms;
a coherent256-cap replay remains open. Latest WK typed-write refusal is
unchanged; keep real runqueue/embedded-lock authority rather than private maps.

P: the remaining try-lock static extras are fully enumerated in origins.csv.
The largest block is10 operand/scratch/dummy-result instructions for two per-CPU
operations, followed by saved registers and flag materialization. These come
from the current instruction ABI and register constraints. A compiler change
must preserve selected CPU/storage origin, INC/DEC flags, preemption semantics
and actual clobbers. Deleting dummy outputs or teaching a private JIT to ignore
them is not this fix. There are no stack spills or saved-loop-state costs here.
Native calls are actual Linux source calls in both versions.

RT: reproduce with run.py stages build/dump/context/switch, a fresh result
directory, and the existing retained scheduler-frontier inputs. The new linked
object is SHA9c9c24ee0e7a36d0e58b64a8cea66252792123dbc292962a697c46a9c1090eff;
metadata/sites unchanged. Same135 bindings93 logic/42 stubs, observers0,
540 matching entry records, rollback journal closes cleanly. There is no new
quiescence scheme or retirement claim. The symbol has no direct/tail caller in
this native image; no new invocation/hit count, speed or BusyBox gain follows.
Fold the generic rule into your new typed-global whole827 build through normal
final preparation. This run is not a verification of that newer object.
