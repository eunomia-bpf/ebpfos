"""Apply the open native boundary to each actual unit, preserving its root."""
from contextlib import contextmanager
import csv
import gzip
import hashlib
import json
from pathlib import Path
import threading
import sys
import re


class NativeUnits:
    def __init__(self, data, support=None):
        self.data_path = Path(data)
        self.data = json.loads(gzip.decompress(self.data_path.read_bytes()))
        self.support = set()
        self.support_path = Path(support).resolve() if support else None
        if self.support_path:
            with gzip.open(self.support_path/'per-function.jsonl.gz', 'rt') as stream:
                self.support = {row['function'] for row in map(json.loads, stream)
                                if row.get('admitted') and not row.get('native_entry')}
        self.names = {}
        self.components = {}
        self.local = threading.local()
        writer = Path(__file__).resolve().parents[3]/'experiments/wk-busybox-open/scoped.py'
        self.policy_sha256 = hashlib.sha256(Path(__file__).read_bytes()+writer.read_bytes()).hexdigest()

    @contextmanager
    def unit(self, runner, build, work, index):
        if getattr(self.local, 'declaration', None):
            yield
            return
        # Reuse the scoped controller's metadata writer; compiler transformations
        # remain in the existing LLVM NativeSet pass.
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'experiments/wk-busybox-open'))
        from scoped import definition
        declaration = work/'native-set.def'
        definition(self.data, declaration, excluded=self.support | {self.names[index]} |
                   set(self.components.get(index, ())))
        self.local.declaration = declaration
        self.local.inline = runner.native_inline_ir(build)
        self.local.graph = None
        try:
            yield
        finally:
            self.local.declaration = None
            self.local.inline = None
            declaration.unlink(missing_ok=True)

    def environment(self, env):
        declaration = getattr(self.local, 'declaration', None)
        if declaration:
            env['EBPFOS_NATIVE_SET'] = str(declaration)
            if self.local.inline:
                env['EBPFOS_NATIVE_INLINE_IR'] = str(self.local.inline)
        return env

    def capture_graph(self, runner, build, work, logdir):
        index = int(logdir.name)
        def completed(stage, output):
            if stage not in ('native-boundary', 'native-reconcile'):
                return
            directory = work/'native-inventory'
            rc, text = runner.inventory_table(build, output, directory,
                                               logdir/'native-inventory.gz',
                                               'function/native-inventory')
            if rc:
                raise RuntimeError('native unit inventory: '+text[-2000:])
            with (directory/'functions-0.tsv').open() as stream:
                graph = {row['function']:row for row in csv.DictReader(stream, delimiter='\t')}
            name = self.names[index]
            if name not in graph or graph[name].get('native_entry') not in ('', '0', None):
                raise RuntimeError('native marking removed measured root: '+name)
            self.local.graph = dict(graph[name], id=str(index))
            runner.packed(logdir/'native-source-graph.json.gz',
                          json.dumps(self.local.graph, sort_keys=True).encode())
        return completed

    def update_graph(self, runner, raw, inventory, rows):
        for row in inventory:
            saved = rows[int(row['id'])].get('native_source_graph')
            if saved:
                row.update(saved)
        import io
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(inventory[0]), delimiter='\t',
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(inventory)
        runner.packed(raw/'functions.tsv.gz', stream.getvalue().encode())


def without_root(text, root):
    """Narrow an actual declaration file; retain every other line verbatim.

    This selects boundaries only. The existing C++ reader still interprets
    contracts and checks their prototypes against the execution image.
    """
    lines=text.splitlines(keepends=True)
    identifier=r'(?:"[A-Za-z_]\w*"|[A-Za-z_]\w*)'
    entry=re.compile(r'\s*NATIVE_(?:INLINE_FUNCTION|FUNCTION|STATIC_CALL)\(\s*('+identifier+r')\s*,\s*('+identifier+r')\s*[,)]')
    alias=re.compile(r'\s*NATIVE_ALIAS\(\s*('+identifier+r')\s*,\s*('+identifier+r')\s*\)')
    contract=re.compile(r'\s*NATIVE_(?:ARG|POINTEE_TAG|ENUM_MAX|COUNT_MAX)\(\s*('+identifier+r')\s*[,)]')
    def name(match,index):return match[index].strip('"')
    removed={name(m,2) for line in lines if (m:=entry.match(line)) and root in [name(m,1),name(m,2)]}
    kept=[]
    for line in lines:
        if (m:=entry.match(line)) and name(m,2) in removed:continue
        if (m:=alias.match(line)) and (name(m,1)==root or name(m,2) in removed):continue
        if (m:=contract.match(line)) and name(m,1) in removed:continue
        kept.append(line)
    return ''.join(kept)


class DeclaredUnits(NativeUnits):
    """Apply the same per-root protection without a historical census catalog."""
    def __init__(self, definition):
        self.definition=Path(definition)
        self.names={}
        self.components={}
        self.local=threading.local()

    @contextmanager
    def unit(self, runner, build, work, index):
        if getattr(self.local,'declaration',None):
            yield
            return
        declaration=work/'native-set.def'
        text=self.definition.read_text()
        for name in {self.names[index],*self.components.get(index, ())}:
            text=without_root(text,name)
        declaration.write_text(text)
        self.local.declaration=declaration
        self.local.inline=runner.native_inline_ir(build)
        self.local.graph=None
        try:
            yield
        finally:
            self.local.declaration=None
            self.local.inline=None
            declaration.unlink(missing_ok=True)
