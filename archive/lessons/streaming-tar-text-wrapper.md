# A text wrapper queried an absent tar-stream method

Reading archived evidence in place needs an adapter compatible with sequential streams. A text wrapper can assume seekability that the underlying tar stream does not provide, stopping extraction before the data is examined.

## What happened

On 2026-10-10 [f691ca77](https://github.com/eunomia-bpf/ebpfos/commit/f691ca77) recorded this report-orchestration failure and correction.

The data workstream's October 10 readback of the October 1 archives used Python
3.12 `tarfile.open(..., "r|*")`, which decompresses members sequentially
without installing images, IR or BTF on disk. Wrapping `extractfile()` in
`io.TextIOWrapper` stopped complete CSV extraction with:

```text
File "/usr/lib/python3.12/tarfile.py", line 647, in seekable
    return self.fileobj.seekable()
AttributeError: '_Stream' object has no attribute 'seekable'
```

The [static-field correction record](../history/data/m2-static-field-correction-20261007.tar.gz.md) hit the same pre-read exception during retained-data review. Decoded-line iteration recovered its named outcome and assembly-edge categories; its extract records the adapter failure separately from historical experiment outcomes.

## Root cause

The failure occurred in report orchestration before the table was read;
it is neither an experiment failure nor evidence of an empty table.
The binary member supports sequential line iteration. Feeding decoded lines
to `csv.DictReader` avoids the wrapper's seekability query and still handles
quoted fields containing newlines. Archive members remain streamed in place.

## Options and trade-offs

Seeking with ordinary archive mode would also avoid this particular stream
interface, but repeated random reads of a gzip archive can decompress the
same large input several times. Sequential iteration keeps disk and read
costs bounded. Installing extracted archives would add disk cost and risk duplicating canonical inputs without helping this reporting task. Decoding each binary line adds a small adapter and preserves CSV records, including quoted multiline fields, without needing random access. These are orchestration choices: Linux source semantics, stock admission and product runtime performance are unchanged. In-place review supports [Design Measurement](../../docs/design.md), rather than extending old runs' execution scope.

## Decision and rule location

The implementation is in
[results-records.py](../../scripts/results-records.py); retention and
publication rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). LS owns the lesson
index; this finding does not add another rule.

## Notice it early

Exercise a real sequential `extractfile()` member through the proposed text/CSV adapter before starting a large archive review. Include a quoted multiline field, and report a pre-read exception separately from an empty or failed experiment. The recorded Python 3.12 traceback identifies this interface mismatch.

## Related lessons

[Derived compression formats](derived-unit-compression-format.md), [bounded log extracts](bounded-log-previews.md), [archive relocation](retained-archive-layout.md#archive-relocation), [guest output attribution](interleaved-serial-records.md).
