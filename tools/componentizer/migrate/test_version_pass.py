#!/usr/bin/env python3
"""Test LLVM migration emission against real Clang BTF and native memory."""
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    binary = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        def fixture(label, body):
            src, obj = work / (label + '.c'), work / (label + '.o')
            src.write_text('struct object { ' + body + ' }; struct object instance;\n')
            subprocess.run(['clang', '-target', 'bpf', '-O2', '-g', '-c', src, '-o', obj], check=True)
            return obj
        old = fixture('old', 'unsigned value; unsigned long token;')
        new = fixture('new', 'unsigned value; unsigned epoch; unsigned long token; unsigned long added;')
        def generate(target, *, manifest=None, before=old, reverse=False, defaults=(), renames=(),widens=(),observe=True,removes=(),reverse_defaults=()):
            command = [binary, '--old-btf', before, '--new-btf', target, '--old-type', 'object',
                       '--new-type', 'object', '--elf', before, '--out', work/'layout.h',
                       '--llvm-out', work/'migration.bc']
            if observe: command += ['--observe-field', 'value']
            if manifest:
                command += ['--component-manifest', manifest]
            if reverse:
                command += ['--reverse-llvm-out', work/'reverse.bc']
            for default in defaults:
                command += ['--field-default', default]
            for rename in renames:
                command += ['--field-rename', rename]
            for name in widens:
                command += ['--field-widen', name]
            for name in removes:command += ['--field-remove',name]
            for value in reverse_defaults:command += ['--reverse-field-default',value]
            return subprocess.run(command, capture_output=True, text=True)
        result = generate(new, reverse=True)
        assert result.returncode == 0, result.stderr
        plan = json.loads(result.stdout)
        assert plan['old_size'] == 16 and plan['new_size'] == 24
        assert plan['added'] == [['added', 16, 8], ['epoch', 4, 4]]
        assert plan['from'] != plan['to']
        inverse = plan['reverse_projection']
        assert inverse['from'] == plan['to'] and inverse['to'] == plan['from']
        assert inverse['source_size'] == 24 and inverse['target_size'] == 16
        assert inverse['omitted_fields'] == [['added',16,8],['epoch',4,4]]
        subprocess.run(['llc', '-relocation-model=pic', '-filetype=obj', work/'migration.bc',
                        '-o', work/'migration.o'], check=True)
        subprocess.run(['cc', '-shared', work/'migration.o', '-o', work/'migration.so'], check=True)
        library = ctypes.CDLL(str(work/'migration.so'))
        migrate = library.gm_migrate_generated
        migrate.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        migrate.restype = ctypes.c_int
        source = ctypes.create_string_buffer(bytes(range(1, 17)), 16)
        target = ctypes.create_string_buffer(b'\xff' * 32, 32)
        assert migrate(source, 16, target, 24) == 0
        assert target.raw == source.raw[:4] + b'\0'*4 + source.raw[8:] + b'\0'*8 + b'\xff'*8
        before = target.raw
        for a, an, b, bn in [(None, 16, target, 24), (source, 15, target, 24),
                            (source, 16, target, 23), (source, 16, None, 24),
                            (target, 16, target, 24), (target, 16, ctypes.addressof(target)+8, 24),
                            (ctypes.addressof(target)+8, 16, target, 24)]:
            assert migrate(a, an, b, bn) == -22
            assert target.raw == before
        # Exact adjacency is permitted; neither range is modified outside target.
        adjacent = ctypes.create_string_buffer(bytes(range(40)), 40)
        assert migrate(adjacent, 16, ctypes.addressof(adjacent)+16, 24) == 0
        assert adjacent.raw[:16] == bytes(range(16))
        subprocess.run(['llc', '-relocation-model=pic', '-filetype=obj', work/'reverse.bc',
                        '-o', work/'reverse.o'], check=True)
        subprocess.run(['cc','-shared',work/'reverse.o','-o',work/'reverse.so'],check=True)
        reverse = ctypes.CDLL(str(work/'reverse.so')).gm_migrate_reverse_generated
        reverse.argtypes, reverse.restype = migrate.argtypes, migrate.restype
        # Current retained fields change after forward migration. Projection
        # must preserve those values, not return the original snapshot; omitted
        # fields intentionally differ too. No arbitrary deletion is authorized.
        next_state = ctypes.create_string_buffer(bytes(range(24)),24)
        previous = ctypes.create_string_buffer(b'\xff'*24,24)
        assert reverse(next_state,24,previous,16) == 0
        assert previous.raw == bytes(range(4))+b'\0'*4+bytes(range(8,16))+b'\xff'*8
        unchanged = previous.raw
        for a,an,b,bn in [(None,24,previous,16),(next_state,23,previous,16),
                          (next_state,24,None,16),(next_state,24,previous,15),
                          (previous,24,previous,16),
                          (previous,24,ctypes.addressof(previous)+8,16),
                          (ctypes.addressof(previous)+8,24,previous,16)]:
            assert reverse(a,an,b,bn) == -22 and previous.raw == unchanged
        for source_offset,target_offset in [(0,24),(16,0)]:
            region=ctypes.create_string_buffer(bytes(range(40)),40)
            assert reverse(ctypes.addressof(region)+source_offset,24,
                           ctypes.addressof(region)+target_offset,16) == 0
            assert region.raw[target_offset:target_offset+16] == (
                bytes(range(source_offset,source_offset+4))+b'\0'*4+
                bytes(range(source_offset+8,source_offset+16)))
        # Retained fields may move: projection must reverse each field's
        # offsets, rather than assume the old layout is a prefix of the new.
        reordered = fixture('reordered',
            'unsigned long added; unsigned long token; unsigned value; unsigned epoch;')
        result = generate(reordered,reverse=True)
        assert result.returncode == 0, result.stderr
        moved = json.loads(result.stdout)
        assert moved['observed']['old_offset'] == 0 and moved['observed']['new_offset'] == 16
        subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/'reverse.bc',
                        '-o',work/'moved.o'],check=True)
        subprocess.run(['cc','-shared',work/'moved.o','-o',work/'moved.so'],check=True)
        projection = ctypes.CDLL(str(work/'moved.so')).gm_migrate_reverse_generated
        projection.argtypes, projection.restype = migrate.argtypes, migrate.restype
        result_buffer = ctypes.create_string_buffer(b'\xff'*24,24)
        assert projection(next_state,24,result_buffer,16) == 0
        assert result_buffer.raw == bytes(range(16,20))+b'\0'*4+bytes(range(8,16))+b'\xff'*8
        # A reorder with no additions is a genuine retained-state migration.
        pure = fixture('pure-reorder','unsigned long token; unsigned value;')
        result = generate(pure,reverse=True)
        assert result.returncode == 0, result.stderr
        pure_plan=json.loads(result.stdout)
        assert pure_plan['added']==[] and pure_plan['reverse_projection']['omitted_fields']==[]
        assert pure_plan['observed']['old_offset']==0 and pure_plan['observed']['new_offset']==8
        for mode in ['migration','reverse']:
            subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/(mode+'.bc'),
                            '-o',work/(mode+'-pure.o')],check=True)
            subprocess.run(['cc','-shared',work/(mode+'-pure.o'),'-o',work/(mode+'-pure.so')],check=True)
        forward=ctypes.CDLL(str(work/'migration-pure.so')).gm_migrate_generated
        backward=ctypes.CDLL(str(work/'reverse-pure.so')).gm_migrate_reverse_generated
        for call in [forward,backward]:call.argtypes,call.restype=migrate.argtypes,migrate.restype
        before=ctypes.create_string_buffer(bytes(range(16)),16)
        evolved=ctypes.create_string_buffer(b'\xff'*16,16)
        restored=ctypes.create_string_buffer(b'\xff'*16,16)
        assert forward(before,16,evolved,16)==0
        assert evolved.raw==bytes(range(8,16))+bytes(range(4))+b'\0'*4
        # Preserve current progress, including full-width changed high bits.
        evolved[0]=b'\xff'; evolved[8]=b'\x80'
        assert backward(evolved,16,restored,16)==0
        assert restored.raw==b'\x80'+bytes(range(1,4))+b'\0'*4+b'\xff'+bytes(range(9,16))
        for label, body in [('changed', 'unsigned long value; unsigned long token; unsigned added;'),
                            ('removed', 'unsigned value; unsigned added;'),
                            ('bitfield', 'unsigned value:16; unsigned long token; unsigned added;'),
                            ('overlap', 'union { unsigned value; unsigned alias; }; unsigned long token; unsigned added;')]:
            rejected = fixture(label, body)
            assert generate(rejected).returncode != 0, label
            assert generate(rejected,reverse=True).returncode != 0, label
        assert generate(old).returncode != 0
        # Removed scalar identity is declared separately from retained fields.
        # Reverse recreates it with a declared default, never a stale snapshot.
        reduced=fixture('reduced','unsigned long token;')
        assert generate(reduced,observe=False).returncode!=0
        assert generate(reduced,observe=False,removes=['value']).returncode==0
        assert generate(reduced,observe=False,reverse=True,removes=['value']).returncode!=0
        result=generate(reduced,observe=False,reverse=True,removes=['value'],
                        reverse_defaults=['value=4294967295'])
        assert result.returncode==0,result.stderr
        removal=json.loads(result.stdout)
        assert removal['declared_removals']==[['value',0,4]]
        assert removal['declared_reverse_defaults']==[
            dict(field='value',value='4294967295',offset=0,bytes=4)]
        for mode in ['migration','reverse']:
            subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/(mode+'.bc'),
                            '-o',work/(mode+'-removed.o')],check=True)
            subprocess.run(['cc','-shared',work/(mode+'-removed.o'),'-o',work/(mode+'-removed.so')],check=True)
        shrink=ctypes.CDLL(str(work/'migration-removed.so')).gm_migrate_generated
        recreate=ctypes.CDLL(str(work/'reverse-removed.so')).gm_migrate_reverse_generated
        for call in [shrink,recreate]:call.argtypes,call.restype=migrate.argtypes,migrate.restype
        removed_source=ctypes.create_string_buffer(bytes(range(16)),16)
        reduced_state=ctypes.create_string_buffer(b'\xfe'*24,24)
        assert shrink(removed_source,16,reduced_state,8)==0
        assert reduced_state.raw==bytes(range(8,16))+b'\xfe'*16
        # Change every retained byte before reverse, so a snapshot restore fails.
        reduced_state.value=b'\x81'*8
        recreated=ctypes.create_string_buffer(b'\xfe'*24,24)
        assert recreate(reduced_state,8,recreated,16)==0
        assert recreated.raw==b'\xff'*4+b'\0'*4+b'\x81'*8+b'\xfe'*8
        for call,src,extent,target_extent in [(shrink,removed_source,16,8),(recreate,reduced_state,8,16)]:
            target=ctypes.create_string_buffer(b'\xf7'*32,32);snapshot=target.raw
            for a,an,b,bn in [(None,extent,target,target_extent),(src,extent-1,target,target_extent),
                    (src,extent,target,target_extent-1),(src,extent,None,target_extent),
                    (target,extent,target,target_extent),(target,extent,ctypes.addressof(target)+1,target_extent),
                    (ctypes.addressof(target)+1,extent,target,target_extent)]:
                assert call(a,an,b,bn)==-22 and target.raw==snapshot
            for source_offset,target_offset in [(0,extent),(target_extent,0)]:
                adjacent=ctypes.create_string_buffer(bytes(range(40)),40)
                assert call(ctypes.addressof(adjacent)+source_offset,extent,
                            ctypes.addressof(adjacent)+target_offset,target_extent)==0
        for declarations in [['value','value'],['missing'],['token']]:
            assert generate(reduced,observe=False,removes=declarations).returncode!=0
        assert generate(old,removes=['value']).returncode!=0
        assert generate(reduced,observe=False,removes=['value'],widens=['value']).returncode!=0
        for defaults in [[],['token=0'],['value=0','value=1'],['value=-1'],['value=4294967296'],['value=0x1'],['value=']]:
            assert generate(reduced,observe=False,reverse=True,removes=['value'],reverse_defaults=defaults).returncode!=0,defaults
        assert generate(reduced,observe=False,removes=['value'],reverse_defaults=['value=0']).returncode!=0
        for label,body in [('pointer','unsigned *value;'),('const','const unsigned value;'),
                           ('bool','_Bool value;'),('array','unsigned value[2];')]:
            unsupported=fixture('remove-'+label,body+' unsigned long token;')
            assert generate(reduced,before=unsupported,observe=False,removes=['value']).returncode!=0,label
        signed_old=fixture('remove-signed','int value; unsigned long token;')
        assert generate(reduced,before=signed_old,observe=False,reverse=True,removes=['value'],
                        reverse_defaults=['value=-2147483648']).returncode==0
        assert generate(reduced,before=signed_old,observe=False,reverse=True,removes=['value'],
                        reverse_defaults=['value=-2147483649']).returncode!=0
        # Widening is an explicit value-preserving policy. Reverse uses CURRENT
        # values and refuses all nonrepresentable fields before target writes.
        for signed,narrow_type,wide_type,width in [
                (False,'unsigned char','unsigned short',8),
                (True,'signed char','short',8),
                (False,'unsigned short','unsigned int',16),
                (True,'short','int',16),(False,'unsigned int','unsigned long',32),
                (True,'int','long',32)]:
            narrow=fixture('narrow',narrow_type+' value; unsigned long token;')
            wide=fixture('wide',wide_type+' value; unsigned long token;')
            result=generate(wide,before=narrow,reverse=True,widens=['value'],observe=width==32)
            assert result.returncode==0,result.stderr
            declaration=json.loads(result.stdout)['declared_widens'][0]
            assert declaration['signed']==signed and declaration['old_bits']==width
            assert declaration['new_bits']==width*2
            for mode in ['migration','reverse']:
                subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/(mode+'.bc'),
                                '-o',work/(mode+'-wide.o')],check=True)
                subprocess.run(['cc','-shared',work/(mode+'-wide.o'),'-o',work/(mode+f'-wide-{signed}-{width}.so')],check=True)
            forward=ctypes.CDLL(str(work/f'migration-wide-{signed}-{width}.so')).gm_migrate_generated
            backward=ctypes.CDLL(str(work/f'reverse-wide-{signed}-{width}.so')).gm_migrate_reverse_generated
            for call in [forward,backward]:call.argtypes,call.restype=migrate.argtypes,migrate.restype
            low=-(1<<(width-1)) if signed else 0
            high=(1<<(width-1))-1 if signed else (1<<width)-1
            for value in sorted({low,high,0,1,-1 if signed else high//2}):
                wide_source=ctypes.create_string_buffer(value.to_bytes(width//8,'little',signed=signed)+
                    b'\x55'*(8-width//8)+b'\xa7'*8,16)
                target=ctypes.create_string_buffer(b'\xff'*24,24)
                assert forward(wide_source,16,target,16)==0
                assert int.from_bytes(target.raw[:width//4],'little',signed=signed)==value
                assert target.raw[8:16]==b'\xa7'*8 and target.raw[16:]==b'\xff'*8
            for value in [low,high,high+1,low-1 if signed else 1<<width]:
                wide_source=ctypes.create_string_buffer(value.to_bytes(width//4,'little',signed=signed)+
                    b'\x55'*(8-width//4)+b'\xa7'*8,16)
                target=ctypes.create_string_buffer(b'\xfe'*24,24);snapshot=target.raw
                result=backward(wide_source,16,target,16)
                if low<=value<=high:
                    assert result==0
                    assert int.from_bytes(target.raw[:width//8],'little',signed=signed)==value
                    assert target.raw[width//8:8]==b'\0'*(8-width//8)
                    assert target.raw[8:16]==b'\xa7'*8 and target.raw[16:]==b'\xfe'*8
                else:assert result==-22 and target.raw==snapshot
        assert generate(wide,before=narrow,widens=['value','value']).returncode!=0
        assert generate(wide,before=narrow,widens=['absent']).returncode!=0
        assert generate(narrow,before=wide,widens=['value']).returncode!=0
        assert generate(narrow,before=narrow,widens=['value']).returncode!=0
        mismatch=fixture('signedness-change','unsigned long value; unsigned long token;')
        assert generate(mismatch,before=narrow,widens=['value']).returncode!=0
        for label,old_value,new_value in [('const','const unsigned','unsigned long'),
                ('volatile','unsigned','volatile unsigned long'),
                ('bool','_Bool','unsigned long'),
                ('enum','enum { A=0 }','unsigned long'),
                ('pointer','unsigned *','unsigned long')]:
            qualified=fixture('widen-'+label+'-old',old_value+' value; unsigned long token;')
            qualified_next=fixture('widen-'+label+'-new',new_value+' value; unsigned long token;')
            assert generate(qualified_next,before=qualified,widens=['value']).returncode!=0,label
        renamed_wide=fixture('renamed-wide','unsigned long token; unsigned long measurement;')
        assert generate(renamed_wide,widens=['value'],renames=['value=measurement']).returncode==0
        # A later field's range failure must not partially migrate an earlier
        # in-range field. Both are checked before the first target write.
        two_old=fixture('two-old','unsigned value; unsigned count; unsigned long token;')
        two_new=fixture('two-new','unsigned long value; unsigned long count; unsigned long token;')
        result=generate(two_new,before=two_old,reverse=True,widens=['value','count'])
        assert result.returncode==0,result.stderr
        subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/'reverse.bc','-o',work/'two.o'],check=True)
        subprocess.run(['cc','-shared',work/'two.o','-o',work/'two.so'],check=True)
        call=ctypes.CDLL(str(work/'two.so')).gm_migrate_reverse_generated
        call.argtypes,call.restype=migrate.argtypes,migrate.restype
        wide_source=ctypes.create_string_buffer((7).to_bytes(8,'little')+(1<<40).to_bytes(8,'little')+b'\xaa'*8,24)
        target=ctypes.create_string_buffer(b'\xff'*16,16)
        assert call(wide_source,24,target,16)==-22 and target.raw==b'\xff'*16
        # BTF spelling alone does not establish retained identity. An explicit
        # one-to-one declaration can retain equal-type fields through a rename
        # and reorder; reverse still projects CURRENT state.
        renamed = fixture('renamed', 'unsigned long handle; unsigned measurement;')
        assert generate(renamed,reverse=True).returncode != 0
        mappings=['value=measurement','token=handle']
        result=generate(renamed,reverse=True,renames=mappings)
        assert result.returncode==0,result.stderr
        renamed_plan=json.loads(result.stdout)
        assert renamed_plan['added']==[] and renamed_plan['reverse_projection']['omitted_fields']==[]
        assert {r['old_field']:r['new_field'] for r in renamed_plan['declared_renames']}=={
            'value':'measurement','token':'handle'}
        for mode in ['migration','reverse']:
            subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/(mode+'.bc'),
                            '-o',work/(mode+'-renamed.o')],check=True)
            subprocess.run(['cc','-shared',work/(mode+'-renamed.o'),'-o',work/(mode+'-renamed.so')],check=True)
        forward=ctypes.CDLL(str(work/'migration-renamed.so')).gm_migrate_generated
        backward=ctypes.CDLL(str(work/'reverse-renamed.so')).gm_migrate_reverse_generated
        for call in [forward,backward]:call.argtypes,call.restype=migrate.argtypes,migrate.restype
        evolved=ctypes.create_string_buffer(b'\xff'*16,16)
        restored=ctypes.create_string_buffer(b'\xff'*16,16)
        assert forward(before,16,evolved,16)==0
        assert evolved.raw==before.raw[8:16]+before.raw[:4]+b'\0'*4
        evolved[0]=b'\x81';evolved[8]=b'\xfe'
        assert backward(evolved,16,restored,16)==0
        assert restored.raw==b'\xfe'+before.raw[1:4]+b'\0'*4+b'\x81'+before.raw[9:16]
        # A spelling-only change is still a type-version change, even if all
        # byte offsets are equal. No field value or added default may be lost.
        renamed_same = fixture('renamed-same', 'unsigned measurement; unsigned long handle;')
        assert generate(renamed_same,renames=mappings).returncode==0
        for declarations in [[],['value=measurement'],['missing=measurement'],
                ['value=absent'],['value=value'],['value=measurement=other'],
                ['=measurement'],['value='],['value'],
                ['value=measurement','value=handle'],['value=handle','token=handle']]:
            assert generate(renamed,renames=declarations).returncode!=0,declarations
        assert generate(renamed,renames=mappings,defaults=['measurement=1']).returncode!=0
        changed_rename=fixture('renamed-width','unsigned long measurement; unsigned long handle;')
        assert generate(changed_rename,renames=mappings).returncode!=0
        old_still_present=fixture('old-still-present',
            'unsigned value; unsigned measurement; unsigned long token;')
        assert generate(old_still_present,renames=['value=measurement']).returncode!=0
        colliding=fixture('colliding-rename','unsigned token; unsigned long handle;')
        assert generate(colliding,renames=['value=token','token=handle']).returncode!=0
        # Defaults are semantic declarations, not inferred from BTF. Exercise
        # every supported integer width, signed minima and full unsigned range.
        declared = fixture('declared', 'unsigned value; unsigned long token; '
            'signed char small; unsigned short medium; signed int signed_value; '
            'unsigned long wide; long wide_signed; _Bool ready;')
        defaults = ['small=-128', 'medium=65535', 'signed_value=-2147483648',
                    'wide=18446744073709551615', 'wide_signed=-9223372036854775808', 'ready=1']
        result = generate(declared, reverse=True, defaults=defaults)
        assert result.returncode == 0, result.stderr
        declared_plan = json.loads(result.stdout)
        assert {row['field']:row['value'] for row in declared_plan['declared_defaults']} == {
            text.split('=')[0]:text.split('=')[1] for text in defaults}
        subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/'migration.bc',
                        '-o',work/'declared.o'],check=True)
        subprocess.run(['cc','-shared',work/'declared.o','-o',work/'declared.so'],check=True)
        declared_call=ctypes.CDLL(str(work/'declared.so')).gm_migrate_generated
        declared_call.argtypes,declared_call.restype=migrate.argtypes,migrate.restype
        class Declared(ctypes.Structure):
            _fields_=[('value',ctypes.c_uint),('token',ctypes.c_ulong),
                ('small',ctypes.c_byte),('medium',ctypes.c_ushort),
                ('signed_value',ctypes.c_int),('wide',ctypes.c_ulong),
                ('wide_signed',ctypes.c_long),('ready',ctypes.c_bool)]
        defaults_state=Declared()
        assert ctypes.sizeof(defaults_state)==declared_plan['new_size']
        assert declared_call(source,16,ctypes.byref(defaults_state),ctypes.sizeof(defaults_state))==0
        assert (defaults_state.small,defaults_state.medium,defaults_state.signed_value,
                defaults_state.wide,defaults_state.wide_signed,defaults_state.ready)==(
                    -128,65535,-2147483648,2**64-1,-2**63,True)
        assert bytes(defaults_state)[:4]==source.raw[:4] and bytes(defaults_state)[8:16]==source.raw[8:]
        for default in ['small=-129','small=128','medium=-1','medium=65536',
                        'signed_value=2147483648','signed_value=-2147483649',
                        'wide=18446744073709551616','wide=-1',
                        'wide_signed=-9223372036854775809','wide_signed=9223372036854775808','ready=2',
                        'ready=-1','ready=','ready=+1','ready=0x1','ready=1=2',
                        'value=1','missing=0']:
            refusal=generate(declared,defaults=[default])
            assert refusal.returncode!=0,default
        assert generate(declared,defaults=['ready=0','ready=1']).returncode!=0
        not_integer=fixture('not-integer','unsigned value; unsigned long token; '
                            'unsigned *pointer; unsigned array[2];')
        for default in ['pointer=0','array=1']:
            assert generate(not_integer,defaults=[default]).returncode!=0
        tagged_old = fixture('tagged-old',
            'unsigned value; unsigned long __attribute__((btf_type_tag("user"))) *token;')
        for tag in ('user', 'rcu'):
            tagged_new = fixture('tagged-'+tag,
                'unsigned value; unsigned long __attribute__((btf_type_tag("'+tag+'"))) *token; unsigned long added;')
            result = generate(tagged_new, before=tagged_old)
            if tag == 'user':
                assert result.returncode == 0, result.stderr
            else:
                assert result.returncode != 0 and 'changed field needs migration policy: token' in result.stderr
        manifest = work/'manifest.json'
        component = dict(id='struct:object', object_type='object', owned_type_version=plan['from'])
        manifest.write_text(json.dumps(dict(components=[component])))
        accepted = generate(new, manifest=manifest)
        assert accepted.returncode == 0 and json.loads(accepted.stdout)['component'] == 'struct:object'
        component['owned_type_version'] = plan['to']
        manifest.write_text(json.dumps(dict(components=[component])))
        assert generate(new, manifest=manifest).returncode != 0
    print('LLVM migration: retained-field forward/reverse, current-state projection, range checks, declared renames/integer defaults, refused changes and version binding: OK')


if __name__ == '__main__':
    main()
