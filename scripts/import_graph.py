"""Read a HarmonyOS *_dependency_graph.txt locally. Print module statistics as JSON."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def module_id(record):
    """Group file records by package. Keep bundle namespaces and scoped names."""
    path = record.replace("\\", "/")
    if path.startswith("@bundle:"):
        parts = path[8:].split("/")
        if len(parts) < 2 or not all(parts[:2]):
            raise ValueError("invalid bundle record: " + record)
        return "/".join(parts[:2])
    if path.startswith("@normalized:"):
        fields = path.split("&")
        if len(fields) < 4 or not fields[3]:
            raise ValueError("invalid normalized record: " + record)
        path = fields[3]
    elif path.startswith("@package:"):
        path = re.split(r"(?:^|/)(?:pkg|node)_modules/", path[9:])[-1]
    elif "&" in path and not re.search(r"[/@:]", path.split("&", 1)[0]):
        path = path.split("&")[1]
    if not path:
        raise ValueError("empty package path")
    if path.startswith(("/", "./", "../")) or re.match(r"^[A-Za-z]:/", path):
        # No package boundary is known. In particular, a drive letter isn't a module.
        return path
    parts = path.split("/")
    if path.startswith("@") and ":" not in parts[0]:
        if parts[0] == "@" or len(parts) < 2 or not parts[1]:
            raise ValueError("missing scoped package name: " + record)
        return "/".join(parts[:2])
    return parts[0]


def components(graph):
    """Iterative Kosaraju traversal, including targets with no outgoing edges."""
    reverse = defaultdict(list)
    for source, targets in graph.items():
        for target in targets:
            reverse[target].append(source)
    order, seen = [], set()
    for root in graph:
        if root in seen:
            continue
        stack = [(root, False)]
        while stack:
            node, finished = stack.pop()
            if finished:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((child, False) for child in graph.get(node, ()))
    seen.clear()
    for root in reversed(order):
        if root in seen:
            continue
        group, stack = [], [root]
        while stack:
            node = stack.pop()
            if node not in seen:
                group.append(node)
                seen.add(node)
                stack.extend(reverse[node])
        if len(group) > 1:
            yield sorted(group)


def analyze(lines):
    nodes, modules, edges = set(), set(), {}
    expected = current = None
    in_dependencies = False
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("Node:"):
            if current is not None and not in_dependencies:
                raise ValueError(f"line {number}: missing Dependencies block")
            current, in_dependencies = None, False
            if not line:
                continue
        if line.startswith("===") and not nodes:
            continue
        if current and not in_dependencies:
            if line.startswith("File:"):
                continue
            if line == "Dependencies:":
                in_dependencies = True
                continue
        count = re.fullmatch(r"Total nodes:\s*(\d+)", line, re.I)
        if count:
            if expected is not None or nodes:
                raise ValueError("multiple headers, separate the captures")
            expected = int(count[1])
            continue
        if line.startswith("Node:"):
            current = line[5:].strip()
            if not current or current in nodes:
                raise ValueError(f"line {number}: missing or duplicate node")
            nodes.add(current)
            modules.add(module_id(current))
            continue
        dep = re.fullmatch(r"(\[static\]|\[dynamic\]|->)\s+(.+)", line)
        if not in_dependencies or not dep:
            raise ValueError(f"line {number}: unknown record or missing source node")
        prefix, sep, suffix = dep[2].rpartition("(specifier:")
        if sep and not suffix.endswith(")"):
            raise ValueError(f"line {number}: incomplete specifier")
        target = (prefix if sep else suffix).strip()
        source_id, target_id = module_id(current), module_id(target)
        modules.add(target_id)
        if source_id != target_id:
            kind = "dynamic" if dep[1] == "[dynamic]" else "static"
            edges.setdefault((source_id, target_id, kind), number)
    if current is not None and not in_dependencies:
        raise ValueError("missing final Dependencies block")
    if not nodes or (expected is not None and expected != len(nodes)):
        raise ValueError(f"expected {expected or 'one or more'} nodes, parsed {len(nodes)}")
    static, combined = defaultdict(set), defaultdict(set)
    incoming = Counter()
    for source, target, kind in edges:
        combined[source].add(target)
        if kind == "static":
            static[source].add(target)
            incoming[target] += 1
    return {
        "file_nodes": len(nodes), "declared_nodes": expected, "module_count": len(modules),
        "static_components": sorted(components(static)),
        "components_including_dynamic": sorted(components(combined)),
        "modules": [{"id": key, "static_in": incoming[key], "static_out": len(static.get(key, ()))}
                    for key in sorted(modules, key=lambda m: (-incoming[m], m))],
        "edges": [{"from": s, "to": t, "kind": k, "example_line": edges[s, t, k]}
                  for s, t, k in sorted(edges)],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8-sig") as stream:
            print(json.dumps(analyze(stream), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
