"""Read the source section records carried through the LLVM BPF backend."""
from pathlib import Path

from tools.aot.elf import ELF


def read_sections(path):
    result = {}
    for section in ELF(path, machine=247).sections:
        if section.name != '.BPF.native_sections':
            continue
        fields = section.data.split(b'\0')
        if fields[-1] or len(fields) % 2 != 1:
            raise ValueError('malformed compiler section records: '+str(path))
        for offset in range(0, len(fields)-1, 2):
            name, value = (field.decode() for field in fields[offset:offset+2])
            result[name] = value
    return result


def load_sections(files):
    """Match the loader's entry labels, keeping duplicate local names separate."""
    result, cache = {}, {}
    for index, line in enumerate(Path(files['image.tsv']).read_text().splitlines()):
        path = files[line.split('\t')[0]]
        if path not in cache:
            cache[path] = read_sections(path)
        result[f'entry-{index}'] = cache[path]
    return result
