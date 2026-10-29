"""Export a focused source-function batch through the image's verifier and JIT."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import tempfile
import time

from tools.aot.elf import ELF, RELA
from tools.aot.jit import finish, objtool
from tools.kvm_guest import guest


def source_layout(source_config, image_config):
    def values(path):
        return dict(line.split('=', 1) for line in Path(path).read_text().splitlines()
                    if line.startswith('CONFIG_') and '=' in line and
                    not line.startswith('CONFIG_PAHOLE_VERSION='))

    source, image = values(source_config), values(image_config)
    changed = sorted(key for key in source.keys() | image.keys()
                     if source.get(key) != image.get(key))
    if changed:
        raise ValueError('source/image kernel configurations differ; member offsets may be invalid: ' +
                         ', '.join(changed[:20]))


def patch_sites(image):
    """Count native patch records by the section containing their code field."""
    layouts = {'.altinstructions': (14, 'alternative'),
               '__jump_table': (16, 'jump_label'),
               '.static_call_sites': (8, 'static_call')}
    required = {}
    for rela in image.sections:
        if rela.header[1] != 4:
            continue
        table = image.sections[rela.header[7]].name
        if table not in layouts:
            if image.sections[rela.header[7]].header[2] & 4:
                for at in range(0, len(rela.data), RELA.size):
                    _, info, _ = RELA.unpack_from(rela.data, at)
                    if image.symbol_name(image.symbols[info >> 32]).startswith('__SCT__'):
                        counts = required.setdefault(rela.header[7], {})
                        counts['static_call'] = counts.get('static_call', 0) + 1
            continue
        width, kind = layouts[table]
        for at in range(0, len(rela.data), RELA.size):
            offset, info, _ = RELA.unpack_from(rela.data, at)
            if offset % width:  # only the record's code field, not target/key
                continue
            section = image.symbol_sections[info >> 32]
            counts = required.setdefault(section, {})
            counts[kind] = counts.get(kind, 0) + 1
    return required


def collect(raw, output, native, tool, config, sites=None):
    output.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (raw/'run/objects/objects.csv.gz').read_bytes()).decode())))
    # A source member can also be exported as another unit's subprogram.
    # Prefer an actual accepted export over a trusted copy of the same body.
    rows.sort(key=lambda row: (row['error'] != '0', row['tier'] != '0'))
    image = ELF(native)
    required = patch_sites(image)
    sites = sites or {}
    functions = {}
    for index, name, section, offset, size in image.functions():
        functions.setdefault(name, []).append((index, section, offset, size))
    manifest, records, extra = [], [], {}
    used_bodies, used_names = set(), set()
    for row in rows:
        name = row['function']
        choices = functions.get(name, [])
        # Build-only callers never enter the image. Other absent symbols can
        # be compiler-created source subprograms required by a retained body.
        if name.startswith('__wk_load_test') or name in used_names:
            continue
        reason = ''
        selected = None
        if row['error'] != '0':
            reason = 'jit_errno_' + row['error']
        elif not choices:
            if name in extra:
                continue
        elif len(choices) == 1:
            _, section, offset, _ = choices[0]
            if (section, offset) in used_bodies:
                continue  # another native alias already supplies this body
            selected = section
        # Export eligibility is independent of native-name counts and section
        # shape. Preserve the emitted object for the actual image link, which
        # resolves its displaced instructions and surviving references.
        tier = {0: 'verified', 1: 'trusted'}.get(int(row['tier']), 'native')
        if not reason and tier == 'native':
            reason = 'not_an_ebpf_program'
        mapped = sites.get(name, [])
        if not reason:
            for kind, count in required.get(selected, {}).items():
                if sum(site['kind'] == kind for site in mapped) != count:
                    reason = 'native_patch_sites_without_mapping: ' + kind
                    break
        destination = output/(row['program']+'-'+row['index']+'.o')
        if not reason:
            source = output/('raw-'+destination.name)
            source.write_bytes(gzip.decompress((raw/'run/objects'/(row['file']+'.gz')).read_bytes()))
            native_section = image.sections[selected].name if selected is not None else '.text.'+name
            try:
                finish(source, destination, mapped, section=native_section)
                objtool(destination, tool, config, output/(destination.name+'.objtool.json'))
            except (ValueError, subprocess.CalledProcessError) as error:
                reason = 'objtool_or_placement: ' + str(error)
            if not reason:
                entry = dict(function=name, object=str(destination.resolve()), tier=tier)
                if choices:
                    manifest.append(entry)
                    if len(choices) == 1:
                        used_bodies.add((selected, choices[0][2]))
                else:
                    entry['new'] = True
                    extra[name] = entry
                used_names.add(name)
        records.append(dict(function=name, program=row['program'], index=row['index'],
                            load_tier=tier, export_errno=row['error'],
                            object=str(destination.resolve()) if not reason else '', reason=reason))
    pending = list(manifest)
    added = set()
    while pending:
        entry = pending.pop()
        jit = ELF(entry['object'])
        for index, symbol in enumerate(jit.symbols):
            name = jit.symbol_name(symbol)
            if jit.symbol_sections[index] or name not in extra or name in added:
                continue
            added.add(name)
            manifest.append(extra[name])
            pending.append(extra[name])
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if records:
        with (output/'functions.csv').open('w') as stream:
            writer = csv.DictWriter(stream, records[0], lineterminator='\n')
            writer.writeheader(); writer.writerows(records)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--files', type=Path, required=True,
                        help='JSON map of guest input names to prepared source files; includes image.tsv')
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--kernel-image', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True,
                        help='AOTLINK native vmlinux.o before its objtool pass')
    parser.add_argument('--objtool', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--source-config', type=Path, required=True,
                        help='configuration used to compile the source BPF inputs')
    parser.add_argument('--collect-only', action='store_true')
    parser.add_argument('--memory-mib', type=int, default=2048)
    parser.add_argument('--timeout-seconds', type=int, default=1200)
    parser.add_argument('--sites', type=Path,
                        help='JSON map from original function names to rewritten-BPF patch sites')
    args = parser.parse_args()
    source_layout(args.source_config, args.config)
    args.run.mkdir(parents=True, exist_ok=True)
    timing_file = args.run/'timing.json'
    timing = json.loads(timing_file.read_text()) if args.collect_only and timing_file.exists() else {}
    if not args.collect_only:
        before = time.monotonic()
        files = {name: Path(path) for name, path in json.loads(args.files.read_text()).items()}
        files['image_export'] = args.driver
        launch = '/image_export /image.tsv /output/objects > /output/export.stdout 2> /output/export.stderr\necho $? > /output/export.rc\n'
        memory = subprocess.check_output(['free', '-g'], text=True)
        (args.run/'memory.txt').write_text(memory)
        if int(memory.splitlines()[1].split()[-1]) < 6:
            raise RuntimeError('at least 6 GiB must be available before starting KVM')
        with tempfile.TemporaryDirectory(prefix='aot-a1-guest-', dir='/var/tmp') as temporary:
            guest(Path(temporary), args.run, args.kernel_image, files, launch, 'run',
                  memory_mib=args.memory_mib, timeout_seconds=args.timeout_seconds,
                  retire_staging=True)
        timing['guest_seconds'] = time.monotonic() - before
    before = time.monotonic()
    manifest = collect(args.run, args.output, args.native, args.objtool, args.config,
                       json.loads(args.sites.read_text()) if args.sites else None)
    timing['finish_seconds'] = time.monotonic() - before
    (args.run/'timing.json').write_text(json.dumps(timing, indent=2)+'\n')
    print(json.dumps(dict(objects=len(manifest), manifest=str(args.output/'manifest.json'))))


if __name__ == '__main__':
    main()
