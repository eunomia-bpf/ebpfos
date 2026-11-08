# Exact native graph aliases in source effects

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Exact graph aliases retain enclosing source effects; largest unknown-writer barrier | 88 roots; reach 1,580 CORE /14,894 image /853 BusyBox | 0; WK pending | Not run |
| Complete scoped writer/indirect group | 464 functions, 3,380 stores | 0 | Source comparison; no KVM |

**32 stores in 12 functions become data spans; unknown stores 627→595.**
Ten functions lose their last unknown ordinary store, including `path_openat`,
`shmem_get_inode` and `terminate_walk`. Other source and closure obligations
remain. All 2,820 pointer identities, 199 indirect field sets and source operands
stay identical; 464 bodies verify.

Complete BTF graphs must agree, including names, prototypes, qualifiers and
annotations. Every alias retains its callback fields and erased-code marks.
The full object-type suite and 36 parent-span controls pass. The first candidate
broke indexed code transport; schema discovery now retains fields independently
of the whole-record effect refusal.

[Counts and complete scoped comparison](RECORD-ALIAS-EFFECTS-20261015.csv).
Largest-barrier ranking remains [the matching-descriptor census](WRITER-DOMAINS-20261015.md).
Compiler base8ab67c2ba; LLVM18.1.3; prepared4ba598f642f2,
descriptor7ce3db9fac9d. Latest completed WK:704 compiled /91 admitted /78
closure-complete, no SC admission regression. Next WK acceptance pending.
Compressed raw: `results/sc-record-alias-effects-20261015/evidence.tar.gz`.
