# Completed load inputs share their compressed cache blobs

Raw: `results/wk-20261012T115821Z/prepared-input-links/`. [CSV extract](wk-20261012T115821Z-prepared-input-links.csv).

The selected 9,864 completed compressed load objects duplicate 988,401,664 allocated bytes already present in P9 blobs. Every gzip decodes successfully and equals its existing content-addressed blob; none is missing or invalid. No selected object is open or has an active preparation folder. Canonical IR/BTF/images are neither copied nor changed.

The retained runner at frozen commit `e9379fd46a0119f18f25411e38b481c8a98bfd37` submits one preparation per row ID. Successful preparation writes its real ELF and saves cache output before removing its temporary folder; a cached restore closes the output before returning. Resource retries select failed preparations, rather than these successful objects. The same-driver recovery reuses completed objects; a changed driver moves old load objects aside before generating replacements. The live controller's shared cache lease protects the referenced blobs during preparation and verification.

State: **inventoried, not linked**. This analysis/extract is pushed before replacing duplicate allocation with atomic symlinks to equal existing compressed blobs. The original load-object paths remain available to the loader and audits. Each captured file, absent temporary folder and decoded blob is rechecked before replacement; missing or changed inputs remain untouched. Re-read every linked object afterward. Gzip wrappers may differ; verdict keys consume decoded ELF bytes, including actual callee bodies. No compiler, guest, admission, closure or isolated timing delta is claimed.
