"""Known-answer, version-marker and state-corruption controls for native runs."""
import csv
import io
import unittest
from runtime.native.native_prandom import PrandomReference,VECTORS


class PrandomOracle(unittest.TestCase):
    def reference(self):
        rows=[['prandom',i,seed,iteration,value,100+i,200+i,300+i,400+i]
              for i,(seed,iteration,value) in enumerate(VECTORS)]
        for i in range(16):
            rows += [['prandom-batch',i,11,22,33,44],
                     ['cost','prandom_u32_state',i,65536,100000,987654321]]
        text=io.StringIO();csv.writer(text).writerows(rows)
        return rows,PrandomReference(text.getvalue())

    def test_marker_changes_output_and_preserves_reference_state(self):
        rows,reference=self.reference()
        for generation in range(6):
            for i,row in enumerate(rows[:8]):
                changed=list(map(str,row));changed[4]=str(int(changed[4])^generation)
                reference.check_case(changed,generation,i)

    def test_wrong_marker_is_refused(self):
        rows,reference=self.reference()
        with self.assertRaises(AssertionError):reference.check_case(list(map(str,rows[0])),1,0)

    def test_case_state_corruption_is_refused(self):
        rows,reference=self.reference();row=list(map(str,rows[0]));row[5]='101'
        with self.assertRaises(AssertionError):reference.check_case(row,0,0)

    def test_batch_state_corruption_is_refused(self):
        _,reference=self.reference()
        with self.assertRaises(AssertionError):reference.check_batch(['prandom-batch','0','11','22','33','45'],0)

    def test_incomplete_and_inconsistent_baselines_are_refused(self):
        rows,_=self.reference()
        for broken in [rows[:-1],rows[:9]+[rows[9][:-1]+[1]]+rows[10:]]:
            text=io.StringIO();csv.writer(text).writerows(broken)
            with self.assertRaises(AssertionError):PrandomReference(text.getvalue())


if __name__=='__main__':unittest.main()
