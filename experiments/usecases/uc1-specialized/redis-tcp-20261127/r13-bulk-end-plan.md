# Thirteenth version: retain the checked bulk end for indexing

R12 report1982 refuses receive's final bulk CRLF read at PC714 with an
unbounded pointer after at+=size. Send stops at PC213 with map endpoint22640;
its retained terminal has no source marker,so no source attribution is
invented. Separate ordinary controls and all raw diagnostics stay in
sites-1982. Neither I/O body has been published or executed.

Both framing routines already test size+2>n-at before advancing over a
bulk string. R13 computes end=(unsigned long long)at+(unsigned int)size,
uses the same existing capacity comparison as end+2>n,and reuses that end
for the following CRLF index. There is no extra comparison,guard site,
loop cap,Native contract or verifier setting. Sizes are already nonnegative
and at most4096 on this path;at is unsigned32,so the widened sum and its+2
cannot overflow. Under the parser's existing at<=n invariant,the old and
new comparisons are equivalent. Accepted bulk lengths and frame lengths
remain unchanged. The source representation makes the checked quantity
and the indexed quantity the same rather than requiring an inverse range
inference through unsigned subtraction.

This is shared command/reply framing code,not a function-specific exception.
Run the existing host ASan/UBSan framing diagnostic,compile through the
existing three-root producer,then take the first ordinary/item19 report.
Retain any rejection,open obligation or incomplete capture. Source reasoning
and host tests do not establish admission,execution or performance. No
publication or timed cohort is requested yet;all frozen inputs stay.
