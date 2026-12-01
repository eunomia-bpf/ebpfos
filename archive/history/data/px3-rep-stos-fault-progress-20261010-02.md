# px3-rep-stos-fault-progress-20261010-02

Raw: `results/px3-rep-stos-fault-progress-20261010-02`. Date 2026-10-10; workstream PX3. Storage, age and availability are in the [inventory](INDEX.md).

The later native REP STOSQ control runs forward/backward stores in preemption-disabled task scopes and actual pinned hard timers. The fixture has a mapped page with absent upper/lower neighbors and normal, partial-fault and zero-count input families. The guest is native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42; frozen module headers and QEMU/KVM commands are retained. The worker binds to CPU 1 before waking.

The [per-case CSV](px3-rep-stos-fault-progress-20261010-02.cases.csv) shows changed words, destination/count progress, stored value, DF, exception-frame state, faults, context and elapsed time. Captured progress agrees with completed stores, including prefixes retained before a page fault; zero count performs no store. The native fixup reports status and preserves the observed remaining count/destination, and ambient DF is clear after continuation. Saved result/exit report success with no bad-word, context or timeout errors. This review checks the complete guest archive's gzip checksum and parsed aggregates; it does not rerun the guest. Timings include native observer/fixup and guest overhead. This bounded native assembly result supplies no BPF lowering, stock admission, WK gain, compiled component execution or general fault/ordering proof. It does not retroactively complete the first attempt's missing export.

CSV extracts: [px3-rep-stos-fault-progress-20261010-02.001.csv](px3-rep-stos-fault-progress-20261010-02.001.csv), [px3-rep-stos-fault-progress-20261010-02.002.csv](px3-rep-stos-fault-progress-20261010-02.002.csv), [px3-rep-stos-fault-progress-20261010-02.003.csv](px3-rep-stos-fault-progress-20261010-02.003.csv), [px3-rep-stos-fault-progress-20261010-02.cases.csv](px3-rep-stos-fault-progress-20261010-02.cases.csv). They retain key data and failed attempts within their saved scope. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
