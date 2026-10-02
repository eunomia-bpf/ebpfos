# Same-image BTF availability for missing nested targets (2026-10-02)

The matching `vmlinux` BTF contains one concrete definition for 20 of the
23 distinct names absent from paired object DWARF, two concrete definitions
for `inet6_dev`, and forward declarations only for `sfp_bus` and
`udp_tunnel_nic`. Across the 45 missing target occurrences this is 39 unique
full, 2 ambiguous full, and 4 forward-only. The planner reads BTF once and
records these availability counts beside each affected native handle import.
Per-name type IDs/sizes and per-target statuses are under
`results/p-nested-image-btf-20261002/raw/import-types/layouts/`.

These global BTF definitions are possible schema sources. A name match does
not validate an object-local forward declaration or prove pointer provenance,
lifetime, or callable admission. The four cuts and 337-candidate coverage
screen are unchanged. This was a static audit; no guest execution or verifier
admission is claimed.
