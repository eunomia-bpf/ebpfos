# Typed writer boundary readback

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain typed write authority at global calls; root writer candidate withheld | 0 | Not run |

[CSV](TYPED-WRITER-BOUNDARY-20261013.csv); raw `results/v-typed-writer-boundary-20261013/raw.tar.gz`. WK `084455Z` supplies all thirteen real KVM receipts: each stop is a call to one of ten shared callees, with an untrusted typed pointer supplied to writable fixed memory. Scoped source checks of the thirteen roots and ten callees leave those call-site failures unresolved; changing a root writer to a trusted contract would not repair them. No product patch or new KVM run. These cohorts now wait while V addresses the VMA rotate and its real callers.
