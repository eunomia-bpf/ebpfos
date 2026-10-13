# A present guest runner still needed its ELF interpreter

The [checked user-read family/CSVs](../../experiments/p-asm-files/native-user-read-20261013.md)
copied an executable into a BusyBox-only initramfs, but `/execute` reported
“not found”: its dynamic ELF interpreter was absent. That completed guest
ran zero cases. Building statically then exposed libelf's zstd compression
dependency; adding the actual `-lzstd` link dependency produced the runnable
artifact. Both failures remain in `results/p-native-user-read-20261013/`.

File presence and executable mode do not establish loadability. Package the
actual interpreter/libraries or use a complete static link for this transport;
do not classify missing runtime dependencies as compiler/verifier failures.
The corrected native and compiled guests match 1,408 records and exit.

This is an infrastructure recurrence to detect during runner preparation,
not a reason to change kernel semantics, verifier budgets or program bytes.
[Execution evidence](../../AGENTS.md) governs the recorded claim.
