# A BPF section name can collide with a global symbol

LLVM 18 rejected a variable named `license` placed in section `license` as an
already-defined symbol. Renaming the variable `_license` left the GPL section
unchanged and compiled. Raw: `results/proto-code-quality-20261010/failed-license-codegen.gz`.
The prototype fixture uses separate names; this is an assembler namespace fact,
not a verifier rejection or a change to the source function.
