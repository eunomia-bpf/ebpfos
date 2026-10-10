# Split globals retain their source field types

| Compiler rule | Functions newly admitted | Representative differential test |
|---|---|---|
| Describe GlobalOpt's scalar globals with their exact source field, retaining the original fragment binding | Scoped stock KVM: `copy_cpu_funcs` independently admitted; WK whole-image delta pending | 4,096 paired cases, separate native/eBPF KVM boots; zero differences, 4,023 distinct results |
| Previously pushed integer result/declaration projection | No new admission claim: `inode_set_ctime_to_ts` and `simple_inode_init_ts` now emit in scoped checks | Existing integer-result comparison remains unchanged |

WK `110731` has zero own-body losses. Its remaining `global_linkage` failure
loaded after libbpf discarded BTF: eight 8-byte globals were described as the
original 72-byte `pstate_funcs`. The stock BTF diagnostic is `Invalid size`.
The generic ABI pass now projects only complete, unambiguous scalar fields;
code/data pointer types are retained. Instructions and code relocations are
unchanged. No memory contract or verifier rule/limit changes.

The corrected Linux object has usable BTF and its named global success.
The generic configure/observe exports also independently admit on canonical
stock Linux 7.1.8 #10. Differential execution uses Linux
7.1.8-00303-g48cdc9785170 #108, with native Linux #10 run separately;
LLVM 18.1.3/BPF v3. This is representative rule evidence, not execution of
`copy_cpu_funcs` or a whole-image acceptance claim. Pointer-provenance remains held.

[Key CSV](GLOBAL-FRAGMENT-BTF-20261010.csv). Raw:
`results/v-result-projections-20261010.tar.gz`, including scoped recipes,
compiler objects, original BTF fallback, corrected stock logs,
`differential-final/` comparisons and host controls. Initial runner-name and
host-check failures remain alongside corrected attempts. The CSV records
archive size/hash; no canonical IR, BTF or image is copied.
