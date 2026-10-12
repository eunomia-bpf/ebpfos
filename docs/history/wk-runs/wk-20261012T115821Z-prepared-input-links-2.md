# Further completed load inputs share compressed cache blobs

Raw: `results/wk-20261012T115821Z/prepared-input-links-2/`. [CSV extract](wk-20261012T115821Z-prepared-input-links-2.csv). This second selection preserves the [first 9,864-object outcome](wk-20261012T115821Z-prepared-input-links.md).

The continuing full run has another 6,245 completed objects occupying 615,436,288 allocated bytes. Every selected gzip decodes to its existing P9 blob. The inventory skips 9,864 already linked objects and two open files; no selected work folder, invalid gzip, missing blob or invalid blob was found. The frozen runner remains `e9379fd46a0119f18f25411e38b481c8a98bfd37`. Canonical inputs stay in place.

The same retained preparation code submits one job per ID, closes outputs and saves cache data before removing each work folder, and retries failures only. The live cache lease protects blobs. Recheck metadata, active folders, open descriptors and decoded bytes before atomic replacement; retain changed or unavailable inputs and read back every linked ELF. These are actual compiled bodies, including real callees. Compression envelopes may differ; decoded ELF bytes and verdict keys remain identical.

State: **shared with CAS**. After the inventory push, 6245 completed objects reuse equal existing blobs; 6245 decoded readbacks pass, with 0 changed/active, 0 missing and 0 invalid blobs. Net reclaimed allocation is 589,856,768 bytes; disk measured 85.16%. Outcome: `reuse.json.gz`. No compiler, KVM, admission, closure or isolated timing delta is claimed.
