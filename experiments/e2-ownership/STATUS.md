# E2 status

- Works: libclang field graph for seven pinned kernel translation units with tmpfs regular file code enabled; direct call reachability and per-site boundary table.
- Raw evidence: `results/e2-20261001/` (`compile_commands.json`, `accesses.tsv`, `calls.tsv`, `diagnostics.log`); Clang 18.1.3; all seven parses clean; small fixture test passes.
- Result: pipe has 112 direct foreign private sites and 48 core sites; shmem has zero direct foreign private sites, 169 core sites and two pipe provider sites in this source slice.
- Limit: reconstructed `CONFIG_TMPFS=1` parse, seven units only; no dynamic syscall counts or KVM execution claimed.
- Next: add all configured translation units and indirect call/escape plus lock/RCU analysis before attempting automatic rewrite.
