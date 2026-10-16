# Finished output retirement

After 834c623af9790755b9ad7d192e3deb3be584cfb0 and every prototype analysis/extract were pushed, compared
all prototype files against that commit and found zero open descriptors or
mappings below `results/proto-sched-wide-digit-division-20261016-01`. Removed its 696 files:
296293584 logical bytes / 298680320 allocated file bytes. The directory
contained compressed work/compiler sources, native/JIT/verifier output,
arithmetic records, failed preparations and switch evidence already cited
by analysis.md. Committed instruction/admission/result summaries remain.
No active run, canonical IR/BTF/image, shared RT input or foreign output was
removed. Owned `.build` trees remain0. [Exact record](cleanup.csv).
