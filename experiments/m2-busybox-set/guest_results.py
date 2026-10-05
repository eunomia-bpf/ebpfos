"""Read installed providers from execution logs; no compiler dependencies."""

import re


def enabled_from_log(log, candidates=None):
    # printk can split ENABLED records; the final provider summary supplies
    # the same names independently. Check against the observed total.
    enabled = set(re.findall(r"(?m)^COMPOSED_ENABLED symbol=(\S+)", log))
    enabled.update(name for name, provider in re.findall(
        r"(?m)^COMPOSED_PROVIDER symbol=(\S+)[^\n]*?\bprovider=(\d+)\b", log)
        if int(provider))
    results = re.findall(
        r"(?m)^COMPOSED_RESULT\b[^\n]*\bsubstituted=(\d+)\b", log)
    if not results or len(enabled) != int(results[-1]):
        raise ValueError("guest provider list does not match substituted count")
    if candidates is not None and enabled - set(candidates):
        raise ValueError("guest enabled objects outside the reported selection")
    return enabled
