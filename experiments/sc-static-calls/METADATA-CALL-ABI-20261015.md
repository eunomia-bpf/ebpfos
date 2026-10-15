# Metadata-only function source witnesses, 2026-10-15

| Rule / complete reported group | Advanced; admitted; lost | Differential check |
| --- | --- | --- |
| Preserve metadata-only code constants across an unused-pointer physical ABI import: 1 remaining reported regression | 1 past importer; admission unmeasured; 0 interface-control losses | Actual importer refusal→success, no runtime call inserted; original body and witness unchanged |

The importer walks every use of the code constant. Only constant graphs ending exclusively in metadata can accompany ordinary direct calls. Global storage, aliases, instructions observing the address, musttail and operand bundles refuse. Existing full source-record/register checks and actual-provider unused-argument proof remain mandatory. The metadata symbol leaf receives the provider's physical declaration while retaining the logical source ABI; genuine calls retain the existing zero-word adaptation.

All14 metadata controls and5 prior direct-import controls pass, including shared metadata/storage, observed argument, layout and register-contract refusals. `llvm-diff-18` finds the original `hrtimer_try_to_cancel` body unchanged. No verifier, KVM, native registration or execution claim; WK owns regression admission/closure replay.

[Counts](METADATA-CALL-ABI-20261015-counts.csv), [controls](METADATA-CALL-ABI-20261015-controls.csv), [identities](METADATA-CALL-ABI-20261015-identities.csv). Raw `results/sc-metadata-call-abi-20261015/evidence.tar.gz` retains exact P caller/provider inputs, both tools, sources and receipts. Initial receipt-path preparation and a negative test mutating only the physical debug record were corrected; the final test changes both complete logical encodings. No canonical IR/BTF/image copied.
