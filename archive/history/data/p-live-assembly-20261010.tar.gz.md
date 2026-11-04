# p-live-assembly-20261010.tar.gz

Raw: `results/p-live-assembly-20261010.tar.gz`. Date, storage and availability: [inventory](INDEX.md).

This completed archive extends the earlier [preparation record](p-live-assembly-20261010.md). It tests generic LLVM MC recovery from the linked image when old relocatable-object paths are absent. Both assembly inventory arms use frozen compiler base `ce22d751cc5919525239b8bea4de902abc841edf`, LLVM 18.1.3, canonical IR/features and matching descriptors; the original ELF is streamed from its existing archive. The scoped stock load uses frozen WK `073245` stages. The [assembly report](../../../experiments/p-asm-files/BATCH.md) explains this live-input recovery.

The outcome CSV preserves compilation and actual own-body checking separately. `__fentry__`, `__sw_hweight32`, `__sw_hweight64`, `ftrace_stub` and `ftrace_stub_graph` admit as named globals. `copy_page`, `__clear_pages_unrolled` and `memmove` compile but fail at pointer prototypes before their own bodies are checked. These failures are retained, with no admission inferred from successful code generation. The all-entry inventories distinguish definitions, aliases and unavailable bodies, and show restored compilation without loss for their fixed inputs. They differ from earlier available-object/different-BTF inventories.

The original extract preserves the configured-branch/flag family comparison and its image identities. That family admits with canonical stock BTF/image, then executes against native Linux separately on retained L1 `070ca0e24`; it reports paired output agreement. This representative family is distinct from executing each scoped original body. No whole-image WK gain, closure-complete increase or eBPF-kernel boot is inferred. Unsized recoveries and missing descriptor/ABI/context facts remain requirements. This was an archive read, with no compiler or guest rerun and no canonical input copied.

CSV extracts: [p-live-assembly-20261010.tar.gz.001.csv](p-live-assembly-20261010.tar.gz.001.csv), [p-live-assembly-20261010.tar.gz.outcomes.csv](p-live-assembly-20261010.tar.gz.outcomes.csv), [live-assembly-20261010.csv](../../../experiments/p-asm-files/live-assembly-20261010.csv).

Reader inspection version: 9.
Table format revision: 2.
