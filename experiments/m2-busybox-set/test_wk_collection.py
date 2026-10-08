#!/usr/bin/env python3
"""Controls for observed guest-output failures; no kernel fixtures."""
import base64
import gzip
import io
import json
import tarfile
import unittest
from wk_collection import decode_serial, read_results, merge_result, SHUTDOWN


def payload():
    buffer=io.BytesIO()
    with tarfile.open(fileobj=buffer,mode='w') as archive:
        for name,data in [('7.json',json.dumps(dict(rc=0,global_functions=2)).encode()),
                          ('7.verifier',b"Func#1 ('leaf') is safe for any args that match its prototype\n")]:
            member=tarfile.TarInfo('./'+name);member.size=len(data)
            archive.addfile(member,io.BytesIO(data))
    return gzip.compress(buffer.getvalue())


class CollectionTests(unittest.TestCase):
    def test_saved_original_and_recovery_copy_must_agree(self):
        rows={}; original=read_results(payload())[7]
        merge_result(rows,7,original)
        merge_result(rows,7,read_results(payload())[7])
        self.assertEqual(len(rows),1)
        with self.assertRaises(ValueError):merge_result(rows,7,dict(original,rc=1))

    def test_shutdown_printk_interleaving_preserves_original_payload(self):
        data=payload(); encoded=base64.b64encode(data).decode()
        text='WK_RESULTS_BEGIN\n'+encoded[:17]+SHUTDOWN+'\n'+encoded[17:]+'\nWK_RESULTS_END\nWK_COMPLETE\n'
        recovered,removed=decode_serial(text)
        self.assertEqual(recovered,data);self.assertEqual(removed,1)

    def test_a_corrupt_payload_cannot_be_repaired_into_evidence(self):
        data=bytearray(payload());data[-5]^=1
        text='WK_RESULTS_BEGIN\n'+base64.b64encode(data).decode()+'\nWK_RESULTS_END\nWK_COMPLETE\n'
        with self.assertRaises(OSError):decode_serial(text)

    def test_missing_stdout_is_recorded_without_discarding_verifier_log(self):
        result=read_results(payload())[7]
        self.assertEqual(result['rc'],0)
        self.assertEqual(result['diagnostic_gaps'],['libbpf'])
        self.assertEqual(result['libbpf_log'],'')
        self.assertIn("('leaf')",result['verifier_log'])

    def test_incomplete_guest_cannot_be_collected(self):
        with self.assertRaises(ValueError):decode_serial('WK_RESULTS_BEGIN\n')


if __name__=='__main__':unittest.main()
