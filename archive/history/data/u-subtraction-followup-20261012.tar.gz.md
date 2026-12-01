# u-subtraction-followup-20261012.tar.gz

Recorded 2026-10-10 from `results/u-subtraction-followup-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/mixed-subtraction-20261012.md](../../archive/experiments/u-imports/mixed-subtraction-20261012.md):

> Raw: `results/u-subtraction-followup-20261012/`, compressed selected source,
> frozen headers/plugins, compiler diagnostics, objects, verifier/JIT output,
> KVM commands/consoles and complete records. LLVM **18.1.3**. All guest command
> records identify actual private L1 image
> `b50432c09d3abed1adf8f01cf06aa01922f6dcd138ef30f03f95d3a783734dbc`
> (Linux 7.1.8 #9, PREEMPT), and separate native image
> `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
> The shared V image path was rebuilt during source preparation: the earlier
> queried vmlinux hash was `80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`;
> the post-check file is `944e70d9adeb8629b99db6711193c18cc927207e926b55430ece48c584e8ef6f`.
> No matching fixture-free revision or stable source/image pair is asserted.
> The actual same-guest arithmetic comparison remains scoped to the loaded bytes.
> `identities.json.gz` records post-check files separately. No canonical IR, BTF
> or image was copied and no whole-image batch ran.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-subtraction-followup-20261012/stats.log.gz`: BPF program is too large. Processed 1000001 insn
- `u-subtraction-followup-20261012/stats.log.gz`: stack depth 0+0
- `u-subtraction-followup-20261012/stats.log.gz`: processed 1000001 insns (limit 1000000) max_states_per_insn 4 total_states 12503 peak_states 12503 mark_read 0
- `u-subtraction-followup-20261012/initial-diff.log.gz`: before b'{"rc":-28,"errno":28,"stage":"load","load_instructions":18,"global_functions":0}\n' b'umax=0xffffffff,var_off=(0x0; 0xffffffff)) R3=mem(sz=8) R10=fp0\n13: R0=0x3d08b R1=scalar() R2=scalar(smin=0,smax=umax=0xffffffff,var_off=(0x0; 0xffffffff)) R3=mem(sz=8) R10=fp0\n;  @ math64.h:16\n13: (04) w0 += 1                      ; R0=0x3d08c\n;  @ math64.h:15\n14: (1f) r1 -= r2                     ; R1=scalar() R2=scalar(smin=0,smax=umax=0xffffffff,var_off=(0x0; 0xffffffff))\n;  @ math64.h:10\n15: (3d) if r1 >= r2 goto pc-3        ; R1=scalar(smin=0,smax=umax=umax32=0xfffffffe,var_off=(0x0; 0xffffffff)) R2=scalar(smin=umin=umin32=1,s
- `u-subtraction-followup-20261012/identities.json.gz`: .build/u-subtraction-followup/products/loop-counts.so=47bf05752707c4e5827375d547597e50e7eb97d5e3d0233f3809c74a41f94627
- `u-subtraction-followup-20261012/identities.json.gz`: .build/u-subtraction-followup/before-products/loop-counts.so=4aea1ef46a8eddb53ca3a5b248310fd706f80d399db0c4522383fff47d7a7d10

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 142 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-subtraction-followup-20261012.tar.gz.001.csv](u-subtraction-followup-20261012.tar.gz.001.csv).
