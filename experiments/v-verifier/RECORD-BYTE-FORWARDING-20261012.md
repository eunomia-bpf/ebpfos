# Record-to-byte writer forwarding

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Follow defined byte/void writers within the caller's complete mutable scalar record; retain already-sized array requirements and existing output qualifiers | Pending WK's next containing full run; scoped `uuid_parse` / `guid_parse` gain the missing output qualifier with identical seven-instruction callers | 8,192 separate native/eBPF KVM pairs, zero differences; 4,288 distinct results; three helpers independently admit |

The actual callee graph and caller storage bounds are both checked. No new serialized pointer/write contract or kernel rule. Ten positive and 23 negative ABI controls pass; const/owned/pointer storage, oversized arrays, null guards, escapes and unavailable bodies remain excluded. Baseline/candidate BTF plugins differ only in the two included writer headers; all executable sections of both scoped original/helper units are identical.

LLVM 18.1.3, BPF v3; canonical native image `b068d04e3e74`, refreshed L1 image `1d1d9af62b94`, four CPUs/1 GiB per representative guest, unchanged one-million-instruction budget (319 processed; 80 emitted). The comparison observes the generic byte-fold result and six request words, not execution of either Linux original. WK alone measures original admission. Its last completed `210138` still rejects both helper calls; all four historical V repairs remain admitted. Nofault retains its separately recorded CPU/source/destination obligations.

Raw commands, exact compiler inputs, scoped bodies, negative controls, initial setup failures and guest logs: `results/v-record-byte-forward-20261012/raw.tar.gz`; [80-row CSV](RECORD-BYTE-FORWARDING-20261012.csv), [generic control](record-byte-forward-control.c). Initial full-pass metadata assertions fail on both baseline and candidate because read outlining changes instructions; the ABI test now isolates the call-type pass. The initial license collision, absent request driver and unencoded-name harness stop are retained separately from successful execution. No original-body load or whole-image round was launched.

Compressed raw: 26,837,314 bytes / 1,914 files; SHA-256 `dfeb5b29dcec1bf2bad840500d9577748b28af7d6b824aee1e5e87f6cabe69d7`.
