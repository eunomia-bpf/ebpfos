"""Compress closed compiler diagnostics without losing their original bytes."""
import gzip
import shutil


def compress_completed_logs(out, identifier=None):
    """With an identifier, touch only that completed function's log files."""
    paths = (out.glob('*.log') if identifier is None else
             [out / (identifier + '.log'), *out.glob(identifier + '-*.log')])
    for path in paths:
        if not path.exists() or path.stat().st_size < 1024 * 1024:
            continue
        compressed = path.with_suffix('.log.gz')
        temporary = compressed.with_suffix('.gz.tmp')
        try:
            with path.open('rb') as source, gzip.open(temporary, 'wb', compresslevel=1) as target:
                shutil.copyfileobj(source, target)
            temporary.replace(compressed)
        except OSError:
            temporary.unlink(missing_ok=True)
            raise
        path.unlink()
