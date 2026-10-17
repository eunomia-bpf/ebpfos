"""Retain C++ source-write and field-invariant metadata in normal builds.

This orchestrates the compiler tool; it infers no property and grants no read
capability. Legacy frozen tools keep their original authority-only interface.
"""
def generate(runner, build, raw, prepared, *, complete_image=False,
             timeout=600, discard=False):
    tool=build/'field-tool'
    rc,interface=runner.cached_command('image/field-interface',[tool,'--help'],
        raw/'field-interface.gz',{}, {},timeout=60)
    if rc:raise RuntimeError('source field interface: '+interface[-2000:])
    scalar,sites,fields=(build/n for n in
        ('scalar-authority.tsv','write-sites.tsv','field-authority.tsv'))
    outputs=dict(scalar=scalar,sites=sites,fields=fields)
    command=[tool,'--input',prepared,'--btf',runner.image_btf(),
        '--table',scalar,'--report',sites,'--load-table',fields]
    if all(option in interface for option in ('--writer-bounds','--field-hints','--writer-effects')):
        pointers=build/'pointer-writers.tsv';nulls=build/'field-nullability.tsv'
        hints=build/'field-hints.tsv';writers=build/'field-bound-writers.tsv'
        effects=build/'field-write-effects.tsv'
        command.extend(['--pointer-table',pointers,'--nullability',nulls,
            '--field-hints',hints,'--writer-bounds',writers,'--writer-effects',effects])
        if complete_image:command.append('--complete-image')
        outputs.update(pointer_writers=pointers,nullability=nulls,field_hints=hints,
            bound_writers=writers,bound_fields=build/(writers.name+'.fields.tsv'),
            open_writers=build/(writers.name+'.unknown.tsv'),
            write_effects=effects)
        if '--argument-bounds' in interface:
            arguments=build/'field-integer-calls.tsv'
            command.extend(['--argument-bounds',arguments])
            outputs.update(integer_calls=arguments)
    rc,text=runner.cached_command('image/field-authority',command,
        raw/'field-authority.gz',{'unit':prepared,'btf':runner.image_btf()},
        outputs,timeout=timeout)
    if rc:raise RuntimeError('source field metadata: '+text[-2000:])
    # Existing resume paths use this authority file as completion evidence.
    # Publish it last, after every associated hint/effect record is retained.
    ordered=[path for path in outputs.values() if path!=fields]+[fields]
    for path in ordered:
        destination=raw/(path.name+'.gz')
        if path==fields:
            pending=destination.with_name(destination.name+'.tmp')
            runner.packed(pending,path.read_bytes());pending.replace(destination)
        else:runner.packed(destination,path.read_bytes())
    if discard:
        for path in outputs.values():path.unlink()
    return outputs
