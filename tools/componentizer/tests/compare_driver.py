"""Compare a retained pre-move frontend with the compiler library and driver.

This is a host diagnostic. Compiler and kernel execution are separate checks.
"""
import argparse
import ast
import csv
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]


def normalized_python(text):
    tree = ast.parse(text)
    class Commands(ast.NodeTransformer):
        def visit_List(self, node):
            self.generic_visit(node)
            if len(node.elts) < 2:
                return node
            path = node.elts[1]
            if isinstance(path, ast.Call) and isinstance(path.func, ast.Name) and path.func.id == 'str':
                path = path.args[0]
            if not isinstance(path, ast.BinOp) or not isinstance(path.op, ast.Div) or not isinstance(path.right, ast.Constant):
                return node
            value = path.right.value
            if not isinstance(value, str):
                return node
            if value == 'tools/compiler.py' and len(node.elts) >= 4:
                area, operation = node.elts[2:4]
                tail = node.elts[4:]
            elif value.startswith('tools/componentizer/'):
                relative = Path(value).relative_to('tools/componentizer')
                if len(relative.parts) != 2:
                    return node
                manifest = ROOT/'tools/componentizer'/relative.parts[0]/'commands.json'
                if not manifest.exists():
                    return node
                entries = json.loads(manifest.read_text())
                matches = [key for key, item in entries.items() if item['source'] == relative.parts[1]]
                if len(matches) != 1:
                    return node
                area, operation = ast.Constant(relative.parts[0].replace('_', '-')), ast.Constant(matches[0])
                tail = node.elts[2:]
            else:
                return node
            return ast.List(elts=[ast.Constant('__compiler__'), path.left, area, operation, *tail], ctx=ast.Load())
    tree = Commands().visit(tree)
    body = []
    for node in tree.body:
        if isinstance(node, ast.If) and '__main__' in ast.unparse(node.test):
            if any(isinstance(item, ast.FunctionDef) and item.name == 'main' for item in tree.body):
                continue
            node = ast.FunctionDef(name='main', args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]), body=node.body, decorator_list=[], type_params=[])
        body.append(node)
    tree.body = body
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == 'main':
            node.args.args = []
            node.args.defaults = []
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'parse_args' and len(node.args) == 1 and isinstance(node.args[0], ast.Name) and node.args[0].id == 'argv':
            node.args = []
    return ast.dump(tree, include_attributes=False)


def compare(before, area):
    folder = ROOT/'tools/componentizer'/area
    rows = []
    for operation, entry in json.loads((folder/'commands.json').read_text()).items():
        if entry['kind'] == 'binary':
            continue
        source = (folder/entry['source']).resolve()
        original = before/source.relative_to(ROOT)
        old, new = original.read_text(), source.read_text()
        if entry['kind'] == 'python':
            identical = normalized_python(old) == normalized_python(new)
        else:
            old = old.split('\n', 1)[1] if old.startswith('#!') else old
            new = new.split('compiler_command() {\n', 1)[1].rsplit('\n}', 1)[0]
            old = re.sub(r'^exec sh (.+) "\$@"$', r'. \1\ncompiler_command "$@"', old, flags=re.M)
            identical = old.rstrip() == new.rstrip()
        rows.append(dict(area=area, command=operation, unchanged_implementation=int(identical)))
        if not identical:
            raise ValueError(f'implementation changed: {source}')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--area', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    rows = compare(args.before, args.area)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(f'{args.area}: {len(rows)} implementations unchanged')


if __name__ == '__main__':
    main()
