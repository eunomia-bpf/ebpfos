# Queued guest retains consumed assets while remaining source copies retire

Raw: `results/wk-20261012T115821Z/queued-guest-remaining-source/`. [CSV extract](wk-20261012T115821Z-queued-guest-remaining-source.csv). This follows the [three-directory retirement](wk-20261012T115821Z-queued-guest-source-retirement.md).

The remaining 20 extracted source directories, excluding `source/tools`, contain 33,173 files and 382,808,064 allocated bytes. Every file/link equals its committed kernel blob at `7939ca97abd7be6d7b3b7d781c57eaf11b928883`; no authored change or active process reference appears in this selection. Source root files, all tools and all native image build files are retained. No canonical IR/BTF/image is copied.

The queued image `9534c876d19e`, ELF, configuration and matching `source/tools/lib/bpf/libbpf.a` are read and hashed in the extract. WK consumes these completed assets at its normal boundary, with unchanged configuration and limits. Retiring source copies leaves later Kbuild dependent on re-extracting omitted directories from that committed pin; it does not require rebuilding for the queued verification handoff.

State: **retired**. After the inventory push, immediate inventory/inactivity checks pass; 33,173 files and 382,808,064 allocated bytes retire. Consumed asset hashes match before and after, and only empty directories are removed. Outcome: `retirement.json.gz`; disk measured 84.74%. The required immediate file/link metadata, inactivity and consumed-asset readbacks must match before captured files are unlinked. Only empty directories are removed, protecting newly created files. No compiler/KVM call or new verifier verdict is claimed.
