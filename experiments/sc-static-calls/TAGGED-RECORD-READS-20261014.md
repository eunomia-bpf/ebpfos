# Tagged record reads, October 14

| Rule / group | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| Read-only record pointers: match complete source/BTF graphs and tags | 4 matching reader functions; all 119 roots checked | 0; three SC losses newly compile, losses 0 | Not run; final 5 original-body KVM loads |

All 65 previous ELFs are byte-identical. Compilation rises 65 → 68. New first stops are two missing bound
tracepoint exports and `_find_next_bit`; all three bodies remain unchecked.
The control body admits in both arms. Six compilation losses remain; WK owns
full barrier/closure acceptance. [CSV](TAGGED-RECORD-READS-20261014.csv).

59 C++/46 Clang-BTF schema controls pass. Frozen baseline `3b10f4307` over
WK `140dbc3c1`, LLVM 18.1.3/image `51a53f1c3344`, 4 CPUs/4096 MiB; limits unchanged.
M2 overlapping source reach: 1577 CORE/14851 image/839 BusyBox, not predicted admissions.
Raw: `results/sc-described-pointer-reads-20261014/` (`evidence.tar.gz`,`kvm/`).
Earlier two control transports were overwritten by retry and receive no credit;
final five triplets are retained. No entry executes.
