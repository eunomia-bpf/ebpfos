# Generated package batch with P x86 IR and U bindings (2026-10-01)

Command: `python3 archive/history/retired-experiments/modules/batch/run.py --run results/m2-x86-20261001/batch-full --build .build/kernel-x86_64 --table results/m2-x86-20261001/batch-full-coverage.tsv --generated-packages --x86-ir --x86-build-extra .build/m2-x86`.

All 19 rows compile to x86 LLVM IR under Clang 18.1.3 using saved Kbuild commands. The extra isolated Clang build enables `null_blk`; P's original isolated build lacks that saved command. P lowers each generated callback closure and U's bound-import pass runs on it. U currently binds only `fget`/`fput`; no batch closure calls either name, so it resolves no callback import here.

The real 4-vCPU KVM batch completes **5/19** rows: the earlier null, zero, full, dummy and veth takeovers all remain passing; **0/14 new** rows complete. Raw guest logs are `results/m2-x86-20261001/batch-full/arch/{char,dummy,veth}-kvm/guest.log`. Linux is `7.1.8-00160-g77f43346be62`; all passing packages load through the stock verifier. Arena compat execution provides isolation, not verification.

X86-only packages form for dummy (mask `0x7c`, missing transmit) and veth (mask `0x10`, missing transmit and iflink); neither covers its takeover route. The grouped character x86 package stops in BPF codegen, and `null_blk` stops on x86 inline assembly and unsupported `memcpy`/`memset` in its callback closure. The batch selects the generated arch package when it covers more methods; all five KVM passes used those generated packages. X86-only complete takeover is therefore **0/19**. The raw method and compiler logs, route masks, package choices and 19-row table are under `results/m2-x86-20261001/batch-full/` and `batch-full-coverage.tsv`.
