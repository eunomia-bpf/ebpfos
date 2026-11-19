"""Read saved ELF sections for retained object and BTF comparisons.

The retired compiler-variant builder is preserved in
archive/tools/eval/whole_image/scope_codegen.py.
"""
from tools.aot.elf import ELF


def sections(data):
    image = ELF(data, relocatable=False, machine=None, load_symbols=False)
    return {section.name: section.data for section in image.sections if section.header[1] != 8}
