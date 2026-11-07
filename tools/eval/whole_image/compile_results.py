"""Reuse terminal offline compilation outcomes without restoring every stage."""
import gzip
import json
from pathlib import Path
import shutil

from cache import InvalidBlob, transient_failure, key


class CompileResults:
    def __init__(self, runner, build, *, identify=None, checkpoint='memory-lowering'):
        self.runner, self.cache = runner, runner.CACHE
        self.stages = runner.stages(build, None, None)
        self.dependencies = {}
        self.identify = identify or self.cache.file

        def binary(path):
            path = Path(path)
            identity = self.identify(path)
            self.dependencies[path] = identity
            return path.name, identity

        def settings(passes, binaries):
            environment = (runner.lowering_environment(build, passes)
                           if passes is not None and hasattr(runner, 'lowering_environment') else runner.environment())
            if hasattr(self.cache, 'stage_environment'):
                environment = self.cache.stage_environment(environment, binaries)
            return {name: binary(value)[1] if Path(value).is_file() else value
                    for name, value in environment.items()
                    if name.startswith(('EBPFOS_', 'P_X86_'))}
        opt = binary(shutil.which('opt-18'))
        pipeline = [dict(stage=stage, binary=opt,
                         plugins=[binary(build/(name+'.so')) for name in plugins],
                         passes=passes, environment=settings(passes, [build/(name+'.so') for name in plugins]))
                    for stage, plugins, passes in self.stages]
        # A terminal result owns both the ELF and its retained IR. Earlier
        # receipts saved types.bc even when later passes changed the program,
        # dropping checked loop edges during standalone load preparation.
        pipeline.append(dict(stage='codegen', binary=binary(runner.codegen_binary(build) if hasattr(runner, 'codegen_binary')
                                           else shutil.which('llc-18')),
                             retained_ir_stage=self.stages[-1][0],
                             argv=getattr(runner,'codegen_flags',lambda:['-mtriple=bpf','-mcpu=v3','-filetype=obj'])()))
        if hasattr(self.cache, 'stage_environment'):
            pipeline[-1]['environment'] = settings(None, [
                runner.codegen_binary(build) if hasattr(runner, 'codegen_binary') else shutil.which('llc-18')])
        # Lowering consumes the actual IR, plugins, BTF/settings and LLVM.
        # The verifier image and loader's static archive enter the load key;
        # they are not read by opt/llc and cannot change this saved output.
        context = {name:value for name, value in self.cache.context.items()
                   if name not in ('image', 'libbpf')}
        legacy_context = context if getattr(self.cache, 'native', None) is not None else self.cache.context
        self.legacy_prefixes = [key(dict(pipeline=pipeline[:n], context=legacy_context))
                                for n in range(1, len(pipeline)+1)]
        self.unit_types = set()
        if getattr(self.cache, 'native', None) is not None:
            for entry in pipeline:
                if 'EBPFOS_TYPE_BTF' in entry.get('environment', {}):
                    entry['environment']['EBPFOS_TYPE_BTF'] = '$UNIT_BTF'
            self.unit_types = {n for n in range(len(pipeline)) if any(
                '$UNIT_BTF' == entry.get('environment', {}).get('EBPFOS_TYPE_BTF')
                for entry in pipeline[:n+1])}
        self.prefixes = [key(dict(pipeline=pipeline[:n], context=context))
                         for n in range(1, len(pipeline)+1)]
        self.type_prefixes = {self.prefixes[n] for n in self.unit_types}
        self.checkpoint = next((n for n, (stage, _, _) in enumerate(self.stages)
                                if stage == checkpoint), None)

    def stable(self):
        return all(self.identify(path) == identity
                   for path, identity in self.dependencies.items())

    def prefix_identity(self, input_hash):
        return self.identity(input_hash, self.prefixes[self.checkpoint], kind='function-lowering-prefix')

    def capture_prefix(self, input_hash, logdir):
        """Save the actual successful prefix before deferred outputs are released."""
        def completed(stage, output):
            if self.checkpoint is None or stage != self.stages[self.checkpoint][0]:
                return
            if not self.stable():
                return
            logs = {name+'.gz': (logdir/(name+'.gz')).read_bytes()
                    for name, _, _ in self.stages[:self.checkpoint+1]}
            if any(json.loads(gzip.decompress(data).split(b'\n', 1)[0])['rc']
                   for data in logs.values()):
                return
            graph = logdir/'native-source-graph.json.gz'
            if graph.is_file():
                logs[graph.name] = graph.read_bytes()
            saved = self.cache.put(self.prefix_identity(input_hash),
                           dict(kind='function-lowering-prefix',
                                outputs=dict(unit=self.cache.file(output)),
                                origin=str(self.cache.run)), logs)
            if saved:
                self.cache.count('function_prefix_saved', False)
        return completed

    def resume(self, input_hash, work, logdir):
        if self.checkpoint is None or not self.stable():
            return None
        identity = self.prefix_identity(input_hash)
        saved = self.cache.read(identity)
        legacy = key(dict(kind='function-lowering-prefix', input=input_hash,
                          pipeline=self.legacy_prefixes[self.checkpoint]))
        if saved is None and legacy != identity:
            saved = self.cache.read(legacy)
        if saved is None:
            self.cache.count('function_prefix', False)
            return None
        record, logs = saved
        try:
            data = self.cache.read_blob(record['outputs']['unit'])
        except (InvalidBlob, FileNotFoundError):
            self.cache.count('function_prefix_invalid', False)
            return None
        if legacy != identity and self.cache.read(identity) is None:
            self.cache.put(identity, record, logs)
        for name, body in logs.items():
            target = logdir/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
        source = work/(self.stages[self.checkpoint][0]+'.bc')
        self.cache.defer(source, record['outputs']['unit'], data)
        self.cache.count('function_prefix', True)
        return source, self.stages[self.checkpoint+1:]

    def identity(self, input_hash, prefix, *, kind='function-compilation'):
        recipe = dict(kind=kind, input=input_hash, pipeline=prefix)
        if prefix in self.type_prefixes:
            recipe['native_types'] = self.cache.native_identity(input_hash)
        return key(recipe)

    def restore(self, input_hash, index, function, result, *, raw_outputs=None, logdir=None):
        if not self.stable():
            self.cache.count('function_result', False)
            return None
        # A failure uses only the passes reached before it. Changes to later
        # passes cannot change that recorded failure; earlier changes miss.
        for prefix, legacy_prefix in reversed(list(zip(self.prefixes, self.legacy_prefixes))):
            identity = self.identity(input_hash, prefix)
            saved = self.cache.read(identity)
            legacy = key(dict(kind='function-compilation', input=input_hash, pipeline=legacy_prefix))
            migrated = saved is None and legacy != identity
            if migrated:
                saved = self.cache.read(legacy)
            if saved is None:
                continue
            record, logs = saved
            if not record['row']['compiled']:
                terminal = record['row']['compiler_stage']
                status = json.loads(gzip.decompress(logs[terminal+'.gz']).split(b'\n', 1)[0])['rc']
                if transient_failure(status, gzip.decompress(logs[terminal+'.gz']).decode(errors='replace')):
                    continue  # Retry cancellation receipts written by older producers.
            try:
                outputs = {label: self.cache.read_packed_blob(value)
                           for label, value in record['outputs'].items()}
            except (InvalidBlob, FileNotFoundError):
                self.cache.count('function_result_invalid', False)
                continue
            if migrated:
                self.cache.put(identity, record, logs)
            row = dict(record['row'], id=index, function=function,
                       compilation_cached=True, compilation_cache_key=identity,
                       compilation_cache_origin=record['origin'])
            for name, data in logs.items():
                target = (logdir or result/'compile'/str(index))/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            for label, folder, suffix in [('object', 'objects', '.o.gz'),
                                          ('unit', 'units', '.bc.gz')]:
                if label in outputs:
                    if raw_outputs is not None:
                        target = raw_outputs[label]
                        data = gzip.decompress(outputs[label])
                        self.cache.atomic(target, lambda temporary: temporary.write_bytes(data))
                    else:
                        target = result/folder/(str(index)+suffix)
                        from tools.eval.whole_image.durable_inputs import retain_blob
                        retain_blob(self.cache, record['outputs'][label], target, outputs[label])
            self.cache.count('function_result', True)
            if not row['compiled']:
                from runtime.link.pipeline import cached_failure
                terminal = row['compiler_stage']
                cached_failure(logdir or result/'compile'/str(index), terminal, logs[terminal+'.gz'])
            return row
        self.cache.count('function_result', False)
        return None

    def save(self, row, object_bytes, unit_bytes, logs, *, from_files=False, blob_outputs=None):
        terminal = 'codegen' if row['compiled'] else row['compiler_stage']
        names = [stage for stage, _, _ in self.stages] + ['codegen']
        if terminal not in names:
            return False
        count = names.index(terminal)+1
        payload = {name+'.gz': logs[name+'.gz'] for name in names[:count]}
        try:
            exits = [json.loads(gzip.decompress(payload[name+'.gz']).split(b'\n', 1)[0])['rc']
                     for name in names[:count]]
        except (ValueError, KeyError, TypeError):
            # A retained prefix may predate command-log framing. Keep the
            # actual compiler outcome and raw logs even when no complete
            # reusable result can be published from that old receipt.
            self.cache.count('function_result_log_invalid', False)
            return False
        if any(exits[:-1]) or transient_failure(exits[-1], gzip.decompress(payload[terminal+'.gz']).decode(errors='replace')):
            return False
        if bool(exits[-1] == 0) != bool(row['compiled']):
            return False
        # Do not publish a mixed result if a binary/settings file changed
        # during compilation. The ordinary stage caches enforce this too.
        if not self.stable():
            return False
        outputs = dict(blob_outputs or {})
        store = self.cache.blob_file if from_files else self.cache.blob
        if row['compiled'] and 'object' not in outputs:
            outputs['object'] = store(object_bytes)
        if unit_bytes is not None:
            outputs['unit'] = store(unit_bytes)
        identity = self.identity(row['input_ir_hash'], self.prefixes[count-1])
        saved = self.cache.put(identity, dict(kind='function-compilation', row=row,
                                     outputs=outputs, origin=str(self.cache.run)), payload)
        if saved and terminal == 'codegen' and outputs.get('unit') and self.checkpoint == len(self.stages)-1:
            # A backend-only edit resumes the actual retained final LLVM input.
            self.cache.put(self.prefix_identity(row['input_ir_hash']),
                dict(kind='function-lowering-prefix', outputs=dict(unit=outputs['unit']),
                     origin=str(self.cache.run)),
                {name+'.gz':payload[name+'.gz'] for name, _, _ in self.stages})
        return saved
