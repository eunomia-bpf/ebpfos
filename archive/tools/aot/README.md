# Retired AOT orchestration fragments

`census-export-capacity-wait.fragment` preserves the unreachable capacity wait
from `tools/aot/census_export.py` at `8ffcef0ecb`. The immediately preceding
`if not (capacity := guest_capacity(...))` already raises on zero capacity,
so the loop cannot execute. The live [census runner](../../../tools/aot/census_export.py)
retains that error, memory accounting and worker selection. This fragment is
historical source, not an executable entry.
