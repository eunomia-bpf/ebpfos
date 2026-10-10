# px3-rotate-full-turn-flags-20261010-01

Raw: `results/px3-rotate-full-turn-flags-20261010-01`. Date, storage and raw availability: [inventory](INDEX.md).

This native four-vCPU AMD/KVM fixture executes CL-count ROL/ROR at 8, 16, 32 and 64 bits, including zero, full-turn and count-mask aliases. GCC 13.3.0 builds against frozen `b809cfaaf37b` headers; the diagnostic guest is Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`. It seeds arithmetic flags and enclosing register bits, then records task and pinned-hard-timer results.

The CSV preserves raw/masked counts, reduced steps, complete register results, initial/returned flags, defined-flag masks, contexts and times. The nested guest result reports zero failures and the guest exits zero. A full turn can retain the value while changing carry; reducing the movement count to zero cannot replace the original flag behavior. The tested 32-bit zero-step forms clear the upper half. Undefined multibit overflow remains excluded from the defined-flag verdict even when its observed bit is recorded.

This is bounded native register behavior on the stated processor, with no BPF compiler/verifier/JIT result, universal undefined-flag contract, source replacement or Linux admission gain. Timing includes flag setup/capture and clock operations. This saved-data review ran no compiler or guest.

CSV extracts: [px3-rotate-full-turn-flags-20261010-01.001.csv](px3-rotate-full-turn-flags-20261010-01.001.csv), [px3-rotate-full-turn-flags-20261010-01.002.csv](px3-rotate-full-turn-flags-20261010-01.002.csv), [px3-rotate-full-turn-flags-20261010-01.003.csv](px3-rotate-full-turn-flags-20261010-01.003.csv), [px3-rotate-full-turn-flags-20261010-01.004.csv](px3-rotate-full-turn-flags-20261010-01.004.csv), [px3-rotate-full-turn-flags-20261010-01.005.csv](px3-rotate-full-turn-flags-20261010-01.005.csv).

Reader inspection version: 9.
Table format revision: 2.
