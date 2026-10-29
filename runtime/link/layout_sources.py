"""Read changed-type users from every member of a configured image archive.

This is compiler intake, not ownership or population analysis. Unknown members
and frontend failures stay refusals; they never disappear from a publication.
"""
from pathlib import Path
import json
import subprocess

from runtime.native.native_build import compiler_command, recipe_commands
from tools.componentizer.native_set.compile_original_unit import configured_source_root
from runtime.link.layout_users import discover


def recipe(build, command, source_tree=None):
    """Keep build-relative generated headers and remap only source paths."""
    command = Path(command)
    argv = compiler_command(command)
    saved = recipe_commands(command)[0]
    source = Path(saved[-1])
    if not source.is_absolute():
        source = build/source
    if source_tree is None:
        # Keep the command's spelling: saved debug maps can name a symlink.
        return source, argv
    previous = configured_source_root(build, saved)
    source_tree = Path(source_tree).resolve()
    generated = previous == build and (build/'source').exists() and (build/'source').resolve() != build
    if generated:
        # Generated C belongs to the configured output tree, just as its
        # generated headers do. It is not an input in the relocated tree.
        previous = (build/'source').resolve()
    if previous.resolve() == build and source_tree != build:
        raise ValueError('source relocation requires separate source and generated build trees')
    if not generated:
        try:
            relative = source.relative_to(previous)
        except ValueError:
            relative = source.resolve().relative_to(previous.resolve())

    def move(word):
        # Prefix-map destinations are the image's debug/source identities.
        for option in ('-fdebug-prefix-map=', '-fmacro-prefix-map=', '-ffile-prefix-map='):
            if word.startswith(option):
                left, right = word[len(option):].split('=', 1)
                return option+move(left)+'='+right
        for option in ('-I', '-isystem', '-iquote', '-include', '-imacros', ''):
            value = word[len(option):] if word.startswith(option) else ''
            if value == str(previous) or value.startswith(str(previous)+'/'):
                return option+str(source_tree)+value[len(str(previous)):]
            if value and not value.startswith('-'):
                path = (build/value).resolve()
                if path.is_relative_to(previous.resolve()):
                    return option+str(source_tree/path.relative_to(previous.resolve()))
        return word

    # Lowest-priority fallback when the saved command has no prefix map. The
    # plugin, like Clang, applies the last matching saved map first.
    argv = [argv[0], '-fdebug-prefix-map='+str(source_tree)+'='+str(previous),
            *[move(word) for word in argv[1:]]]
    return source if generated else source_tree/relative, argv


def scan_archive(build, archive, types, *, plugin, out, source_tree=None):
    """Parse all configured C members, serially, without selecting function lists.

    Kbuild's thin archive retains object paths, unlike a regular archive's
    potentially ambiguous basenames. Assembly and other missing C recipes are
    refused until their type-use obligations have an implementation.
    """
    build, archive, out = Path(build).resolve(), Path(archive).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with archive.open('rb') as stream:
        if stream.read(8) != b'!<thin>\n':
            raise ValueError('configured layout intake requires a thin image archive')
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GB available before configured source compilation')
    (out/'memory.txt').write_text(memory)
    members = subprocess.check_output(['llvm-ar-18', 't', archive], text=True).splitlines()
    selected = sorted(set(types))
    if not selected or not members:
        raise ValueError('changed types and a nonempty image archive are required')
    result = dict(archive=str(archive), build=str(build), types=selected, units=[],
        scope='all configured members of this supplied archive; ownership, populations, source effects and other images remain obligations')
    for number, member in enumerate(dict.fromkeys(members)):
        path = Path(member)
        if not path.is_absolute():
            path = archive.parent/path
        path = path.resolve()
        unit = dict(member=str(path))
        result['units'].append(unit)
        try:
            path.relative_to(build)
            command = path.with_name('.'+path.name+'.cmd')
            unit['recipe'] = str(command)
            source, argv = recipe(build, command, source_tree)
            unit.update(source=str(source), argv=argv, cwd=str(build))
        except (OSError, ValueError, IndexError) as error:
            unit.update(status='refused', reason='configured_source_unavailable', diagnostic=str(error))
            continue
        destination = out/(str(number)+'.json')
        destination.unlink(missing_ok=True)
        unit['log'] = str(out/(str(number)+'.log'))
        try:
            with Path(unit['log']).open('wb') as log:
                unit['document'] = discover(source, argv[1:], selected, compiler=argv[0],
                    plugin=Path(plugin).resolve(), out=destination, cwd=build, log=log)
            unit['status'] = 'prepared'
        except subprocess.CalledProcessError as error:
            unit.update(status='refused', reason='frontend_failure', returncode=error.returncode)
        except (OSError, ValueError) as error:
            unit.update(status='refused', reason='frontend_output_unavailable', diagnostic=str(error))
    result['status'] = 'prepared' if all(unit['status']=='prepared' for unit in result['units']) else 'refused'
    (out/'sources.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def documents(intake, types):
    """Never promote a partial archive parse to complete source users."""
    if intake['status'] != 'prepared' or not intake['units'] or any(
            unit['status'] != 'prepared' for unit in intake['units']):
        raise ValueError('configured source intake is incomplete')
    if not set(types) <= set(intake['types']):
        raise ValueError('configured source intake lacks changed types')
    return [unit['document'] for unit in intake['units']]
