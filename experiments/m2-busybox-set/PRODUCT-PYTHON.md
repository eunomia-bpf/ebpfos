# Product Python findings after the generator removal

Inspected after `bf36c005` and the kernel/toolchain split in `c2f61029`.
Two untracked runtime drafts were found after the removal; neither was used
to publish a unified measurement. `share_route_types.py` was subsequently
removed by the concurrent cleanup. `unified_cohort.py` still contains the
code production below and imports its now-absent dependencies. Its owner must
port code production to the LLVM C++ toolchain before using it as a round
producer. M2 has not overwritten another lane's draft.

| Draft | Observed code production | Deleted dependencies |
| --- | --- | --- |
| `runtime/unified_cohort.py` | `prepare()` emits `entry.ll`, `source.ll` and `args.c`; `finish()` rewrites BPF assembly with `re.sub`; `main()` emits `function_stubs_generated.c` | `generate`, `entry`, field/identity/output contract generators, `prune_unused_route_kfuncs` |
| `runtime/share_route_types.py` | `share()` matches and rewrites generated C with regex, then emits typed accessor definitions and BTF kfunc registrations | `share_route_arg_kfuncs` |

The measurement reporter now reads TSV and execution logs without importing
the deleted `runtime/select_verified_routes.py`. Its regular expressions parse
guest log records only. The legacy census reporter writes history, and cannot
update the unified headline. Historical recipes remain archived diagnostics.

No complete C++ unified direct-entry KVM round exists yet. The old separate
route runs and synthetic census admissions are not a replacement for that
result.
