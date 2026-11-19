"""Complete source batches across translation units, using U's shared checker.

The caller supplies the complete changed-function list and every co-running
source. This preflight neither discovers that list nor publishes any binding.

Plan: {"format":1,"functions":["f"],"members":[{"function":"f",
"old":[{"ir":"old.bc","function":"f"}],
"new":{"ir":"new.bc","function":"f"}}]}. Repeat old for resident versions;
each member may use a different translation unit and declare extensions.
"""
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
from verifier.runtime.link.compatibility import compare


class SourceBatches:
    def __init__(self, reader, out, *, shared=True, linux_primitives=True, differential=True, cache_root=None):
        self.reader, self.out = Path(reader).resolve(), Path(out).resolve()
        self.out.mkdir(parents=True, exist_ok=False)
        self.shared, self.linux_primitives, self.differential = shared, linux_primitives, differential
        self.cache_root = cache_root
        self.sources, self.captured_sources, self.commands = {}, {}, []

    def derive(self, source, base):
        path = (base / source['ir']).resolve()
        key = path, source['function']
        if key not in self.sources:
            index = len(self.sources)
            destination = self.out / ('source-'+str(index)+'.json')
            captured = self.out / ('source-'+str(index)+'.bc')
            data = path.read_bytes()
            if path.suffix == '.gz':
                data = gzip.decompress(data)
            # Capture the bytes read, even if another lane retires its inputs.
            captured.write_bytes(data)
            retained = captured.with_suffix('.bc.gz')
            retained.write_bytes(gzip.compress(data))
            self.captured_sources[key] = retained
            command = [str(self.reader), '--input', str(captured), '--function', source['function'],
                       '--output', str(destination)]
            if self.shared:
                command.append('--shared-state')
                if self.differential:command.append('--differential')
            if self.linux_primitives:
                command.append('--linux-primitives')
            try:
                run = subprocess.run(command, capture_output=True, text=True)
                self.commands.append(dict(argv=command, rc=run.returncode, stdout=run.stdout, stderr=run.stderr))
                (self.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(self.commands).encode()))
                self.sources[key] = json.loads(destination.read_text()) if not run.returncode else None
            finally:
                captured.unlink()
        return self.sources[key]

    def check(self, plan, *, base=Path('.'), label=None):
        if plan.get('format') != 1:
            raise ValueError('unsupported source batch format')
        names, members = plan['functions'], plan['members']
        if any(not isinstance(name, str) or not name for name in names) or len(set(names)) != len(names):
            raise ValueError('changed functions must be distinct nonempty names')
        indexed = {}
        for member in members:
            name = member['function']
            if name not in names or name in indexed:
                raise ValueError('unexpected or duplicate source batch member: '+name)
            indexed[name] = member
        outcomes = []
        for name in names:
            member = indexed.get(name)
            comparisons = []
            if not member or not member.get('old') or not member.get('new'):
                verdict = dict(allowed=False, reason='source_pair_unavailable', differences=[])
            else:
                candidate = self.derive(member['new'], base)
                for source in member['old']:
                    old = self.derive(source, base)
                    comparisons.append(compare(old, candidate, member.get('extensions'), cache_root=self.cache_root)
                        if old is not None and candidate is not None else
                        dict(allowed=False, reason='source_reader_failed', differences=[]))
                verdict = next((r for r in comparisons if not r['allowed']), comparisons[0])
            outcomes.append(dict(verdict, function=name, co_running=comparisons))
        allowed = bool(outcomes) and all(row['allowed'] for row in outcomes)
        receipt = dict(allowed=allowed, reason='source_batch_compatible' if allowed else 'batch_refused',
                       functions=outcomes, required_functions=names, source_members=len(indexed),
                       scope='caller-supplied complete changed-function list and co-running sources; no publication or algorithm proof')
        directory = self.out if label is None else self.out / label
        directory.mkdir(exist_ok=True)
        def retained(source):
            key = (base/source['ir']).resolve(), source['function']
            path = self.captured_sources.get(key)
            return dict(source, ir=os.path.relpath(path, directory)) if path else source
        captured_plan = dict(plan, members=[dict(member,
            old=[retained(source) for source in member.get('old', [])],
            **({'new': retained(member['new'])} if member.get('new') else {})) for member in members])
        (directory/'plan.json.gz').write_bytes(gzip.compress(json.dumps(captured_plan).encode()))
        (directory/'comparison.json').write_text(json.dumps(receipt, indent=2)+'\n')
        with (directory/'results.csv').open('w') as stream:
            fields = ['function', 'allowed', 'batch_allowed', 'reason', 'compared_versions']
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            for row in outcomes:
                writer.writerow(dict(function=row['function'], allowed=int(row['allowed']), batch_allowed=int(allowed),
                                     reason=row['reason'], compared_versions=len(row['co_running'])))
        return receipt
