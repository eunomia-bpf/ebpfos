"""Reuse finished offline load preparation without restoring intermediate IR."""
import gzip
import json
from pathlib import Path
import shutil

from cache import InvalidBlob, key
from compile_results import CompileResults


class PreparationResults:
    def __init__(self, runner, build):
        self.runner, self.cache = runner, runner.CACHE
        self.lowering = CompileResults(runner, build)
        self.dependencies = dict(self.lowering.dependencies)

        def binary(path):
            path = Path(path)
            identity = self.cache.file(path)
            self.dependencies[path] = identity
            return identity

        self.driver = binary(build/'driver')
        self.linker = binary(build/'linker')
        self.btf = binary(runner.CANONICAL/'vmlinux.btf')
        self.codegen = binary(shutil.which('llc-18'))

    def unchanged(self):
        return all(self.cache.file(path) == identity
                   for path, identity in self.dependencies.items())

    def identity(self, input_hash, function, members, standalone):
        return key(dict(kind='load-preparation', input=input_hash, entry=function,
                        driver=self.driver, source_btf=self.btf,
                        context=self.cache.context,
                        route='unit' if standalone else 'image',
                        members=None if standalone else sorted(members),
                        linker=None if standalone else self.linker,
                        pipeline=self.codegen if standalone else self.lowering.prefixes[-1]))

    def restore(self, identity, index, result):
        if not self.unchanged():
            self.cache.count('preparation_result', False)
            return False
        saved = self.cache.read(identity)
        if saved:
            record, logs = saved
            try:
                obj = self.cache.read_packed_blob(record['outputs']['object'])
            except (InvalidBlob, FileNotFoundError):
                self.cache.count('preparation_result_invalid', False)
            else:
                target = result/'load-objects'/f'{index}.o.gz'
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(obj)
                for name, data in logs.items():
                    target = result/'link'/str(index)/name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                self.cache.count('preparation_result', True)
                return True
        self.cache.count('preparation_result', False)
        return False

    def save(self, identity, obj, logs):
        # Only a fully completed preparation is terminal. Compiler failures
        # and host resource failures retain their ordinary stage-cache route.
        if not logs or not self.unchanged():
            return False
        if any(json.loads(gzip.decompress(raw).split(b'\n', 1)[0])['rc']
               for raw in logs.values()):
            return False
        self.cache.put(identity, dict(kind='load-preparation',
                                     outputs={'object': self.cache.blob(obj)},
                                     origin=str(self.cache.run)), logs)
        return True
