#!/usr/bin/env python3
"""Name the published role whose upstream-JIT native code the image places.

The role set authenticates each member's artifact, but the runtime image only
records the continuation manifest: without the native bytes being placed as
`rx` code there is nothing upstream-verified for the successor to enter, and
execution stays in the interpreter whatever the manifest says.

Placement takes one artifact at a time, so this emits the arguments for the
published member and refuses a set with more than one.  Refusing is the point:
silently placing the first member of several would leave the rest recorded as
published while only one of them could ever execute.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--members", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    members = json.loads(pathlib.Path(args.members).read_bytes())
    if not isinstance(members, list) or not members:
        raise SystemExit("published role set names no member")
    if len(members) > 1:
        raise SystemExit(
            "image placement takes one native artifact and the set has %d; "
            "wire multi-role placement before publishing them" % len(members))
    member = members[0]
    for key in ("artifact", "request", "binding"):
        if not pathlib.Path(member[key]).is_file():
            raise SystemExit("published role %s is absent" % key)
    pathlib.Path(args.output).write_text(
        "--upstream-jit-artifact %s --upstream-jit-request %s "
        "--upstream-jit-binding %s\n"
        % (member["artifact"], member["request"], member["binding"]))
    print("EBPFOS_SUCCESSOR_ROLE_NATIVE role=%s artifact=%s"
          % (member["component_identity"][:23], member["artifact"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
