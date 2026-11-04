# Retained assembly census fields

[Recovery analysis/CSV](../../archive/history/wk-runs/wk-input-recovery-20261013.md)
records the actual host check under `results/wk-input-recovery-20261013/`.
The adjacent 88,977-byte CSV retains all seven field families consumed by
`prepare-batch.py`: function, size, address, closures blocked, source candidates,
IR alias source and module-assembly alias target. Its 497 rows and 139 candidates
come from the already committed historical data extracts.

Regenerate with `python3 experiments/p-asm-files/extract-canonical-catalog.py`.
Empty candidate arrays and absent size/address fields retain their original
meaning. The preparer still checks original machine bytes in C++; the CSV
supplies no function body, verifier verdict or admission credit. The original
ELF can be read in memory from the unchanged canonical boot image when its old
archive is absent. No canonical image copy is retained here.
