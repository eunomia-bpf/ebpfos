import unittest
from masked_blake_state_review import review_masked,review_blake
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'p-asm-files'))
from blake_review import expected_case


def masked_rows(corrupt=False):
    result=[]
    for mode in range(2):
        for seed in range(512):
            state=bytearray((seed*13+i*29+(seed>>8))&255 for i in range(40))
            state[36]=seed&255
            words=[int.from_bytes(state[i:i+8],'little') for i in range(0,40,8)]
            packet=int.from_bytes(bytes((seed*7+i*31)&255 for i in range(8)),'little')
            guard=0xfedcba9876543210^seed
            values=[*words,packet,*words,*words,packet,guard,guard,0,0,seed&256,seed,mode,*([0]*16)]
            if corrupt and (mode,seed)==(1,256):values[8]^=1<<32 # Intermediate byte20.
            result.append(f'CASE {mode} {seed} 0 0 '+' '.join(map(str,values)))
    return '\n'.join(result)


class StateReview(unittest.TestCase):
    def test_agreement_does_not_hide_unrelated_record_write(self):
        text=masked_rows(True)
        with self.assertRaisesRegex(ValueError,'retained record byte'):review_masked(text,text)

    def test_incomplete_input_bank_is_rejected(self):
        text='\n'.join(masked_rows().splitlines()[:-1])
        with self.assertRaisesRegex(ValueError,'missing'):review_masked(text,text)

    def test_independent_blake_oracle_rejects_matching_wrong_source(self):
        rows=[]
        for mode in range(2):
            for seed in range(512):
                words=[0,0,*expected_case(seed+512*mode)]
                if (mode,seed)==(0,0):words[-1]^=1
                rows.append(f'CASE {mode} {seed} '+' '.join(map(str,words)))
        text='\n'.join(rows)
        with self.assertRaisesRegex(ValueError,'integer oracle: 0/0'):review_blake(text,text)


if __name__=='__main__':unittest.main()
