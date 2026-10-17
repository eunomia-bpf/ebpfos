"""Resume the actual saved compiler recipe, rather than today's pass wiring."""
import gzip
import json
from pathlib import Path
import shutil
from datetime import datetime, timezone


def codegen_flags(cpu="v4"):
    """Standard ISA supported by the L1 x86 JIT; callers freeze the choice."""
    return ["-mtriple=bpf", "-mcpu="+cpu, "-filetype=obj"]


def optimizer_stages():
    # These are the existing transformations, in order. Keep the actual O2
    # extension-point plugins: returns at pipeline start; memory and cttz at
    # optimizer-last. Later refinements have no O2 callbacks.
    return [
        # Fold source immutable data while its actual initializer is still
        # present. Native storage binding deliberately discards that witness;
        # the late table pass cannot reconstruct it from an external symbol.
        ('constant-data', ['tables'], 'ebpfos-constant-table-loads,verify'),
        # Assembly still needs source initializers for GS/current-task facts.
        # Afterwards, bind every live Linux allocation before O2 can turn
        # source storage into a private program copy. Typed images refuse an
        # unbound allocation; legacy image recipes remain unchanged.
        ('kernel-globals', ['kernel-globals'], 'ebpfos-native-kernel-globals,verify'),
        ('optimize', ['memory', 'bounds', 'cttz', 'returns', 'offsets', 'loop-counts'],
         'function(ebpfos-scalar-pair-progress),ebpfos-source-return-types,ebpfos-memory-loops,function(ebpfos-coupled-bounds,ebpfos-constant-pointer-offsets),ebpfos-lower-cttz,default<O2>'),
        ('stack-records', ['stack-records'], 'function(ebpfos-stack-record-choices),verify'),
        ('memory-lowering', ['assembly'], 'p-x86-memory-lower'),
        # Infer checked object requirements before read outlining and loop
        # captures hide the source accesses establishing those requirements.
        ('object-arguments', ['types'], 'ebpfos-btf-native-object-arguments,verify'),
        # Preserve closed loaded-pointer read slices before callback capture
        # hides their source field descriptions. Incoming memory contracts stay.
        ('read-chains', ['types'], 'ebpfos-btf-read-chains,verify'),
        # Close source read-address ABIs before callback contexts hide their
        # graphs. The final packet pass still handles newly generated helpers.
        ('refine', ['induction', 'loop-counts', 'scaled', 'rounded', 'identities', 'roundtrips', 'tables', 'scalar-switches', 'arg-packets'],
         'function(ebpfos-pointer-identities,ebpfos-pointer-induction,ebpfos-guarded-integer-roundtrips,ebpfos-scaled-nonzero-guards,ebpfos-exact-loop-counts,ebpfos-finite-effect-loops),ebpfos-rounded-indices,ebpfos-constant-table-loads,function(ebpfos-constant-scalar-switches),ebpfos-finite-loop-call-bounds,ebpfos-scalar-shift-counts,ebpfos-source-loop-iterators,ebpfos-scalar-arg-packets,ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify'),
    ]


def command_recipe(argv):
    plugins = [Path(arg.split('=',1)[1]).stem for arg in argv
               if arg.startswith('-load-pass-plugin=')]
    passes = [arg.split('=',1)[1] for arg in argv if arg.startswith('-passes=')]
    return plugins, passes[0] if len(passes) == 1 else None


def recorded_stages(run, identity):
    if 'lowering_stages' in identity:
        return identity['lowering_stages']
    # Older runs kept every real compiler command with its stage diagnostic.
    for path in sorted((run/'rows').glob('*.json.gz')):
        with gzip.open(path,'rt') as stream: row = json.load(stream)
        if not row['compiled']: continue
        result = []
        for stage in ['idioms','assembly','optimize','types']:
            with gzip.open(run/'compile'/str(row['id'])/(stage+'.gz'),'rt') as stream:
                command = json.loads(stream.readline())
            plugins, passes = command_recipe(command['argv'])
            if command['rc'] or passes is None:
                raise ValueError(f'{run}: cannot recover completed compiler stage {stage}')
            result.append([stage,plugins,passes])
        return result
    raise ValueError(f'{run}: no completed unit from which to recover compiler stages')


def discard_changed_preparations(run, stages):
    """Keep raw evidence and retry loads prepared with a different pass list."""
    expected = {stage:(plugins,passes) for stage,plugins,passes in stages}
    affected = set()
    for stage, recipe in expected.items():
        for path in (run/'link').glob('*/'+stage+'.gz'):
            try:
                with gzip.open(path,'rt') as stream: command = json.loads(stream.readline())
            except (OSError,EOFError,ValueError): continue
            if command_recipe(command['argv']) != recipe:
                affected.add(path.parent.name)
    if not affected: return []
    partial = run/('interrupted-load-preparation-'+datetime.now(timezone.utc).strftime('%H%M%S%f'))
    (partial/'link').mkdir(parents=True)
    (partial/'load-objects').mkdir()
    for index in sorted(affected):
        shutil.move(str(run/'link'/index),str(partial/'link'/index))
        obj = run/'load-objects'/(index+'.o.gz')
        if obj.exists(): shutil.move(str(obj),str(partial/'load-objects'/obj.name))
    with gzip.open(partial/'recipe-recovery.json.gz','wt') as stream:
        json.dump(dict(reason='preparation used a different pass list from the saved compiler units',
                       retry_ids=sorted(affected),lowering_stages=stages),stream,indent=2)
    return sorted(affected)
