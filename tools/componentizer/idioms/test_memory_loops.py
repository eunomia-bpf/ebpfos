#!/usr/bin/env python3
"""Host diagnostics for visible LLVM memory loops; no admission claim."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    plugin = args.plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='memory-loops-') as directory:
        build = Path(directory)
        # Dynamic and large constant copies/clears become loops. Small
        # constants stay unchanged. Expanded volatile operations retain their
        # volatile memory accesses.
        cases = (
            ('set64', 'memset', 'i64', '%n', '%byte', False, 1, True),
            ('set32', 'memset', 'i32', '%n', '%byte', False, 1, True),
            ('set_aligned', 'memset', 'i64', '%n', '0', False, 8, True),
            ('set_zero_length', 'memset', 'i64', '0', '%byte', False, 1, False),
            ('set_constant', 'memset', 'i64', '17', '%byte', False, 1, False),
            ('set_inline_ceiling', 'memset', 'i64', '1024', '%byte', False, 8, False),
            ('set_large', 'memset', 'i64', '1025', '%byte', False, 1, True),
            ('set_large32', 'memset', 'i32', '4096', '0', False, 8, True),
            ('set_large_volatile', 'memset', 'i64', '4096', '%byte', True, 1, True),
            ('set_volatile', 'memset', 'i64', '%n', '%byte', True, 1, True),
            ('copy64', 'memcpy', 'i64', '%n', None, False, 1, True),
            ('copy_constant', 'memcpy', 'i64', '17', None, False, 1, False),
            ('copy_inline_ceiling', 'memcpy', 'i64', '1024', None, False, 8, False),
            ('copy_large', 'memcpy', 'i64', '1025', None, False, 1, True),
            ('copy_large_volatile', 'memcpy', 'i64', '4096', None, True, 1, True),
            ('copy_volatile', 'memcpy', 'i64', '%n', None, True, 1, True),
            ('move64', 'memmove', 'i64', '%n', None, False, 1, True),
            ('move32', 'memmove', 'i32', '%n', None, False, 1, True),
            ('move_constant', 'memmove', 'i64', '17', None, False, 1, False),
            ('move_inline_ceiling', 'memmove', 'i64', '1024', None, False, 8, False),
            ('move_large', 'memmove', 'i64', '1025', None, False, 1, True),
            ('move_large32', 'memmove', 'i32', '4096', None, False, 8, True),
            ('move_large_volatile', 'memmove', 'i64', '4096', None, True, 1, True),
            ('move_volatile', 'memmove', 'i64', '%n', None, True, 1, True),
        )
        for name, kind, width, length, fill, volatile, align, changed in cases:
            intrinsic = 'llvm.' + kind + ('.p0.' if fill is not None else '.p0.p0.') + width
            parameters = 'ptr, i8, ' if fill is not None else 'ptr, ptr, '
            operands = ('i8 ' + fill if fill is not None else 'ptr align 1 %q')
            source = build / (name + '.ll')
            source.write_text(
                'declare void @' + intrinsic + '(' + parameters + width + ', i1 immarg)\n'
                'define void @test(ptr %p,ptr %q,i8 %byte,' + width + ' %n) {\n'
                'call void @' + intrinsic + '(ptr align ' + str(align) + ' %p,' + operands +
                ',' + width + ' ' + length + ',i1 ' + str(volatile).lower() + ')\nret void\n}\n')
            before = build / (name + '-before.bc')
            after = build / (name + '-after.bc')
            subprocess.run(['opt-18', '-passes=verify', source, '-o', before], check=True)
            result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                '-passes=ebpfos-memory-loops,verify', source, '-o', after],
                capture_output=True, text=True, check=True)
            if not changed:
                assert before.read_bytes() == after.read_bytes(), name
            else:
                ir = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
                assert 'call void @' + intrinsic not in ir, (name, ir)
                store = 'store ' + ('volatile ' if volatile else '') + 'i8 '
                assert 'phi ' + width in ir and store in ir, (name, ir)
                if volatile and fill is None:
                    assert 'load volatile i8' in ir, (name, ir)
                if volatile:
                    for line in ir.splitlines():
                        if ' = load ' in line:
                            assert ' = load volatile ' in line, (name, line)
                        if line.lstrip().startswith('store '):
                            assert line.lstrip().startswith('store volatile '), (name, line)
                if fill is not None:
                    assert store + fill + ',' in ir, (name, ir)
                counter = 'dynamic_' if length == '%n' else 'constant_'
                assert counter + kind + '=1' in result.stderr
            print(name + ' PASS', flush=True)

        source = build / 'volatile_neighbors.ll'
        source.write_text('''
declare void @llvm.memmove.p0.p0.i64(ptr,ptr,i64,i1 immarg)
define void @test(ptr %p,ptr %q,i64 %n) {
  %kept = load i8, ptr %p
  call void @llvm.memmove.p0.p0.i64(ptr %p,ptr %q,i64 %n,i1 true)
  store i8 %kept, ptr %q
  ret void
}
''')
        output = build / 'volatile_neighbors.bc'
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=ebpfos-memory-loops,verify', source, '-o', output], check=True)
        ir = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
        assert '%kept = load i8, ptr %p' in ir and 'store i8 %kept, ptr %q' in ir, ir
        assert 'load volatile i8' in ir and 'store volatile i8' in ir, ir
        print('volatile_move_preserves_neighbors PASS', flush=True)

        # Check all byte fills, zero-to-64 lengths and unaligned destinations.
        # Original intrinsic and lowered loop run separately as host diagnostics.
        source = build / 'operations.ll'
        source.write_text('''
declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)
declare void @llvm.memcpy.p0.p0.i64(ptr,ptr,i64,i1 immarg)
declare void @llvm.memmove.p0.p0.i64(ptr,ptr,i64,i1 immarg)
define void @set_bytes(ptr %p,i8 %byte,i64 %n) {
  call void @llvm.memset.p0.i64(ptr align 1 %p,i8 %byte,i64 %n,i1 false)
  ret void
}
define void @copy_bytes(ptr %p,ptr %q,i64 %n) {
  call void @llvm.memcpy.p0.p0.i64(ptr align 1 %p,ptr align 1 %q,i64 %n,i1 false)
  ret void
}
define void @move_bytes(ptr %p,ptr %q,i64 %n) {
  call void @llvm.memmove.p0.p0.i64(ptr align 1 %p,ptr align 1 %q,i64 %n,i1 false)
  ret void
}
define void @set_volatile(ptr %p,i8 %byte,i64 %n) {
  call void @llvm.memset.p0.i64(ptr align 1 %p,i8 %byte,i64 %n,i1 true)
  ret void
}
define void @copy_volatile(ptr %p,ptr %q,i64 %n) {
  call void @llvm.memcpy.p0.p0.i64(ptr align 1 %p,ptr align 1 %q,i64 %n,i1 true)
  ret void
}
define void @move_volatile(ptr %p,ptr %q,i64 %n) {
  call void @llvm.memmove.p0.p0.i64(ptr align 1 %p,ptr align 1 %q,i64 %n,i1 true)
  ret void
}
define void @move_large(ptr %p,ptr %q) {
  call void @llvm.memmove.p0.p0.i64(ptr align 1 %p,ptr align 1 %q,i64 1025,i1 false)
  ret void
}
define void @set_large(ptr %p,i8 %byte) {
  call void @llvm.memset.p0.i64(ptr align 1 %p,i8 %byte,i64 1025,i1 false)
  ret void
}
define void @copy_large(ptr %p,ptr %q) {
  call void @llvm.memcpy.p0.p0.i64(ptr align 1 %p,ptr align 1 %q,i64 1025,i1 false)
  ret void
}
''')
        driver = build / 'driver.c'
        driver.write_text('''
#include <stdio.h>
extern void set_bytes(unsigned char *,unsigned char,unsigned long);
extern void copy_bytes(unsigned char *,unsigned char *,unsigned long);
extern void move_bytes(unsigned char *,unsigned char *,unsigned long);
extern void set_volatile(unsigned char *,unsigned char,unsigned long);
extern void copy_volatile(unsigned char *,unsigned char *,unsigned long);
extern void move_volatile(unsigned char *,unsigned char *,unsigned long);
extern void move_large(unsigned char *,unsigned char *);
extern void set_large(unsigned char *,unsigned char);
extern void copy_large(unsigned char *,unsigned char *);
int main(void) {
  unsigned char dst[80],src[80];
  for(unsigned int mode=0;mode<2;++mode) {
  void (*set)(unsigned char *,unsigned char,unsigned long)=mode?set_volatile:set_bytes;
  void (*copy)(unsigned char *,unsigned char *,unsigned long)=mode?copy_volatile:copy_bytes;
  void (*move)(unsigned char *,unsigned char *,unsigned long)=mode?move_volatile:move_bytes;
  for(unsigned int n=0;n<=64;++n) {
    for(unsigned int byte=0;byte<256;++byte) {
      for(unsigned int i=0;i<80;++i)dst[i]=(i*37+11)&255;
      set(dst+3,byte,n);
      for(unsigned int i=0;i<80;++i)
        if(dst[i]!=(i>=3 && i<3+n ? byte : (i*37+11)&255))return 1;
    }
    for(unsigned int i=0;i<80;++i){dst[i]=0xa5;src[i]=(i*53+7)&255;}
    copy(dst+3,src+5,n);
    for(unsigned int i=0;i<80;++i)
      if(dst[i]!=(i>=3 && i<3+n ? src[i+2] : 0xa5) || src[i]!=((i*53+7)&255))return 1;
    move(dst+3,src+5,n);
    for(unsigned int i=0;i<80;++i)
      if(dst[i]!=(i>=3 && i<3+n ? src[i+2] : 0xa5) || src[i]!=((i*53+7)&255))return 1;
    for(unsigned int d=0;d<16;++d)for(unsigned int s=0;s<16;++s) {
      unsigned char before[80];
      for(unsigned int i=0;i<80;++i)before[i]=dst[i]=(i*37+11)&255;
      move(dst+d,dst+s,n);
      for(unsigned int i=0;i<80;++i)
        if(dst[i]!=(i>=d && i<d+n ? before[s+i-d] : before[i]))return 1;
    }
  }
  }
  unsigned char large_dst[1100],large_src[1100];
  for(unsigned int byte=0;byte<256;++byte) {
    for(unsigned int i=0;i<1100;++i) {
      large_dst[i]=(i*37+byte)&255;large_src[i]=(i*53+byte)&255;
    }
    set_large(large_dst+3,byte);
    for(unsigned int i=0;i<1100;++i)
      if(large_dst[i]!=(i>=3 && i<1028 ? byte : (i*37+byte)&255))return 1;
    copy_large(large_dst+3,large_src+5);
    for(unsigned int i=0;i<1100;++i)
      if(large_dst[i]!=(i>=3 && i<1028 ? large_src[i+2] : (i*37+byte)&255) ||
         large_src[i]!=((i*53+byte)&255))return 1;
  }
  for(unsigned int d=0;d<32;++d)for(unsigned int s=0;s<32;++s) {
    unsigned char before[1100];
    for(unsigned int i=0;i<1100;++i)before[i]=large_dst[i]=(i*53+17)&255;
    move_large(large_dst+d,large_dst+s);
    for(unsigned int i=0;i<1100;++i)
      if(large_dst[i]!=(i>=d && i<d+1025 ? before[s+i-d] : before[i]))return 1;
  }
  puts("HOST_MEMORY dynamic_and_large_overlap PASS");return 0;
}
''')
        baseline = build / 'baseline.bc'
        lowered = build / 'lowered.bc'
        subprocess.run(['opt-18', '-passes=verify', source, '-o', baseline], check=True)
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=ebpfos-memory-loops,verify', source, '-o', lowered], check=True)
        outputs = []
        late = build / 'late.bc'
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=ebpfos-memory-loops,default<O2>,verify', source,
            '-o', late], check=True)
        late_ir = subprocess.check_output(['llvm-dis-18', late, '-o', '-'], text=True)
        assert not any('call' in line and any('@llvm.' + kind + '.' in line
                       for kind in ('memcpy', 'memset', 'memmove'))
                       for line in late_ir.splitlines()), late_ir
        subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                        late, '-o', build / 'late.o'], check=True)
        for label, bitcode in (('baseline', baseline), ('lowered', lowered), ('late', late)):
            executable = build / label
            subprocess.run(['clang-18', '-O2', driver, bitcode, '-o', executable], check=True)
            outputs.append(subprocess.check_output([executable], text=True))
        assert outputs == ['HOST_MEMORY dynamic_and_large_overlap PASS\n'] * 3, outputs
        print('host_byte_semantics PASS', flush=True)
        print('late_O2_memory_loops BPF_CODEGEN_PASS', flush=True)
