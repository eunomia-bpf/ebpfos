"""Recheck the complete current ownership group with the retained U compiler pair."""
from pathlib import Path
import gzip, hashlib, importlib.util, json, os, re, subprocess, sys, zipfile

ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-current-ownership-20261014'
R = ROOT / 'results/u-current-ownership-20261014'
OLD = ROOT / '.build/u-boundary-nullability-20261014'
P = ROOT / '.build/wk-busybox-open-scope-20261014T163005Z'
IMAGE = ROOT / '.build/p-trace-bindings-bulk-20261014/image'
W = ROOT / 'results/wk-busybox-open-scope-20261014T163005Z'
C = ROOT / 'results/wk-cache'
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from verdict_protocol import btf_strings

def packed(name, data):
    (R / name).write_bytes(gzip.compress(data))

def run(label, args):
    args = list(map(str, args))
    env = {k:v for k,v in os.environ.items()
           if k not in ('EBPFOS_NATIVE_SET', 'EBPFOS_NATIVE_INLINE_IR')}
    env['EBPFOS_TYPE_BTF'] = str(IMAGE / 'vmlinux')
    result = subprocess.run(args, env=env, capture_output=True)
    packed(label + '.gz', json.dumps(dict(argv=args, rc=result.returncode)).encode()
           + b'\n' + result.stdout + result.stderr)
    result.check_returncode()
    return result.stdout

def restore():
    rows = [json.loads(line) for line in gzip.open(W / 'per-function.jsonl.gz', 'rt')]
    rows = [row for row in rows if row.get('owner') == 'U'
            and row.get('normalized_cause', '').startswith('ownership:')]
    assert len(rows) == 19
    selected = {str(row['id']):row for row in rows}
    recipes = {}
    manifest = json.load(gzip.open(C / 'manifests' / (W.name + '.json.gz'), 'rt'))
    for key in manifest['records']:
        with zipfile.ZipFile(C / 'records' / key[:2] / (key + '.zip')) as archive:
            recipe = json.loads(archive.read('record.json')).get('recipe', {})
            if recipe.get('kind') != 'lower/types':
                continue
            command = json.loads(gzip.decompress(archive.read('log.gz')).split(b'\n', 1)[0])
            match = re.search(r'/(loads|source-units)/(\d+)/types.bc$', command['argv'][-1])
            if not match or match[2] not in selected:
                continue
            ident = match[2]
            if ident in recipes and match[1] != 'loads':
                continue
            folder = B / ident
            folder.mkdir(exist_ok=True)
            blob = recipe['inputs']['unit']
            data = gzip.decompress((C / 'blobs' / blob[:2] / (blob + '.gz')).read_bytes())
            assert hashlib.sha256(data).hexdigest() == blob
            (folder / 'before-prefix.bc').write_bytes(data)
            recipes[ident] = dict(record=key, input=blob, argv=command['argv'])
    assert set(recipes) == set(selected)
    (B / 'rows.json').write_text(json.dumps(rows))
    packed('selection.json.gz', json.dumps(rows).encode())
    packed('prefixes.json.gz', json.dumps(recipes).encode())

def prepare():
    rows = json.loads((B / 'rows.json').read_text())
    recipes = json.load(gzip.open(R / 'prefixes.json.gz', 'rt'))
    if not all((B / str(row['id']) / 'after-prefix.bc').is_file() for row in rows):
        run('source-contracts', [OLD / 'source-contracts',
            '/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc', B / 'rows.json', B])
    records = []
    header = b'function\tbtf_id\toffset\tsize\n'
    for row in rows:
        ident = str(row['id'])
        folder = B / ident
        for arm, plugin in [('before', OLD / 'before.so'), ('after', OLD / 'types.so')]:
            args = list(recipes[ident]['argv'])
            args = [arg.replace(str(P / 'types.so'), str(plugin)) for arg in args]
            assert str(plugin) in ' '.join(args)
            args[-3] = str(folder / (arm + '-prefix.bc'))
            args[-1] = str(folder / (arm + '.bc'))
            run(ident + '-' + arm + '-types', args)
            run(ident + '-' + arm + '-strip', [OLD / 'strip',
                folder / (arm + '.bc'), folder / (arm + '-source.bc')])
            run(ident + '-' + arm + '-driver', [
                ROOT / '.build/v-typed-entry-group-20261014/driver',
                '--input', folder / (arm + '-source.bc'), '--entry', row['function'],
                '--btf', IMAGE / 'vmlinux', '--out', folder / (arm + '-driver.bc')])
            run(ident + '-' + arm + '-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                '-filetype=obj', folder / (arm + '-driver.bc'), '-o', folder / (arm + '.o')])
            run(ident + '-' + arm + '-fields', [P / 'field-tool', '--input',
                folder / (arm + '-driver.bc'), '--btf', IMAGE / 'vmlinux',
                '--table', folder / (arm + '.scalar'), '--load-table',
                folder / (arm + '.source.fields'), '--report', folder / (arm + '.sites')])
            names = btf_strings((folder / (arm + '.o')).read_bytes())
            fields = {line for line in (folder / (arm + '.source.fields')).read_bytes().splitlines()
                      if line and line != header.strip() and (line.split()[0] in names
                      or b'__wk_btf_' + line.split()[0].hex().encode() in names)}
            (folder / (arm + '.fields')).write_bytes(header + b''.join(line + b'\n' for line in sorted(fields)))
            records.append(dict(id=row['id'], function=row['function'], arm=arm,
                sha256=hashlib.sha256((folder / (arm + '.o')).read_bytes()).hexdigest()))
        assert (folder / 'before.fields').read_bytes() == (folder / 'after.fields').read_bytes()
        run(ident + '-paired-body', ['llvm-diff-18',
            folder / 'before.bc', folder / 'after.bc', row['function']])
        print(row['function'], records[-2]['sha256'] != records[-1]['sha256'], flush=True)
    packed('objects.json.gz', json.dumps(records).encode())

def scope():
    spec = importlib.util.spec_from_file_location('guest', ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
    guest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guest)
    guest.BUILD = B / 'guests'
    guest.RAW = R
    original = guest.GuestProcess
    def process(argv, *args, **kwargs):
        argv[argv.index('-m') + 1] = '4096'
        return original(argv, *args, **kwargs)
    guest.GuestProcess = process
    records = json.load(gzip.open(R / 'objects.json.gz', 'rt'))
    assert len(records) == 38
    files = [(P / 'loader', 'loader')]
    commands = ['/bin/busybox mkdir -p /sys', '/bin/busybox mount -t sysfs sysfs /sys']
    for row in records:
        folder = B / str(row['id'])
        label = str(row['id']) + '-' + row['arm']
        files += [(folder / (row['arm'] + '.o'), label + '.o'),
                  (folder / (row['arm'] + '.fields'), label + '.fields')]
        commands.append('/loader /' + label + '.o /output/' + label + ' /' + label
                        + '.fields > /output/' + label + '.load.log 2>&1')
    outputs = guest.guest('scope', IMAGE / 'arch/x86/boot/bzImage', '\n'.join(commands), files)
    for name, data in outputs.items():
        packed('scope-' + name + '.gz', data)
    print('receipts', len(outputs), flush=True)

if __name__ == '__main__':
    B.mkdir(exist_ok=True)
    R.mkdir(exist_ok=True)
    {'restore':restore, 'prepare':prepare, 'scope':scope}[sys.argv[1]]()
