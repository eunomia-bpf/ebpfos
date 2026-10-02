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
        if not matches:
            raise ValueError(f"expected BTF struct {struct_name}, found none")
        variants = []
        for type_id in matches:
            kind, lines = self.types[type_id]
            size = int(re.search(r"\bsize=(\d+)", kind)[1])
            members = []
            for line in lines:
                match = re.match(r"\s*'([^']+)' type_id=(\d+) bits_offset=(\d+)", line)
                if not match:
                    continue
                member, member_type, offset = match[1], int(match[2]), int(match[3])
                if not self.types[member_type][0].startswith("PTR "):
                    members.append((member, offset, None))
                    continue
                proto_id = self.referenced(member_type)
                proto, args = self.types[proto_id]
                if not proto.startswith("FUNC_PROTO "):
                    members.append((member, offset, None))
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
                members.append((member, offset, (self.name(ret), tuple(arg_types))))
            variants.append((size, members))
        if any(variant != variants[0] for variant in variants[1:]):
            raise ValueError(f"conflicting BTF struct {struct_name} definitions")
        return [dict(name=name, slot=offset // 64, result=proto[0],
                     args=list(proto[1]))
                for name, offset, proto in variants[0][1]
                if proto is not None and (selected is None or name in selected)]
