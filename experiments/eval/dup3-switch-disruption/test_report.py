import unittest
from report import simultaneous

class ProgressIntervals(unittest.TestCase):
 def test_all_peers_are_required(self):
  self.assertEqual(simultaneous([[(0,10)],[(2,8)],[(11,20)]]),[])
 def test_full_request_can_be_inside_a_gap(self):
  self.assertEqual(simultaneous([[(0,100)],[(1,99)],[(2,98)]]),[(2,98)])
 def test_progress_boundaries_are_not_erased(self):
  self.assertEqual(simultaneous([[(0,5),(5,10)],[(0,10)],[(0,10)]]),[(0,5),(5,10)])
 def test_touching_endpoints_do_not_overlap(self):
  self.assertEqual(simultaneous([[(0,5)],[(5,10)],[(0,10)]]),[])

if __name__=='__main__':unittest.main()
