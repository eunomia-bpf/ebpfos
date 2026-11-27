# Fourteenth version: use the parser's existing scalar width for bulk ends

Question: does keeping the already checked bulk-end expression in the same
32-bit width as the parser cursors permit a complete ordinary/item19 report?
R13 report1987 ended with an incomplete guest and no exported normal logs.
That observation establishes neither a particular verifier rejection nor
that its widened arithmetic caused the incomplete run. Its six outcomes
remain open and its requests are not repeated.

Both command and reply framing now compute unsigned-int end=at+size and
reuse the same end+2>n comparison and CRLF indexing. No comparison or guard
site is added. All component callers already pass at most RC_FRAME bytes:
the receive peek uses min(len,RC_FRAME);the input/output stream append checks
bound their used length;rc_fill bounds its reply by the smaller scratch
array. After rc_number succeeds,at<=n;size is nonnegative and at most
RC_FRAME. Consequently at+size<=8192 and end+2<=8194 on these source paths.
The narrowing changes no reachable result or frame length. These are
internal source invariants,not a new Native return contract or permission.

The existing host framing diagnostic also exercises a complete4096-byte
command and reply and each one's final-byte truncation. Compile and run it
with ASan/UBSan,then use the existing three-root producer and take this
source proposal's first ordinary/item19 report. Preserve failures and open
obligations;host tests do not establish kernel admission or execution.

Route review after nearly four hours: storage and original-field problems
have moved to scalar framing obligations without executable I/O admission.
A pointer/end rewrite is not a supported shortcut in the frozen verifier:
check_cond_jmp_op rejects non-packet pointer comparisons. This proposal tests
one shared scalar representation;it does not change that verifier,the
compiler,Native image,budgets,benchmark or publication conditions. No Redis
timing or publication is requested before the actual admission results.
