# A text wrapper queried an absent tar-stream method

The data lane's October 10 readback of the October 1 archives used Python
3.12 `tarfile.open(..., "r|*")`, which decompresses members sequentially
without installing images, IR or BTF on disk. Wrapping `extractfile()` in
`io.TextIOWrapper` stopped complete CSV extraction with:

```text
File "/usr/lib/python3.12/tarfile.py", line 647, in seekable
    return self.fileobj.seekable()
AttributeError: '_Stream' object has no attribute 'seekable'
```

The failure occurred in report orchestration before the table was read;
it is neither an experiment failure nor evidence of an empty table.
The binary member supports sequential line iteration. Feeding decoded lines
to `csv.DictReader` avoids the wrapper's seekability query and still handles
quoted fields containing newlines. Archive members remain streamed in place.

Seeking with ordinary archive mode would also avoid this particular stream
interface, but repeated random reads of a gzip archive can decompress the
same large input several times. Sequential iteration keeps disk and read
costs bounded. The implementation is in
[results-records.py](../../scripts/results-records.py); retention and
publication rules remain in [AGENTS.md](../../AGENTS.md). LS owns the lesson
index; this finding does not add another rule.
