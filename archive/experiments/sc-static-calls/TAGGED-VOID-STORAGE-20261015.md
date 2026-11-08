# Tagged void pointer storage

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Consume native pointer tags before the void sentinel; keep exact annotations | 8 declarations /7 BusyBox functions;13 native views | 0; WK pending | Not run |
| Complete writer/reader scope | 464 functions /3,380 stores | 0 | Source comparison only |

**Unknown stores564→561:** one each in`__kernel_read`, `vfs_read` and
`vfs_write`; each retains another unknown store. All464 bodies verify;
2,820 pointer identities,199 call-field sets and source operands stay identical.
Sixteen new controls and the full object-type suite pass; baseline fails the
positive. [Complete group and checks](TAGGED-VOID-STORAGE-20261015.csv).

The leading unknown-writer barrier remains88 roots reaching1,580 CORE
/14,894 image /853 BusyBox functions ([M2 ranking](WRITER-DOMAINS-20261015.csv)).
The unknown-writer barrier remains open. WK remains704 compiled
/91 admitted /78 closed; next-run acceptance pending.

Compiler base`dc828bd92`, LLVM18.1.3; prepared`4ba598f642f2`, descriptor
`7ce3db9fac9d`. A fresh baseline avoids reuse across differing snapshots.
Raw: `results/sc-storage-layout-20261015/evidence.tar.gz`.
