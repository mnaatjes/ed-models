"""TypeScript interface and enum extractor emitting canonical ed-models IR JSON."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

KNOWN_INT_FIELDS = {
    "count",
    "id",
    "marketid",
    "systemaddress",
    "bodyid",
    "suitid",
    "loadoutid",
    "weaponid",
    "missionid",
    "wondays",
    "tier",
    "rank",
    "level",
    "boostused",
    "total",
    "amount",
    "cost",
    "price",
    "bounty",
    "reward",
    "score",
    "progress",
    "size",
    "capacity",
    "wasted",
    "reputation",
    "remainingports",
    "population",
    "allocated",
    "standard",
}


@dataclass(slots=True)
class FieldSpec:
    name: str
    type_annotation: str
    is_optional: bool
    default_value: str | None = "None"
    docstring: str | None = None


@dataclass(slots=True)
class DataclassSpec:
    name: str
    category: str
    module: str
    parent_class: str | None
    docstring: str | None
    fields: list[FieldSpec] = field(default_factory=list)
    nested_classes: list[DataclassSpec] = field(default_factory=list)


@dataclass(slots=True)
class EnumSpec:
    name: str
    docstring: str | None
    members: list[list[str]]  # [python_name, raw_value]


def to_snake_case(name: str) -> str:
    """Convert PascalCase or camelCase to snake_case."""
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1)
    return s2.lower()


def clean_docstring(raw_doc: str | None) -> str | None:
    """Clean JSDoc comment into a single-line Python docstring."""
    if not raw_doc:
        return None
    lines = []
    for line in raw_doc.splitlines():
        line = re.sub(r"^\s*\* ? ?", "", line).strip()
        if line and not line.startswith("@"):
            lines.append(line)
    if not lines:
        return None
    text = " ".join(lines).strip()
    return text.replace('"""', "'''").replace('"', "'")


def extract_enums_from_ts(content: str) -> list[EnumSpec]:
    """Extract string union types from TypeScript type definitions."""
    enums: list[EnumSpec] = []
    pattern = r"(?:/\*\*([^*]*\*(?:[^/*][^*]*\*)*)/)?\s*export\s+type\s+(\w+)\s*=\s*([^;]+);"
    for match in re.finditer(pattern, content):
        doc = clean_docstring(match.group(1))
        name = match.group(2)
        body = match.group(3).strip()
        literals = re.findall(r'"([^"]+)"', body)
        if literals:
            members: list[list[str]] = []
            for lit in literals:
                safe_name = re.sub(r"[^a-zA-Z0-9_]", "_", lit)
                if safe_name and safe_name[0].isdigit():
                    safe_name = f"VALUE_{safe_name}"
                member_id = re.sub(r"(?<!^)(?=[A-Z])", "_", safe_name).upper()
                member_id = re.sub(r"__+", "_", member_id).strip("_") or "UNKNOWN"
                members.append([member_id, lit])
            enums.append(EnumSpec(name=name, docstring=doc, members=members))
    return enums


def extract_interfaces(content: str) -> list[tuple[str, str | None, str | None, str]]:
    """Extract TypeScript interfaces: (name, extends, doc, body)."""
    pattern = (
        r"(?:/\*\*([^*]*\*(?:[^/*][^*]*\*)*)/)?\s*"
        r"export\s+interface\s+(\w+)(?:\s+extends\s+([^{]+))?\s*\{"
    )
    interfaces = []
    for m in re.finditer(pattern, content):
        start = m.end()
        depth = 1
        pos = start
        while pos < len(content) and depth > 0:
            if content[pos] == "{":
                depth += 1
            elif content[pos] == "}":
                depth -= 1
            pos += 1
        body = content[start : pos - 1]
        doc = clean_docstring(m.group(1))
        name = m.group(2)
        extends = m.group(3).strip() if m.group(3) else None
        interfaces.append((name, extends, doc, body))
    return interfaces


