"""Read and validate credential vectors through unmodified CPython's os API.

This provided client is an application-level transfer test, not a production
authorization service. All returned vectors, including their ordering, matter.
"""
import os
import sys

requests = int(sys.argv[1])
expected = list(range(4097))
for _ in range(requests):
    actual = os.getgroups()
    if actual != expected:
        raise RuntimeError('credential vector differs from installed groups')
print(requests, len(actual), sum(actual))
