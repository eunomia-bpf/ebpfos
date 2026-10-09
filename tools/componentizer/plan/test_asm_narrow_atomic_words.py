#!/usr/bin/env python3
"""A source atomic access establishes a scalar word, never an invented span."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class AtomicWords(unittest.TestCase):
    def lower(self,body):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'input.ll').write_text('target triple="x86_64-pc-linux-gnu"\n'+body)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-lower,verify','-S',p/'input.ll','-o',p/'output.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (p/'output.ll').read_text()
    def source(self,bits,access,following=False,offset=None,intervening=''):
        offset=bits//8-1 if offset is None else offset
        update='call void asm sideeffect "lock orb ${1:b},$0", "=*m,iq,*m,~{flags}"(ptr elementtype(i8) %byte,i32 1,ptr elementtype(i8) %byte)'
        return f'''define void @probe(ptr %p,ptr %other) {{
%byte=getelementptr i8,ptr %p,i64 {offset}
{access if not following else ''}
{update}
{intervening}
{access if following else ''}
ret void
}}
'''
    def test_atomic_reads_before_and_guaranteed_after(self):
        for bits in (32,64):
            for access in (f'%old=atomicrmw xor ptr %p,i{bits} 17 seq_cst,align {bits//8}',
                    f'%old=cmpxchg ptr %p,i{bits} 0,i{bits} 17 seq_cst seq_cst,align {bits//8}'):
                for following in (False,True):
                    with self.subTest(bits=bits,following=following,access=access):
                        out=self.lower(self.source(bits,access,following))
                        self.assertNotIn('"lock orb',out)
                        self.assertIn('atomicrmw volatile or',out)
                        self.assertIn('i32 16777216',out)
    def test_plain_gep_uses_the_original_load_or_store(self):
        for access in ('%old=load volatile i64,ptr %p,align 8','store i64 0,ptr %p,align 8'):
            for offset in (0,3,4,7):
                self.assertNotIn('"lock orb',self.lower(self.source(64,access,offset=offset)))
        # A byte outside the actual access cannot borrow its word proof.
        self.assertIn('"lock orb',self.lower(self.source(64,'%old=load volatile i64,ptr %p,align 8',offset=8)))

    def test_negative_constant_offsets_keep_the_same_word(self):
        access='%word=getelementptr i8,ptr %p,i64 -8\n%old=atomicrmw xor ptr %word,i64 17 seq_cst,align 8'
        out=self.lower(self.source(64,access,offset=-1))
        self.assertNotIn('"lock orb',out)
        self.assertIn('i64 -4',out)
        self.assertIn('i32 16777216',out)
        self.assertIn('"lock orb',self.lower(self.source(64,access,offset=-9)))

    def test_no_fact_from_unaligned_unrelated_or_pointer_atomics(self):
        for access in ('%old=atomicrmw xor ptr %p,i64 17 seq_cst,align 1',
                '%old=atomicrmw xor ptr %other,i64 17 seq_cst,align 8',
                '%old=cmpxchg ptr %p,ptr null,ptr %other seq_cst seq_cst,align 8'):
            self.assertIn('"lock orb',self.lower(self.source(64,access)))
        access='%old=atomicrmw xor ptr %p,i32 17 seq_cst,align 4'
        self.assertIn('"lock orb',self.lower(self.source(32,access,offset=4)))
    def test_following_write_or_bypass_cannot_initialize_neighbors(self):
        access='%old=cmpxchg ptr %p,i64 0,i64 17 seq_cst seq_cst,align 8'
        body=self.source(64,access,True,intervening='store i64 0,ptr %p,align 8')
        self.assertIn('"lock orb',self.lower(body))
        body=self.source(64,access,True).replace(access,f'br i1 true,label %skip,label %read\nread:\n{access}\nbr label %skip\nskip:')
        self.assertIn('"lock orb',self.lower(body))

if __name__=='__main__':unittest.main()