def parse_interface_statements(body: str) -> list[str]:
    """Split interface body into statements respecting nested brackets and braces."""
    cleaned = re.sub(r"//.*$", "", body, flags=re.MULTILINE)
    statements: list[str] = []
    current: list[str] = []
    depth = 0
    in_comment = False
    i = 0
    while i < len(cleaned):
        char = cleaned[i]
        if cleaned[i : i + 2] == "/*":
            in_comment = True
            current.append("/*")
            i += 2
            continue
        if cleaned[i : i + 2] == "*/" and in_comment:
            in_comment = False
            current.append("*/")
            i += 2
            continue
        if in_comment:
            current.append(char)
            i += 1
            continue
        if char in "{[(":
            depth += 1
            current.append(char)
        elif char in "}])":
            depth -= 1
            current.append(char)
        elif char in (";", ",") and depth == 0:
            stmt = "".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
        else:
            current.append(char)
        i += 1
    if current and "".join(current).strip():
        statements.append("".join(current).strip())
    return statements


class TsExtractor:
    """Extracts TypeScript event interfaces into canonical IR JSON."""

    def __init__(self, source_dir: Path) -> None:
        self.source_dir = source_dir
        self.known_enums: set[str] = set()
        self.known_types: set[str] = set()
        self.enums: list[EnumSpec] = []

    def _scan_types(self) -> None:
        types_dir = self.source_dir / "types"
        if types_dir.is_dir():
            for ts_path in sorted(types_dir.glob("*.ts")):
                content = ts_path.read_text(encoding="utf-8")
                for e in extract_enums_from_ts(content):
                    self.known_enums.add(e.name)
                    self.enums.append(e)
                for name, _, _, _ in extract_interfaces(content):
                    self.known_types.add(name)
        self.known_types.add("PowerState")
        for ts_path in sorted(self.source_dir.rglob("*.ts")):
            if "types" in ts_path.parts:
                continue
            content = ts_path.read_text(encoding="utf-8")
            for e in extract_enums_from_ts(content):
                self.known_enums.add(e.name)
            for name, _, _, _ in extract_interfaces(content):
                self.known_types.add(name)

    def _map_ts_type(
        self,
        ts_type: str,
        field_name: str,
        parent_name: str,
        hoisted: list[DataclassSpec],
    ) -> str:
        ts_type = ts_type.strip()
        if ts_type == "never" or ts_type == "any":
            return "Any"
        if "number, number, number" in ts_type or (field_name == "StarPos" and "[" in ts_type):
            return "tuple[float, float, float]"
        if "Parents" in field_name or "Exclude<BodyType" in ts_type:
            return "list[dict[str, int]]"
        if ts_type in ("string | number", "number | string"):
            return "str | int | float"
        if ts_type == "GuiFocus":
            return "int"

        array_match = re.match(r"^(?:Array<(.+)>|(.+)\[\])$", ts_type, flags=re.DOTALL)
        if array_match:
            inner = (array_match.group(1) or array_match.group(2)).strip()
            mapped = self._map_ts_type(inner, f"{field_name}Item", parent_name, hoisted)
            return f"list[{mapped}]"

        if ts_type.startswith("{") and ts_type.endswith("}"):
            nested_name = f"{parent_name}{field_name}"
            nested_fields = self._parse_fields(ts_type[1:-1].strip(), nested_name, hoisted)
            hoisted.append(
                DataclassSpec(
                    name=nested_name,
                    category="",
                    module="",
                    parent_class=None,
                    docstring=f"Nested value object for {parent_name}.{field_name}.",
                    fields=nested_fields,
                )
            )
            return nested_name

        record_match = re.match(r"^Record<string,\s*(.+)>$", ts_type, flags=re.DOTALL)
        if record_match:
            val_type = self._map_ts_type(
                record_match.group(1), f"{field_name}Value", parent_name, hoisted
            )
            return f"dict[str, {val_type}]"

        if ts_type in ("string", "string | null"):
            return "str"
        if ts_type == "boolean":
            return "bool"
        if ts_type in ("number", "number | bigint", "ID"):
            lower_name = field_name.lower()
            if any(term in lower_name for term in KNOWN_INT_FIELDS):
                return "int"
            if any(
                term in lower_name for term in ("dist", "fuel", "mass", "radius", "temp", "speed")
            ):
                return "float"
            return "int | float"
        if ts_type in self.known_enums:
            return "str"
        if ts_type in self.known_types:
            return "dict[str, Any] | Any"
        if ('"' in ts_type and "|" in ts_type) or re.match(r'^"[^"]+"$', ts_type):
            return "str"
        return "Any"

    def _parse_fields(
        self,
        body: str,
        parent_name: str,
        hoisted: list[DataclassSpec],
    ) -> list[FieldSpec]:
        fields: list[FieldSpec] = []
        for stmt in parse_interface_statements(body):
            doc_match = re.search(r"/\*\*([^*]*\*(?:[^/*][^*]*\*)*)/\s*", stmt)
            doc = clean_docstring(doc_match.group(1)) if doc_match else None
            code = re.sub(r"/\*\*([^*]*\*(?:[^/*][^*]*\*)*)/\s*", "", stmt).strip()
            m = re.match(r"^(\w+)(\??)\s*:\s*(.+)$", code, flags=re.DOTALL)
            if not m:
                continue
            fname = m.group(1)
            is_opt = m.group(2) == "?"
            raw_type = m.group(3).strip()
            if fname in ("timestamp", "event") and parent_name not in (
                "ConflictFaction",
                "MicroResource",
            ):
                continue
            py_type = self._map_ts_type(raw_type, fname, parent_name, hoisted)
            fields.append(
                FieldSpec(
                    name=fname,
                    type_annotation=f"{py_type} | None",
                    is_optional=is_opt,
                    default_value="None",
                    docstring=doc,
                )
            )
        return fields

    def extract(self, source_id: str, rules_path: Path, repo_root: Path) -> dict[str, Any]:
        """Extract all TypeScript event models into canonical IR dictionary."""
        self._scan_types()
        models: list[dict[str, Any]] = []
        seen_names: set[str] = set()
        ts_files = sorted(p for p in self.source_dir.rglob("*.ts") if "types" not in p.parts)

        tree_hasher = hashlib.sha256()
        for ts_path in ts_files:
            content = ts_path.read_text(encoding="utf-8")
            tree_hasher.update(str(ts_path.relative_to(self.source_dir)).encode("utf-8"))
            tree_hasher.update(content.encode("utf-8"))
            cat_name = ts_path.parent.name
            mod_name = to_snake_case(ts_path.stem)
            for name, extends, doc, body in extract_interfaces(content):
                if name in seen_names:
                    continue
                seen_names.add(name)
                hoisted: list[DataclassSpec] = []
                fields = self._parse_fields(body, name, hoisted)
                parent = "JournalEvent" if extends and "JournalEvent" in extends else None
                spec = DataclassSpec(
                    name=name,
                    category=cat_name,
                    module=mod_name,
                    parent_class=parent,
                    docstring=doc,
                    fields=fields,
                    nested_classes=hoisted,
                )
                models.append(asdict(spec))

        rules_sha = hashlib.sha256(rules_path.read_bytes()).hexdigest()
        return {
            "schema_version": "1.0",
            "source_id": source_id,
            "source_type": "ts_ast",
            "generator": "ed-ts-extractor==0.1.0",
            "input_fingerprints": {
                str(rules_path.relative_to(repo_root)): f"sha256:{rules_sha}",
                "upstream_tree": f"sha256:{tree_hasher.hexdigest()}",
            },
            "models": sorted(models, key=lambda m: (m["category"], m["name"])),
            "enums": [asdict(e) for e in sorted(self.enums, key=lambda e: e.name)],
            "catalogs": {},
        }


def run_build(repo_root: Path, source_id: str) -> Path:
    """Resolve source config from rules/sources.yaml and write data/derived IR JSON."""
    rules_path = repo_root / "rules" / "sources.yaml"
    cfg = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    source_cfg = cfg["sources"][source_id]
    if not source_cfg.get("enabled", True):
        raise RuntimeError(f"Source '{source_id}' is disabled in rules/sources.yaml")

    staged = repo_root / source_cfg["staged_path"]
    fallback = Path(source_cfg["fallback_local_path"])
    source_dir = staged if staged.is_dir() else fallback
    if not source_dir.is_dir():
        raise FileNotFoundError(
            f"Neither staged_path ({staged}) nor fallback_local_path ({fallback}) exists."
        )

    ir = TsExtractor(source_dir).extract(source_id, rules_path, repo_root)
    out_path = repo_root / source_cfg["output_ir"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ir, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path
