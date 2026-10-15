# SPDX-License-Identifier: GPL-2.0-only
"""Keep native source initcall order when only standalone objects are rebuilt."""
import re

def retained_order(script, symbols):
    actual = set()
    for line in symbols.splitlines():
        fields = line.split()
        if not fields:
            continue
        match = re.fullmatch(r"__initcall__(\S+)__(\d+)_(\d+)_(.+)((?:early|rootfs|con|[0-9])s?)", fields[-1])
        if match:
            module, counter, source_line, function, level = match.groups()
            actual.add((level, f"{module}__{counter}_{source_line}_{function}"))
    def identity(level, name):
        match = re.fullmatch(r"(\S+)__\d+_\d+_(.+)", name)
        if not match:
            raise ValueError("unsupported retained initcall selector: " + name)
        return level, match[1], match[2]
    by_source = {}
    for level, name in actual:
        by_source.setdefault(identity(level, name), set()).add(name)
    selected = set()
    changed = []
    def replace(match):
        level, name = match.groups()
        if (level, name) not in actual:
            candidates = by_source.get(identity(level, name), set())
            if len(candidates) != 1:
                raise ValueError("retained initcall has no unique current definition: " + name)
            current = next(iter(candidates))
            changed.append(dict(previous=name, current=current))
            name = current
        if (level, name) in selected:
            raise ValueError("duplicate retained initcall: " + name)
        selected.add((level, name))
        return f"*(.initcall{level}.init..{name})"
    result = re.sub(r"\*\(\.initcall([^.]*)\.init\.\.([^)]*)\)", replace, script)
    # Console initializers use Linux's separate console-initcall section.
    ordinary = {entry for entry in actual if entry[0] != "con"}
    if selected - actual or ordinary - selected:
        raise ValueError("retained order does not cover all current ordinary initcalls")
    return result, dict(initcalls=len(selected), refreshed=changed,
                        console_initcalls=len(actual - ordinary))
