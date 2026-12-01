# Empty relocation sections have no first entry

The A3 whole-image link left a valid empty relocation section after replacing
all instructions that its old records described. Objtool allocated a
zero-length relocation array, then its first-entry iterator treated the
allocation token as a relocation. AddressSanitizer found the resulting heap
read in `validate_ibt_data_reloc`; the normal build had stopped with SIGSEGV.

The upstream ELF reader now leaves an empty relocation array null and its
iterator returns no first entry when the section has zero records. This
changes no instruction or relocation. The real empty-section host control
and the full merged-image ASan objtool run pass. Raw failure and repair are
`results/aotall-a3/objtool-asan-crash.log` and `objtool-asan-fixed.log`.
The following Kbuild link completed; its guest then exposed a separate finite
pointer-result ABI failure during proc setup, recorded in the A3 runs CSV.

Treat an empty ELF section as an empty sequence. A non-null result from a
zero-length allocation is not its first record. The repository's evidence
and change rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).
