# Fixed-width buffer windows

Raw: `results/v-buffer-mov-20261012/`; [key CSV](BUFFER-MOV-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Proved buffer cursor/count conservation; checked single MOV windows retaining load width, fault status and seed | Pending WK scoped hub check and containing full run | 16,384/16,384 separate-native pairs: zero and address seeds, all four widths, overlap, misalignment and zero-length NULL |

The real nofault body selects four loads and seven ordinary stores, including its three wide fault stores. Original base/count pairs pass the existing `__sz` caller checker; scalar windows use overflow-safe bounds and LFENCE before address formation. Loads retain EX_TYPE_UACCESS; stores acquire no exception recovery. No user address becomes kernel memory. No verifier analysis or budget changes.

Seventy-one host expectations pass: 26 cursor, 29 unsigned-count, six stale-status/raw-result counterexamples and ten existing suffix checks. Both representative objects independently verify the copy global (two globals/functions, 421 instructions). Hardware-fault execution and original-hub admission are unmeasured. The initial variable-offset driver rejects pointer OR before execution and is retained; fixed-offset misalignment avoids that diagnostic artifact.

Candidate image SHA `b50432c09d3abed1adf8f01cf06aa01922f6dcd138ef30f03f95d3a783734dbc`; separate Linux SHA `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`. Kernel step `e81a26d9a` is pushed. The tested build overlays the earlier archived base, rather than claiming full current kernel HEAD; exact hashes, commands, overlay and post-build shared-source snapshot are retained. WK’s completed `082200Z` has zero named admission losses; it does not contain this rule.
