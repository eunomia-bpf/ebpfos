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
        self.legacy = {}

        def binary(path):
            path = Path(path)
            identity = self.cache.file(path)
            self.dependencies[path] = identity
            return identity

        self.driver = binary(build/'driver')
        self.linker = binary(build/'linker')
        self.btf = binary(runner.CANONICAL/'vmlinux.btf')
        # The load caller reads this image's contract capability, even on
        # the standalone unit route that does not rerun lowering.
        driver_btf = runner.environment().get('EBPFOS_TYPE_BTF')
        self.driver_btf = binary(driver_btf) if driver_btf else None
        self.codegen = binary(runner.codegen_binary(build) if hasattr(runner, 'codegen_binary')
                              else shutil.which('llc-18'))
        self.authority = (dict(tool=binary(build/'field-tool'),
                               btf=binary(runner.image_btf()), stage='llc input')
                          if getattr(runner, 'KERNEL_BUILD', None) and (build/'field-tool').is_file() else None)

    def unchanged(self):
        return all(self.cache.file(path) == identity
                   for path, identity in self.dependencies.items())

    def context(self, standalone):
        # Direct preparation consumes an already lowered unit, source BTF,
        # driver and llc. Guest bindings are in those unit bytes; descriptor
        # lowering belongs to the image route, image/library to verdict keys.
        if standalone:
            return {name:self.cache.context[name] for name in ('llvm',)
                    if name in self.cache.context}
        return {name:value for name,value in self.cache.context.items()
                if name not in ('image', 'libbpf')}

    def recipe_key(self, recipe):
        identity = key(recipe)
        if recipe['route'] == 'image' and recipe['context'] != self.cache.context:
            self.legacy[identity] = key(dict(recipe, context=self.cache.context))
        return identity

    def receipt(self, identity):
        saved = self.cache.read(identity)
        legacy = self.legacy.get(identity)
        if saved is None and legacy:
            return self.cache.read(legacy), legacy
        return saved, None

    def migrate(self, identity, saved, legacy):
        if legacy:
            record, logs = saved
            self.cache.put(identity, record, logs)
            self.cache.count('preparation_recipe_migration', True)

    def identity(self, input_hash, function, members, standalone):
        return self.recipe_key(dict(kind='load-preparation', input=input_hash, entry=function,
                        driver=self.driver, source_btf=self.btf, driver_btf=self.driver_btf,
                        linked_authority=self.authority,
                        context=self.context(standalone),
                        route='unit' if standalone else 'image',
                        members=None if standalone else sorted(members),
                        linker=None if standalone else self.linker,
                        pipeline=self.codegen if standalone else self.lowering.prefixes[-1]))

    def restore(self, identity, index, result):
        if not self.unchanged():
            self.cache.count('preparation_result', False)
            return False
        saved, legacy = self.receipt(identity)
        if saved:
            record, logs = saved
            try:
                obj = self.cache.read_packed_blob(record['outputs']['object'])
            except (InvalidBlob, FileNotFoundError):
                self.cache.count('preparation_result_invalid', False)
            else:
                target = result/'load-objects'/f'{index}.o.gz'
                # Keep the validated compressed ELF after node-cache eviction,
                # replacing any previous symlink rather than writing through it.
                self.cache.atomic(target, lambda temporary: temporary.write_bytes(obj))
                for name, data in logs.items():
                    target = result/'link'/str(index)/name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                self.migrate(identity, saved, legacy)
                self.cache.count('preparation_result', True)
                return True
        self.cache.count('preparation_result', False)
        return False

    def failure_identities(self, input_hash, function, members, standalone):
        """A terminal stop depends only on the tools reached before it."""
        recipe = dict(kind='load-preparation-failure', input=input_hash,
                      entry=function, source_btf=self.btf, context=self.context(standalone),
                      route='unit' if standalone else 'image',
                      members=None if standalone else sorted(members))
        reached = dict(recipe)
        identities = {}
        if not standalone:
            reached['linker'] = self.linker
            identities['source'] = self.recipe_key(dict(reached, terminal='source'))
        reached['driver'] = self.driver
        reached['driver_btf'] = self.driver_btf
        identities['driver'] = self.recipe_key(dict(reached, terminal='driver'))
        if standalone:
            identities['codegen'] = self.recipe_key(dict(reached, terminal='codegen', pipeline=self.codegen))
        else:
            names = [stage for stage, _, _ in self.lowering.stages] + ['codegen']
            identities.update((stage, self.recipe_key(dict(reached, terminal=stage, pipeline=prefix)))
                              for stage, prefix in zip(names, self.lowering.prefixes))
        return identities

    def restore_failure(self, identities, index, result, row):
        if self.unchanged():
            for terminal, identity in reversed(list(identities.items())):
                saved, legacy = self.receipt(identity)
                if saved is None:
                    continue
                record, logs = saved
                for name, data in logs.items():
                    target = result/'link'/str(index)/name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                # Preserve the validated legacy receipt even when replay raises
                # a pipeline error. A later context must find the migrated key.
                self.migrate(identity, saved, legacy)
                self.cache.count('preparation_failure', True)
                from runtime.link.pipeline import cached_failure
                cached_failure(result/'link'/str(index), terminal, logs[terminal+'.gz'])
                row.update(record['failure'], preparation_cached=True,
                           preparation_cache_key=identity)
                return True
        self.cache.count('preparation_failure', False)
        return False

    def save_failure(self, identities, terminal, row, logs):
        names = list(identities)
        if terminal not in identities or not self.unchanged():
            return False
        reached = names[:names.index(terminal)+1]
        if any(stage+'.gz' not in logs for stage in reached):
            return False
        exits = [json.loads(gzip.decompress(logs[stage+'.gz']).split(b'\n', 1)[0])['rc']
                 for stage in reached]
        if any(exits[:-1]) or exits[-1] in {0, -9, 124}:
            return False
        failure = {field: row[field] for field in
                   ('verification', 'verifier_class', 'verifier_message')}
        if failure['verification'] != 'link_failure':
            return False
        self.cache.put(identities[terminal], dict(kind='load-preparation-failure',
                       failure=failure, origin=str(self.cache.run)), logs)
        return True

    def save(self, identity, obj, logs):
        # This record is a complete successful preparation. Deterministic
        # failures use reached-prefix records; host resource failures retry.
        if not logs or not self.unchanged():
            return False
        # Native source graphs are retained JSON data, not command receipts.
        # Keep them in the payload, but inspect exits only in command logs.
        command_logs = [raw for name, raw in logs.items() if not name.endswith(('.json.gz', '.tsv.gz'))]
        if not command_logs or any(json.loads(gzip.decompress(raw).split(b'\n', 1)[0])['rc']
                                  for raw in command_logs):
            return False
        self.cache.put(identity, dict(kind='load-preparation',
                                     outputs={'object': self.cache.blob(obj)},
                                     origin=str(self.cache.run)), logs)
        return True
