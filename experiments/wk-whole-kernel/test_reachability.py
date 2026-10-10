import unittest

from reachability import Reachability
from run import reachable


class SourceReachability(unittest.TestCase):
    def compare(self, graph):
        reach = Reachability(graph)
        for root in [*graph, 'unavailable']:
            with self.subTest(root=root):
                self.assertEqual(reach(root), reachable(root, graph))
        return reach

    def test_recursive_components_preserve_external_and_indirect_edges(self):
        graph = {name: dict(callees=edges, indirect=indirect)
                 for name, edges, indirect in [
                     ('entry', 'left,leaf', '0'),
                     ('left', 'right,external', '0'),
                     ('right', 'left,next', '1'),
                     ('next', 'last', '0'),
                     ('last', 'next,leaf,other_external', '0'),
                     ('leaf', '', '0'),
                     ('self', 'self', '0')]}
        reach = self.compare(graph)
        self.assertIs(reach('left'), reach('right'))
        self.assertIs(reach('next'), reach('last'))
        self.assertEqual(sorted(reach.recursive_components), [2, 2])

    def test_deep_graph_does_not_depend_on_python_recursion_limit(self):
        graph = {str(n): dict(callees=str(n+1) if n < 2500 else '2499,absent',
                             indirect=str(int(n == 2500)))
                 for n in range(2501)}
        reach = Reachability(graph)
        for root in ('0', '2498', '2499', '2500', 'absent'):
            self.assertEqual(reach(root), reachable(root, graph))


if __name__ == '__main__':
    unittest.main()
