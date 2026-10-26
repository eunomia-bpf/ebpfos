"""Batch scheduling retains saved selections and never consumes a small tail."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import scope_follow


class FollowBatchTests(unittest.TestCase):
    def run_case(self, minimum, available, *, saved=False):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as folder:
            root=Path(folder);raw=root/'raw';report=root/'A-follow';raw.mkdir()
            saved_folder=raw/'ready-verification/A-follow-0000'
            if saved:
                saved_folder.mkdir(parents=True)
                (saved_folder/'selection.jsonl.gz').write_bytes(gzip.compress(
                    ''.join(json.dumps(dict(id=i))+'\n' for i in available).encode()))
            argv=['scope_follow.py','--raw',str(raw),'--work',str(root/'work'),
                  '--source',str(root/'source'),'--report',str(report),
                  '--build',str(root/'build'),'--kernel-build',str(root/'kernel'),
                  '--option','A','--max-batches','1']
            if minimum is not None:argv+=['--minimum-ready',str(minimum)]
            launched=[]
            def run(command,**unused):
                selection=Path(command[command.index('--selection')+1])
                with gzip.open(selection,'rt') as stream:chosen=[json.loads(line)['id'] for line in stream]
                launched.append(chosen)
                rows=[dict(id=i,function='f'+str(i),rc=0,verification='admitted',own_body_verdict='admitted')for i in chosen]
                (saved_folder/'functions.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r)+'\n' for r in rows).encode()))
                scope_follow.packed(saved_folder/'summary.json.gz',dict(programs=len(rows),own_body_admitted=len(rows),complete_loads=len(rows),verification=dict(reused=0,fresh_verdicts=len(rows))))
                return type('Exit',(),dict(returncode=0))()
            def finish(_):
                scope_follow.packed(raw/'measurement.json.gz',dict(complete=True))
            with patch.object(sys,'argv',argv),patch.object(scope_follow,'ready_objects',return_value=available),patch.object(scope_follow.subprocess,'run',side_effect=run),patch.object(scope_follow.time,'sleep',side_effect=finish):
                scope_follow.main()
            state=json.loads(gzip.decompress((raw/'ready-verification/A-follow/follow.json.gz').read_bytes()))
            return launched,state,saved_folder.exists()

    def test_small_new_selection_waits_without_consuming_ids(self):
        launched,state,selection=self.run_case(32,[4,7])
        self.assertEqual(launched,[])
        self.assertEqual(state['state'],'complete')
        self.assertFalse(selection)

    def test_full_new_batch_starts(self):
        launched,_,_=self.run_case(32,list(range(32)))
        self.assertEqual(launched,[list(range(32))])

    def test_saved_small_selection_resumes(self):
        launched,_,_=self.run_case(32,[4,7],saved=True)
        self.assertEqual(launched,[[4,7]])

    def test_default_threshold_behavior_is_retained(self):
        launched,_,_=self.run_case(None,[4])
        self.assertEqual(launched,[[4]])


if __name__=='__main__':unittest.main()
