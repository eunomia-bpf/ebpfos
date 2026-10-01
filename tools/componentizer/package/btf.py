"""Small reader for bpftool's raw BTF dump, used by the package generator."""

import re


class BTF:
    def __init__(self, raw):
        self.types = {}
        current = None
        for line in raw.splitlines():
            match = re.match(r"^\[(\d+)\] (.*)$", line)
            if match:
                current = int(match[1])
                self.types[current] = (match[2], [])
            elif current is not None:
                self.types[current][1].append(line)

    def referenced(self, type_id):
        match = re.search(r"\btype_id=(\d+)", self.types[type_id][0])
        if not match:
            raise ValueError(f"BTF type {type_id} has no referenced type")
        return int(match[1])

    def name(self, type_id):
        if not type_id:
            return "void"
        kind = self.types[type_id][0]
        if kind.startswith(("CONST ", "VOLATILE ", "RESTRICT ", "TYPE_TAG ")):
            return self.name(self.referenced(type_id))
        if kind.startswith("PTR "):
            return self.name(self.referenced(type_id)) + "*"
        match = re.match(r"(?:STRUCT|UNION|ENUM|ENUM64|FWD|TYPEDEF|INT) '([^']+)'", kind)
        if match:
            return match[1]
        raise ValueError(f"unsupported BTF type {type_id}: {kind}")

    def ops(self, struct_name, selected=None):
        matches = [type_id for type_id, (kind, _) in self.types.items()
                   if kind.startswith(f"STRUCT '{struct_name}' ")]
        if len(matches) != 1:
            raise ValueError(f"expected one BTF struct {struct_name}, found {len(matches)}")
        members = []
        for line in self.types[matches[0]][1]:
            match = re.match(r"\s*'([^']+)' type_id=(\d+) bits_offset=(\d+)", line)
            if not match:
                continue
            member, type_id, offset = match[1], int(match[2]), int(match[3])
            if selected is not None and member not in selected:
                continue
            if not self.types[type_id][0].startswith("PTR "):
                continue
            proto_id = self.referenced(type_id)
            proto, args = self.types[proto_id]
            if not proto.startswith("FUNC_PROTO "):
                continue
            if offset % 64:
                raise ValueError(f"{struct_name}.{member} is not pointer aligned")
            ret = int(re.search(r"ret_type_id=(\d+)", proto)[1])
            arg_types = []
            for arg in args:
                found = re.search(r"type_id=(\d+)", arg)
                if not found:
                    raise ValueError(f"unrecognized BTF argument {arg}")
                arg_types.append(self.name(int(found[1])))
            members.append(dict(name=member, slot=offset // 64,
                                result=self.name(ret), args=arg_types))
        return members
