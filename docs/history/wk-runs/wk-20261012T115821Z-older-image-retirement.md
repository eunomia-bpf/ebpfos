# Retire the unused older WK image tree

Raw: `results/wk-20261012T115821Z/older-image-retirement/`. [CSV extract](wk-20261012T115821Z-older-image-retirement.csv).

The host inventory at 2026-10-12 12:24 UTC finds `.build/wk-typed-store-5c4c21634` occupies 2,005,417,984 allocated bytes, with no command, working-directory, executable or open-file references among 67 observed processes. The WK queue names the retained `.build/wk-typed-store-e538a77cc/image`; no queue references the older tree. Both image build analyses/CSVs and the newer image's [actual scoped KVM check](wk-hubs-20261012T092131448942Z.md) match pushed origin/main bytes. The old image is rebuildable from its committed kernel pin.

Retirement is authorized by the operator's disk instruction and will follow publication of this inventory and extract. It removes only the older generated build tree; canonical assets, active full/scoped runs and the retained newer image remain in place. This inventory runs no compiler or guest and changes no verdict. Removal outcome is pending.
