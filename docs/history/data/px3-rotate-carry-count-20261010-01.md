# px3-rotate-carry-count-20261010-01

Raw: `results/px3-rotate-carry-count-20261010-01/`. Date, storage and raw availability: [inventory](INDEX.md).

This native KVM fixture executes fixed CL-count RCL/RCR encodings at 8, 16, 32 and 64 bits. It seeds carry and other arithmetic flags, varies raw counts around operand/ring widths and count masks, and compares task and pinned-hard-timer contexts. GCC 13.3.0 builds against frozen `b809cfaaf37b` headers; the guest is the AMD/KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty #63` diagnostic image.

The linked CSV retains raw count, masked count, reduced carry-ring steps, complete register output, seeded/returned flags, defined-flag masks, context and timings. The nested guest result reports zero failures and a successful exit; its full gzip checksum passes. Masked-zero and nonzero counts reducing to zero ring steps are distinct. The latter can change observed overflow while leaving the reduced value unchanged, so reduced step count alone cannot supply flag semantics. Tested 32-bit zero-step forms clear the upper register half; other widths retain their appropriate enclosing bits. Undefined multibit overflow remains an observation, excluded from the defined-flag verdict.

The result is scoped to these register encodings, compiler and AMD guest. It supplies no BPF compiler/verifier/JIT result, CPU-independent undefined-flag contract, replacement-lowering proof or Linux admission gain. Operation timings include flag setup/capture and clock reads. This saved-data review ran no compiler or guest.

CSV extracts: [px3-rotate-carry-count-20261010-01.001.csv](px3-rotate-carry-count-20261010-01.001.csv), [px3-rotate-carry-count-20261010-01.002.csv](px3-rotate-carry-count-20261010-01.002.csv), [px3-rotate-carry-count-20261010-01.003.csv](px3-rotate-carry-count-20261010-01.003.csv), [px3-rotate-carry-count-20261010-01.004.csv](px3-rotate-carry-count-20261010-01.004.csv), [px3-rotate-carry-count-20261010-01.005.csv](px3-rotate-carry-count-20261010-01.005.csv).

Reader inspection version: 9.
Table format revision: 2.

The subsequently [pushed experiment analysis](../../../experiments/proto/archive/native-abi/rotate-carry-count/README.md), [measurement CSV](../../../experiments/proto/archive/native-abi/rotate-carry-count/measurements.csv) and [carry-ring lesson](../../lessons/carry-rotate-mask-versus-ring-steps.md) retain independent whole-ring recomputation and the unusual hard-timer context count whose entry path was not traced. That observed count is preserved without assigning an unmeasured cause.
