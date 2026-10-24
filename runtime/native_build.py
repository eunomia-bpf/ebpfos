"""Compile changed Linux C entries with their saved Kbuild recipe into a module."""
import argparse
import gzip
import json
import shlex
import subprocess
from pathlib import Path


def recipe_commands(recipe):
    """Parse Kbuild's compiler and objtool commands without executing a shell."""
    line = recipe.read_text().splitlines()[0].split(':=', 1)[1].replace('$(pound)', '#')
    lexer = shlex.shlex(line, posix=True, punctuation_chars=';&|')
    lexer.whitespace_split = True
    lexer.commenters = ''
    commands = [[]]
    for word in lexer:
        if word == ';':
            commands.append([])
        elif word in ('&&', '||', '&', '|'):
            raise ValueError('unsupported conditional saved build command')
        else:
            commands[-1].append(word)
    return [words for words in commands if words]


def compiler_command(recipe):
    """Keep the actual target/configuration flags and replace only its input."""
    words = recipe_commands(recipe)[0]
    if not words or not Path(words[0]).name.startswith('clang') or not words[-1].endswith('.c'):
        raise ValueError('native versions require a saved Clang C compiler command')
    result = []
    skip = False
    for word in words[:-1]:
        if skip:
            skip = False
            continue
        if word in ('-o', '-MF', '-MT', '-MQ'):
            skip = True
        elif word in ('-c', '-pg', '-mfentry') or word.startswith(('-Wp,-M', '-flto')):
            continue
        else:
            result.append(word)
    return result


def objtool_command(recipe, obj, build=None):
    tail = recipe_commands(recipe)[1:]
    if not tail and build is not None:
        # LTO/IBT Kbuild defers objtool until the complete native module is
        # linked. Its retained vmlinux command records that same delay.
        # Processing each extracted object early would create duplicate ORC
        # sections when ordinary Kbuild processes the final module.
        link = Path(build)/'.vmlinux.o.cmd'
        deferred = recipe_commands(link)[1:] if link.is_file() else []
        if (len(deferred) == 1 and Path(deferred[0][0]).name == 'objtool'
                and '--link' in deferred[0] and deferred[0][-1] == 'vmlinux.o'):
            return None
    if len(tail) != 1 or Path(tail[0][0]).name != 'objtool' or not tail[0][-1].endswith('.o'):
        raise ValueError('native source modules currently require a saved objtool command')
    words = tail[0][:-1]
    return [*words, *([] if '--module' in words else ['--module']), obj]


def main(arguments=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['build', 'source-tree', 'recipe', 'extractor', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    roots = p.add_mutually_exclusive_group(required=True)
    roots.add_argument('--roots', type=Path)
    roots.add_argument('--units', type=Path, help='Computed source link units; expand changed functions into all containing native entries')
    p.add_argument('--functions', type=Path, help='Changed source functions selected from --units')
    p.add_argument('--source', type=Path, action='append', required=True,
                   help='One changed translation unit per version, in journal order')
    p.add_argument('--module', default='rt_source_versions')
    p.add_argument('--pahole', default='pahole')
    a = p.parse_args(arguments)
    if not a.module.isidentifier() or len(a.source) < 1:
        p.error('C module name and at least one source version required')
    if bool(a.units) != bool(a.functions):
        p.error('--units and --functions must be supplied together')
    plan = None
    if a.units:
        from runtime.link_units import selection
        plan = selection(a.units, a.functions)
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    if plan:
        from runtime.link_units import write
        write(out/'unit.json.gz', plan)
        a.roots = out/'unit-roots.txt'
        a.roots.write_text(''.join(name+'\n' for name in plan['symbols']))
    build = a.build.resolve(); source_tree = a.source_tree.resolve()
    command = compiler_command(a.recipe.resolve())
    (out/(a.module+'.ko')).unlink(missing_ok=True)
    (out/'functions.tsv').unlink(missing_ok=True)
    def run(label, argv, cwd=build):
        argv = list(map(str, argv)); r = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
        if r.returncode:
            raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])
    objects = []
    receipts = []
    for index, source in enumerate(a.source):
        prefix = a.module+'_v'+str(index+1)
        frontend, prepared, optimized, extracted, final = [out/(prefix+suffix) for suffix in ['.source.bc', '.prepared.bc', '.optimized.bc', '.extracted.bc', '.bc']]
        run(prefix+'-frontend', [*command, '-fno-lto', '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', source.resolve(), '-o', frontend])
        run(prefix+'-prepare', [a.extractor.resolve(), 'prepare', frontend, a.roots.resolve(), prefix, prepared, out/(prefix+'.prepare.json')])
        run(prefix+'-optimize', ['opt-18', '-passes=default<O2>', prepared, '-o', optimized])
        receipt = out/(prefix+'.json')
        run(prefix+'-extract', [a.extractor.resolve(), 'extract', optimized, a.roots.resolve(), prefix, extracted, receipt])
        run(prefix+'-prune', ['opt-18', '-passes=globaldce,strip-dead-prototypes', extracted, '-o', final])
        # Reuse the saved configuration's objtool options for this module object.
        obj = out/(prefix+'.o')
        run(prefix+'-object', [*command, '-Wno-unused-command-line-argument', '-fno-lto', '-c', final, '-o', obj])
        objtool = objtool_command(a.recipe.resolve(), obj, build)
        if objtool:
            run(prefix+'-objtool', objtool)
        else:
            (out/(prefix+'-objtool-deferred.json')).write_text(json.dumps(dict(
                stage='Kbuild final module link', recipe=str(build/'.vmlinux.o.cmd')))+'\n')
        objects.append(obj.name); receipts.append(json.loads(receipt.read_text()))
    (out/'bootstrap.c').write_text('#include <linux/module.h>\nstatic int __init start(void){return 0;}\nstatic void __exit finish(void){}\nmodule_init(start);module_exit(finish);MODULE_LICENSE("GPL");\n')
    (out/'Makefile').write_text('obj-m += '+a.module+'.o\n'+a.module+'-y := '+' '.join(objects)+' bootstrap.o\n')
    # The objects were compiled above. Make must not silently rebuild them from
    # a differently configured source; bootstrap and module metadata use Kbuild.
    # Rebuild generated module layout objects even if only configuration headers
    # moved; a stale .mod.o can have the same size with different member offsets.
    for name in ['bootstrap.o', a.module+'.mod.o', a.module+'.o']:
        (out/name).unlink(missing_ok=True)
    pahole = str(Path(a.pahole).resolve()) if '/' in a.pahole else a.pahole
    run('module', ['make', '-s', '-C', source_tree, 'O='+str(build), 'LLVM=-18', 'PAHOLE='+pahole, 'M='+str(out), 'modules'])
    (out/'versions.json').write_text(json.dumps(dict(module=a.module, versions=receipts, scope='external fixed C ABI roots; exported imports; selected bodies only'), indent=2)+'\n')
    second = receipts[1] if len(receipts)>=2 else receipts[0]
    (out/'functions.tsv').write_text(''.join(first['source']+'\t'+first['target']+'\t'+other['target']+'\n' for first,other in zip(receipts[0]['entries'],second['entries'])))
    print(json.dumps(dict(module=str(out/(a.module+'.ko')), versions=len(receipts), functions=len(receipts[0]['entries']), trust='native module')))


if __name__ == '__main__':
    main()
