# Entry replay duplicates effects of a sleeping pipe write

A native Linux 8,192-byte write to a 4,096-byte pipe published half its bytes
before sleeping. SIGUSR1 made it return 4,096; replaying the full entry with
a second compiled function produced 12,288 bytes, duplicating 4,096 bytes.
Retaining the short-write progress produced the exact baseline sequence.
Evidence: `results/px1-sleep-restart-20261010a/console.log.gz`.

The baseline retained the old call for 150.72 ms; interruption and join took
0.229 ms in the naive case. This exposes a missing semantic obligation for
entry-level waits in `docs/design.md` Safety: restarting needs preserved
progress or reversible effects. It is a concrete counterexample to blind
replay, not an implementation or proof of the end-state switching protocol.
