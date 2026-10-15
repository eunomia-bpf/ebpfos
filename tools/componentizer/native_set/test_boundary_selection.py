#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic bulk-selection controls; no native entry is executed."""
import argparse
import ctypes as c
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
        w = Path(directory)
        source = ''.join(f'long bulk_{i:04d}(long n) {{ return n + {i}; }}\n' for i in range(5000))
        source += '''
struct item { long value; };
void buffer(void *p, unsigned n) {}
void record(struct item *p) {}
struct item *pointer(void) { return 0; }
void many(long a, long b, long c, long d, long e, long f) {}
__attribute__((section(".init.text"))) void freed(void) {}
__attribute__((btf_decl_tag("bpf_kfunc"))) void original_kfunc(void) {}
'''
        (w / 'source.c').write_text(source)
        subprocess.run(['clang-18', '-O0', '-g', '-c', w / 'source.c', '-o', w / 'image.o'], check=True)
        subprocess.run([args.pahole.resolve(), '-J', '-j1', w / 'image.o'], check=True)
        (w / 'base.def').write_text('NATIVE_FUNCTION(bulk_0000, bulk_0000, KF_ACQUIRE)\n')

        def select(text, btf=None, good=True):
            (w / 'boundary.csv').write_text(text)
            p = subprocess.run([args.selector.resolve(), w / 'boundary.csv', w / 'base.def',
                                btf or w / 'image.o', w / 'image.o', w / 'out.def'],
                               capture_output=True, text=True)
            assert (p.returncode == 0) == good, p.stderr
            return json.loads(p.stdout) if good else p.stderr

        boundary = 'reason,function\n' + ''.join(f'"row, {i}",bulk_{i:04d}\n' for i in range(5000))
        boundary += '"two\nlines",buffer\n"quoted ""cell""",record\nx,pointer\nx,many\nx,freed\nx,original_kfunc\nx,missing\nx,bad.name\nx,bulk_0001\n'
        result = select(boundary)
        assert result['requested'] == 5009 and result['additional'] == 5003
        assert result['existing'] == 1 and result['failed'] == 4
        rows = {x['function']: x for x in result['entries'][:-1]}
        assert result['entries'][-1]['status'] == 'duplicate'
        assert rows['bulk_0000']['status'] == 'existing'
        assert rows['buffer']['status'] == rows['record']['status'] == 'selected'
        assert rows['many']['call_limit'] == 'more than five BPF argument registers'
        assert 'init/exit lifetime' in rows['freed']['reason']
        assert 'original registration' in rows['original_kfunc']['reason']
        assert len(rows['bad.name']['reasons']) == 3
        assert rows['bad.name']['reasons'][0].startswith('no original BTF FUNC')
        definition = (w / 'out.def').read_text()
        assert definition.count('NATIVE_FUNCTION(') == 5004
        assert 'NATIVE_FUNCTION("pointer", pointer, KF_DESTRUCTIVE | KF_RET_NULL)' in definition
        assert definition.count('KF_ACQUIRE') == 1
        assert 'NATIVE_ARG(' not in definition
        print('5009 rows: 5003 added; existing flags/duplicate/missing/lifetime/alias exclusions PASS')
        for text in ['buffer\nrecord\n', 'function\tpaths_blocked\nbuffer\t841\nrecord\t841\n']:
            assert select(text)['additional'] == 2
        for text in ['wrong,header\nx,buffer\n', 'function\n"unterminated', 'function\n"buffer"tail\n']:
            select(text, good=False)
        result = select('function,native_symbol\nsource_alias,record\n')
        assert result['entries'][0]['native_symbol'] == 'record'
        assert 'NATIVE_FUNCTION("source_alias", record,' in (w / 'out.def').read_text()
        result = select('function,native_symbol\nalias_existing,bulk_0000\n')
        assert result['existing'] == 1 and result['additional'] == 0
        assert 'NATIVE_ALIAS("alias_existing", bulk_0000)' in (w / 'out.def').read_text()
        # A source already bound to an ABI bridge must not acquire a second
        # binding, including when the requested physical symbol is new.
        for replacement in ['bulk_0000', 'record']:
            result = select('function,native_symbol\nbulk_0000,'+replacement+'\n')
            if replacement == 'bulk_0000':
                assert result['existing'] == 1
            else:
                assert result['failed'] == 1 and result['additional'] == 0
                assert result['entries'][0]['reason'] == 'source already binds another native symbol'
                assert (w / 'out.def').read_text().count('NATIVE_FUNCTION(') == 1
        print('CSV quoting, newline, TSV/plain list, native mapping and malformed-table controls PASS')

        lib = c.CDLL('libbpf.so.1')
        lib.btf__parse.argtypes = [c.c_char_p, c.c_void_p]; lib.btf__parse.restype = c.c_void_p
        lib.btf__find_by_name_kind.argtypes = [c.c_void_p, c.c_char_p, c.c_uint]; lib.btf__find_by_name_kind.restype = c.c_int
        lib.btf__type_by_id.argtypes = [c.c_void_p, c.c_uint]; lib.btf__type_by_id.restype = c.POINTER(c.c_uint32)
        lib.btf__add_func.argtypes = [c.c_void_p, c.c_char_p, c.c_int, c.c_uint]; lib.btf__add_func.restype = c.c_int
        lib.btf__raw_data.argtypes = [c.c_void_p, c.POINTER(c.c_uint)]; lib.btf__raw_data.restype = c.c_void_p
        lib.btf__free.argtypes = [c.c_void_p]
        b = lib.btf__parse(str(w / 'image.o').encode(), None)
        assert b
        try:
            f = lib.btf__find_by_name_kind(b, b'record', 12); assert f > 0
            proto = lib.btf__type_by_id(b, f)[2]
            assert lib.btf__add_func(b, b'record', 0, proto) > 0
            assert lib.btf__add_func(b, b'no_code', 0, proto) > 0
            size = c.c_uint(); raw = lib.btf__raw_data(b, c.byref(size))
            (w / 'ambiguous.btf').write_bytes(c.string_at(raw, size.value))
        finally:
            lib.btf__free(b)
        result = select('record\nno_code\n', w / 'ambiguous.btf')
        assert result['failed'] == 2
        assert 'ambiguous' in result['entries'][0]['reason']
        assert 'executable symbol' in result['entries'][1]['reason']
        assert len(result['entries'][0]['reasons']) == len(result['entries'][1]['reasons']) == 1
        print('ambiguous BTF and missing original code refused PASS')


if __name__ == '__main__':
    main()
