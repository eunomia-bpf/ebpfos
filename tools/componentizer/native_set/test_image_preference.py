#!/usr/bin/env python3
"""Host regression for bulk selection of original image/header functions."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selector', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        def object_file(label, text):
            source, output = work / (label + '.c'), work / (label + '.o')
            source.write_text(text)
            subprocess.run(['clang-18', '-g', '-O0', '-c', source, '-o', output], check=True)
            subprocess.run([str(args.pahole.resolve()), '-J', '-j1', output], check=True)
            return output
        image = object_file('image', 'void original(unsigned x, unsigned y) {}\n')
        # This incompatible capture must never replace an existing image ABI.
        header = object_file('header', '''
void original(unsigned a, unsigned b, unsigned c, unsigned d, unsigned e, unsigned f) {}
void header_only(unsigned x) {}
''')
        capture, plan, base, output = (work / n for n in ['capture.c', 'plan.md', 'base.def', 'out.def'])
        capture.write_text('RETAIN(original);\nRETAIN(header_only);\n')
        plan.write_text('## Entries\n| `original` | hardware | P |\n| `header_only` | hardware | P |\nWK extends\n')
        base.write_text('')
        def select(elf, btf_image=image):
            result = subprocess.run([str(args.selector.resolve()), str(plan), str(base),
                str(capture), str(btf_image), str(elf), str(header), str(output)],
                check=True, capture_output=True, text=True)
            return {row['function']: row for row in json.loads(result.stdout)['entries']}
        rows = select(image)
        assert rows['original']['status'] == 'selected' and not rows['original']['inline']
        assert rows['header_only']['status'] == 'selected' and rows['header_only']['inline']
        text = output.read_text()
        assert 'NATIVE_FUNCTION(original,' in text and 'NATIVE_INLINE_FUNCTION(header_only,' in text
        print('existing image ABI preferred; missing image FUNC uses retained header')
        # An image FUNC without its executable symbol must refuse rather than
        # quietly emitting a different header body with a different signature.
        no_code = object_file('no-code', 'void other(void) {}\n')
        rows = select(no_code)
        assert rows['original']['status'] == 'failed'
        assert rows['original']['reason'] == 'missing original executable symbol'
        assert rows['header_only']['status'] == 'selected'
        print('missing original image code refused without header fallback')
        # Duplicate a valid FUNC in BTF while keeping the original ELF code.
        # A unique header prototype must not resolve that image ambiguity.
        library = ctypes.CDLL('libbpf.so.1')
        library.btf__parse.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        library.btf__parse.restype = ctypes.c_void_p
        library.btf__find_by_name_kind.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
        library.btf__find_by_name_kind.restype = ctypes.c_int
        library.btf__type_by_id.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        library.btf__type_by_id.restype = ctypes.POINTER(ctypes.c_uint32)
        library.btf__add_func.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_uint]
        library.btf__add_func.restype = ctypes.c_int
        library.btf__raw_data.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
        library.btf__raw_data.restype = ctypes.c_void_p
        library.btf__free.argtypes = [ctypes.c_void_p]
        btf = library.btf__parse(str(image).encode(), None)
        assert btf
        try:
            function = library.btf__find_by_name_kind(btf, b'original', 12)
            assert function > 0
            prototype = library.btf__type_by_id(btf, function)[2]
            assert library.btf__add_func(btf, b'original', 0, prototype) > 0
            size = ctypes.c_uint()
            data = library.btf__raw_data(btf, ctypes.byref(size))
            ambiguous = work / 'ambiguous.btf'
            ambiguous.write_bytes(ctypes.string_at(data, size.value))
        finally:
            library.btf__free(btf)
        rows = select(image, ambiguous)
        assert rows['original']['status'] == 'failed'
        assert rows['original']['reason'] == 'missing unique original FUNC prototype'
        print('ambiguous original FUNC refused without header fallback')


if __name__ == '__main__':
    main()
