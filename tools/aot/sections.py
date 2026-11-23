"""Read the source section records carried through the LLVM BPF backend."""
from pathlib import Path
import json

from tools.aot.elf import ELF


def read_sections(path, record_section='.BPF.native_sections'):
    return _read_sections(ELF(path, machine=247), record_section)


def _read_sections(image, record_section):
    result = {}
    for section in image.sections:
        if section.name != record_section:
            continue
        fields = section.data.split(b'\0')
        for offset in range(0, len(fields)-1, 2):
            name, value = (field.decode() for field in fields[offset:offset+2])
            result[name] = value
    return result


def coalesce_koperation_records(path):
    """Serialize each identical symbolic relocation record once, in first order.

    Linked Source units can carry the same backend inline-assembly records
    repeatedly. Different mappings, including conflicting names for an ID,
    retain their order for the existing loader to interpret.
    """
    image = ELF(path, machine=247)
    changed = False
    for section in image.sections:
        if section.name != '.BPF.koperations':
            continue
        fields = section.data.split(b'\0')
        rows = list(zip(fields[::2], fields[1::2]))
        unique = list(dict.fromkeys(rows))
        if len(unique) != len(rows):
            section.data = b'\0'.join([field for row in unique for field in row]+
                                      fields[2*len(rows):])
            changed = True
    if changed:
        image.write(path)


def read_source_origins(path):
    """Read compiler observations only for functions actually emitted in ELF."""
    image = ELF(path, machine=247)
    emitted = {row[1] for row in image.functions()}
    return {name: json.loads(value) for name, value in
            _read_sections(image, '.BPF.source_origins').items() if name in emitted}


def load_sections(files, record_section='.BPF.native_sections'):
    """Match the loader's entry labels, keeping duplicate local names separate."""
    result, cache = {}, {}
    for index, line in enumerate(Path(files['image.tsv']).read_text().splitlines()):
        path = files[line.split('\t')[0]]
        if path not in cache:
            cache[path] = read_sections(path, record_section)
        result[f'entry-{index}'] = cache[path]
    return result


def read_entry_program(path):
    """Read the actual entry emitted under the compiler's component section."""
    from runtime.link.pipeline import PipelineBug
    image = ELF(path, machine=247)
    for _, name, section, offset, _ in image.functions():
        if not offset and image.sections[section].name.startswith('component/'):
            return name
    raise PipelineBug('compiler object has no component entry: '+str(path))
