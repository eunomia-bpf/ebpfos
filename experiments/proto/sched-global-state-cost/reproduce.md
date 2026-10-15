# Reproduce the compiler question

This is a frozen-input experiment, not a latest-cohort batch. RT retired its
106-root `context-component` and native image-03 inputs during the final audit.
Reproducing the primary comparison therefore requires restoring/rebuilding
those derived inputs, with the objects identified in [artifacts.csv](artifacts.csv).
The scripts accept explicit locations; they never copy canonical IR/BTF/images.
The native fixture uses the retained SC frozen headers/configuration and RT's
matching ordinary libbpf. A different layout must pass the generated BTF field
assertions before any native fixture runs.

1. `run.py --out <run> --stage build --inputs <106-inputs> --vmlinux <native-vmlinux>`.
2. `image.py --out <run> --machine-object <native-aggregate> --vmlinux <native-vmlinux>`.
3. Run `run.py --out <run>` with stages `variants`, `controls`, `native`,
   `compiled`, `checks`, `divide`, `paired`, `context`, in that order.
4. `setup-extra.py --out <run> --mode long`; `image-long.py --out <run>/long-window`;
   `run.py --out <run>/long-window --stage paired`.
5. `setup-extra.py --out <run> --mode current --current-inputs <published119-inputs>`;
   `run.py --out <run>/current-119 --stage compiled`.
6. Run `report.py`, `audit.py`, `audit-current.py`, `complete.py` with `--out <run>`.

The long fixture has its own device,256-element caller buffers, five resident
copies and a separate diagnostic image. It links the still-active derived
primary aggregate in place, keeping the same native Linux bodies and BTF.
The new device's init stub and static-call names are distinct. The scripts
retain failed recipes/output, rather than treating a controller failure as
a verifier rejection or successful timing.

Python only invokes tools, prepares diagnostic inputs and extracts tables.
`shape.cpp` performs all IR changes; the C files are native diagnostic callers,
and the C++ controllers use libbpf's ordinary C API. No product source is changed.

The exact native prefix comparison against RT's retired aggregate cannot be
repeated from a deleted path. `audit.py` instead compares the six selected
native sections with the unchanged canonical native base, and compares the
executed BTF digest with the previously pushed RT extract. It states this
narrower comparison explicitly. `setup-extra.py` refuses a different current
ELF/table or changed call interface, to prevent another cohort being silently
reported as RT's published119-member object.
