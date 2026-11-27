# R20: indexed callbacks complete their own byte reads

Report2041 gives two exact body failures after callback symbol/static-linkage
repairs:send rejects unbounded memory at post-number-helper CRLF reads
(protocol.h80,763instructions);receive reports infinite loop at the compaction
callback's mutable context counter(state.h145,4816instructions). Raw retained.

Use the supplied helper index plus a fixed starting position in every scan
and compaction callback. Context cursor fields become outputs,not the source
of iteration progress;compaction no longer mutates a context counter. The real
first iteration still directly retains each private noinline callback,with
helper index0 starting at the following position. No dummy work or upper-bound
change is introduced. Numeric value accumulation remains sequential.

Move the existing numeric/simple-line CRLF guards and reads into their scan
callbacks. They produce the same incomplete/invalid/success status and final
cursor;outer functions only read the result and do no buffer access after the
helper. Keep the original initial digit validation,overflow decision ordering,
CRLF length-before-character decision and command/reply framing. One callback
may consume final CRLF together,which cannot require more callbacks than the
old byte scan. Keep total allowance n,or positive used-consumed for compaction.
Buffer contents remain protected by the unchanged component mutex. There is
no new grammar,cap,guard,contract,grant,helper or truncation.

Run existing host ASan/UBSan framing diagnostic and existing three-root
single-component producer,then first four-I/O ordinary/item19 report. Host
cases cover framing,not compaction/kernel helper execution or application
lifetime. Private retention is preserved. Close's existing verified2755/
siteopen60 is not rerun. Keep all failures. Frozen kernel/image/Native,
compiler/verifier/JIT,6144MiB/4CPU/4workers/60CPU/log7/12GiB hostAS,benchmark
and five-pair median rule stay unchanged. No publication or timing inferred.
