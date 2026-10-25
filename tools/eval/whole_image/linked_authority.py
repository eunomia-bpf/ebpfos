"""Declare source writes after linking, scoped to the actual loaded object."""
import gzip


def emit(runner, build, source, work, logs):
    """Analyze the IR passed to llc; never merge helper names across objects."""
    tool = build/'field-tool'
    if not tool.is_file():
        return
    fields, scalar, sites = [work/name for name in
                             ('linked-fields.tsv', 'linked-scalar.tsv', 'linked-sites.tsv')]
    rc, text = runner.cached_command('link/field-authority', [
        tool, '--input', source, '--btf', runner.image_btf(),
        '--table', scalar, '--report', sites, '--load-table', fields],
        logs/'field-authority.gz', {'unit': source, 'btf': runner.image_btf()},
        {'fields': fields, 'scalar': scalar, 'sites': sites}, timeout=600)
    if rc:
        raise RuntimeError('linked write authority: '+text[-2000:])
    runner.packed(logs/'field-authority.tsv.gz', fields.read_bytes())


def table(raw, index):
    """Prepared effects remain necessary when lowering erases their source."""
    base = raw/'field-authority.tsv.gz'
    data = gzip.decompress(base.read_bytes()) if base.is_file() else b''
    local = raw/'link'/str(index)/'field-authority.tsv.gz'
    if local.is_file():
        extra = gzip.decompress(local.read_bytes())
        header, separator, body = extra.partition(b'\n')
        if header != b'function\tbtf_id\toffset\tsize' or not separator:
            raise ValueError('invalid linked field-authority table')
        data = (data + (b'\n' if not data.endswith(b'\n') else b'') + body
                if data else extra)
    return data
