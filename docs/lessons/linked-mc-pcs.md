# Linked MC branches need virtual PCs

A selected replacement JMP in `.altinstr_replacement` can target `.text`.
Evaluating its displacement with a section-relative PC loses the target after
linking: the `.o` relocation that previously supplied the section is gone.
The configured native caller proof then incorrectly loses register facts.

Use virtual PCs for linked ELF files, locate the target executable section,
then map it into the logical CFG. Keep section-relative PCs and relocations
for ET_REL objects. Transfers outside executable sections remain unavailable;
no register or execution-context state is invented. This follows Design P1/P4.

Evidence: `results/p-inert-ex-20261010.tar.gz`, the first failed native-register
control, eleven passing host controls, and 1,024 separate native/eBPF KVM
pairs with zero differences. The KVM family lifts selected cross-section
JMPs from linked ELF extents, rather than substituting an object-file decode.
All 120 image rows keep their previous body status; new admission is zero.
