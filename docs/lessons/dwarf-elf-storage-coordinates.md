# Relocatable storage uses section offsets

DWFL relocates the sections of an ET_REL input while decoding its DWARF.
The ELF symbol table still records section-relative values. Comparing the
decoded address directly with the symbol value loses an otherwise valid
allocation. A linked executable does not expose this failure because both
addresses are absolute there.

The [renamed-table PoC](../../experiments/v-linking/l9/renamed-tables/analysis.md)
reproduces the missing VAR in the existing pahole static-storage patch. The
component reader's source declaration lookup already identifies the native
symbol, but the module cannot publish it without its actual provider BTF VAR.
The encoder now subtracts the relocated section base for ET_REL before its
existing section, extent and alias checks. Linked-image coordinates stay
absolute. Focused controls retain the alias rejection and compare allocated
machine bytes; real KVM publishes and rolls back the verified table methods.

The failed guest and the failing relocatable metadata control remain raw in
the PoC's results paths. Metadata repair supplies neither storage ownership
nor a verifier permission.
