# u-sections-20261003.tar.gz

Recorded 2026-10-10 from `results/u-sections-20261003.tar.gz`. Run date 2026-10-03 (name); lane U; stored allocation 379,555,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/SECTION-CONVENTIONS-ALTERNATIVES.md](../../../experiments/u-imports/SECTION-CONVENTIONS-ALTERNATIVES.md):

> The matching image is
> `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`;
> the optimized IR SHA-256 is
> `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`.
> The named feature/bug vector came from all four KVM CPUs using this image,
> with SHA-256 `f8c954dc7b4d625aee531b808c9fd4dca13a729f5f8f180a155c03e77ddbbeff`.
> Its hash is recorded in the driver build inputs. The whole-image inventory
> selects 815 of 1,693 alternative sites; 878 remain as asm. Raw vector and
> inventory: `results/u-sections-20261003/cpu-feature-bits-v2.tsv` and
> `results/u-sections-20261003/alt-selected-current.tsv`.

Recorded command/input/tool observations:

- `u-sections-20261003/canonical-aux/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `u-sections-20261003/canonical-aux/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `u-sections-20261003/canonical-aux/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `u-sections-20261003/canonical-aux/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `u-sections-20261003/canonical-aux/guests/0/guest.log`: OPEN_FAIL -2
- `u-sections-20261003/alt-selected-final.tsv`: rows=51341
- `u-sections-20261003/alt-selected-final.tsv`: counts.kind.module_asm=14212
- `u-sections-20261003/alt-selected-final.tsv`: counts.kind.asm=32516
- `u-sections-20261003.tar.gz:artifact-counts`: member_bytes=1127434611
- `u-sections-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=83
- `u-sections-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1852

The extract contains 362,057 observation/field/table rows from 618 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 48,498 regular files and read 46,129 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-sections-20261003/cpu-feature-bits.tsv: 288 rows disagree with the table header
- u-sections-20261003/cpu-feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-sections-20261003/koperation-canonical-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-sections-20261003/cpu-feature-bits-absent.tsv: 288 rows disagree with the table header
- u-sections-20261003/cpu-feature-bits-absent.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-sections-20261003/cpu-feature-bits-v2.tsv: 318 rows disagree with the table header
- u-sections-20261003/cpu-feature-bits-v2.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-sections-20261003.tar.gz.001.csv](u-sections-20261003.tar.gz.001.csv), [u-sections-20261003.tar.gz.002.csv](u-sections-20261003.tar.gz.002.csv), [u-sections-20261003.tar.gz.003.csv](u-sections-20261003.tar.gz.003.csv), [u-sections-20261003.tar.gz.004.csv](u-sections-20261003.tar.gz.004.csv), [u-sections-20261003.tar.gz.005.csv](u-sections-20261003.tar.gz.005.csv), [u-sections-20261003.tar.gz.006.csv](u-sections-20261003.tar.gz.006.csv), [u-sections-20261003.tar.gz.007.csv](u-sections-20261003.tar.gz.007.csv), [u-sections-20261003.tar.gz.008.csv](u-sections-20261003.tar.gz.008.csv), [u-sections-20261003.tar.gz.009.csv](u-sections-20261003.tar.gz.009.csv), [u-sections-20261003.tar.gz.010.csv](u-sections-20261003.tar.gz.010.csv), [u-sections-20261003.tar.gz.011.csv](u-sections-20261003.tar.gz.011.csv), [u-sections-20261003.tar.gz.012.csv](u-sections-20261003.tar.gz.012.csv), [u-sections-20261003.tar.gz.013.csv](u-sections-20261003.tar.gz.013.csv), [u-sections-20261003.tar.gz.014.csv](u-sections-20261003.tar.gz.014.csv), [u-sections-20261003.tar.gz.015.csv](u-sections-20261003.tar.gz.015.csv), [u-sections-20261003.tar.gz.016.csv](u-sections-20261003.tar.gz.016.csv), [u-sections-20261003.tar.gz.017.csv](u-sections-20261003.tar.gz.017.csv), [u-sections-20261003.tar.gz.018.csv](u-sections-20261003.tar.gz.018.csv), [u-sections-20261003.tar.gz.019.csv](u-sections-20261003.tar.gz.019.csv), [u-sections-20261003.tar.gz.020.csv](u-sections-20261003.tar.gz.020.csv), [u-sections-20261003.tar.gz.021.csv](u-sections-20261003.tar.gz.021.csv), [u-sections-20261003.tar.gz.022.csv](u-sections-20261003.tar.gz.022.csv), [u-sections-20261003.tar.gz.023.csv](u-sections-20261003.tar.gz.023.csv), [u-sections-20261003.tar.gz.024.csv](u-sections-20261003.tar.gz.024.csv), [u-sections-20261003.tar.gz.025.csv](u-sections-20261003.tar.gz.025.csv), [u-sections-20261003.tar.gz.026.csv](u-sections-20261003.tar.gz.026.csv), [u-sections-20261003.tar.gz.027.csv](u-sections-20261003.tar.gz.027.csv), [u-sections-20261003.tar.gz.028.csv](u-sections-20261003.tar.gz.028.csv), [u-sections-20261003.tar.gz.029.csv](u-sections-20261003.tar.gz.029.csv), [u-sections-20261003.tar.gz.030.csv](u-sections-20261003.tar.gz.030.csv), [u-sections-20261003.tar.gz.031.csv](u-sections-20261003.tar.gz.031.csv), [u-sections-20261003.tar.gz.032.csv](u-sections-20261003.tar.gz.032.csv), [u-sections-20261003.tar.gz.033.csv](u-sections-20261003.tar.gz.033.csv), [u-sections-20261003.tar.gz.034.csv](u-sections-20261003.tar.gz.034.csv), [u-sections-20261003.tar.gz.035.csv](u-sections-20261003.tar.gz.035.csv), [u-sections-20261003.tar.gz.036.csv](u-sections-20261003.tar.gz.036.csv), [u-sections-20261003.tar.gz.037.csv](u-sections-20261003.tar.gz.037.csv).
