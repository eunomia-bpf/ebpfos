# A word byte-swap rotate changes live carry

The [word byte-swap prototype](../../experiments/proto/word-byte-swap-carry/README.md)
compares MOVBE memory→AX, MOV/ROR AX,8 and MOV/XCHG AL,AH in a real
four-vCPU KVM Linux guest. All 96 three-control comparisons have equal
complete register values, but rotate changes CF in 16 of 32 mapped cases.
Actual following ADC receivers differ by one in those same cases. Exchange
matches native flags and consumers. Every failed load skips conversion;
all 192 fault paths retain the original full register and flags.

A 16-bit swap is not a defined BSWAP operation. Its
[primary reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=214)
suggests byte exchange. A word rotate produces the same integer, but
[changes carry](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf#page=535)
and leaves OF undefined for count eight. The prototype records 16 OF
changes without asserting any value for that undefined flag. A compiler
must preserve live source flags when replacing an instruction; a matching
integer and matching fault status are insufficient. AL/AH exchange was
measured in RAX only and requires a suitable legacy byte-register pair.
It is a register exchange, not an atomic memory operation.

The [293-row CSV](../../experiments/proto/word-byte-swap-carry/measurements.csv)
extracts `results/px3-word-byte-swap-carry-20261010-01/`, including its boot
clock-watchdog notice. Compressed raw is retained. All independently checked
values, defined flags, consumers, fault records, page contents and contexts
pass across 288 calls / 144 hard timers. This is native AMD execution;
no BPF compilation/admission, compiled replacement or other processor was
measured. Timing outlier causes remain untraced.
