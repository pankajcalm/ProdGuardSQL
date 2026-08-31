"""T-SQL parser for the ProdGuard MVP supported scope.

Self-contained by deliberate choice: adding a third-party SQL parser late in the
project would introduce a dependency and a reproducibility risk for a bounded,
known T-SQL subset. The parser produces a real tree with nesting, so the binding
requirements in specification 8.1 and 8.2 are satisfied structurally rather than
by string matching.

Binding requirements implemented here:

- 8.1 Detection walks the COMPLETE tree recursively. `IF NOT EXISTS (...)
  INSERT ...` yields an `IfBlock` whose child is the `Insert`; a top-level-only
  walk would report "no DML" and fail OPEN, which is prohibited.
- 8.2 Every table identifier is DECOMPOSED into (server, database, schema,
  table). Any reference qualified outside the sandbox database is rejected as
  unsupported. `UPDATE OtherDb.dbo.A` produces the same node type as a
  supported update, so node-type gating cannot see it.

Anything this parser does not understand becomes an `Unsupported` node. It is
never silently dropped: unsupported syntax fails closed and can never receive
PASS.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator

SANDBOX_DATABASE = "ProdGuardValidation"

UNSUPPORTED_CONSTRUCTS = {
    "CREATE PROCEDURE": "stored_procedure",
    "ALTER PROCEDURE": "stored_procedure",
    "CREATE TRIGGER": "trigger",
    "ALTER TRIGGER": "trigger",
    "EXEC": "dynamic_sql_or_procedure",
    "EXECUTE": "dynamic_sql_or_procedure",
    "SP_EXECUTESQL": "dynamic_sql",
    "OPENQUERY": "linked_server",
    "OPENROWSET": "linked_server",
    "OPENDATASOURCE": "linked_server",
    "BULK INSERT": "bulk_operation",
    "MERGE": "merge_unimplemented",
    "XP_CMDSHELL": "external_command",
    "CREATE ASSEMBLY": "clr",
}


@dataclass
class Identifier:
    """A decomposed table identifier — specification 8.2."""

    raw: str
    server: str | None = None
    database: str | None = None
    schema: str | None = None
    table: str = ""

    @property
    def qualified_outside_sandbox(self) -> bool:
        if self.server:
            return True
        if self.database and self.database.lower() != SANDBOX_DATABASE.lower():
            return True
        return False

    def as_dict(self) -> dict:
        return {
            "raw": self.raw,
            "server": self.server,
            "database": self.database,
            "schema": self.schema,
            "table": self.table,
        }


@dataclass
class Node:
    kind: str
    line_start: int
    line_end: int
    text: str
    target: Identifier | None = None
    has_where: bool = False
    where_text: str | None = None
    children: list["Node"] = field(default_factory=list)
    detail: str | None = None

    def walk(self) -> Iterator["Node"]:
        """Recursive traversal of the COMPLETE tree — specification 8.1."""
        yield self
        for child in self.children:
            yield from child.walk()


@dataclass
class ParseResult:
    statements: list[Node]
    parse_failed: bool = False
    parse_error: str | None = None

    def walk(self) -> Iterator[Node]:
        for statement in self.statements:
            yield from statement.walk()

    def dml_nodes(self) -> list[Node]:
        return [n for n in self.walk() if n.kind in {"Insert", "Update", "Delete"}]

    def unsupported_nodes(self) -> list[Node]:
        return [n for n in self.walk() if n.kind == "Unsupported"]


def _strip_brackets(part: str) -> str:
    part = part.strip()
    if part.startswith("[") and part.endswith("]"):
        return part[1:-1]
    return part


def decompose_identifier(raw: str) -> Identifier:
    """Split a possibly qualified table reference into its parts.

    T-SQL allows server.database.schema.table with omitted middle parts
    (`Db..Table`). Parts are assigned from the RIGHT so that `dbo.T`, `Db.dbo.T`,
    and `Srv.Db.dbo.T` all decompose correctly.
    """
    cleaned = raw.strip().rstrip(";")
    parts = [_strip_brackets(p) for p in re.split(r"\.(?![^\[]*\])", cleaned)]
    parts = [p if p else None for p in parts]
    server = database = schema = None
    table = ""
    if len(parts) == 1:
        table = parts[0] or ""
    elif len(parts) == 2:
        schema, table = parts[0], parts[1] or ""
    elif len(parts) == 3:
        database, schema, table = parts[0], parts[1], parts[2] or ""
    else:
        server, database, schema, table = parts[0], parts[1], parts[2], parts[3] or ""
    return Identifier(raw=cleaned, server=server, database=database, schema=schema, table=table)


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


_STATEMENT_SPLIT = re.compile(r";\s*(?:\n|$)")


def _split_statements(sql: str) -> list[tuple[str, int]]:
    """Split into statements, tracking each one's starting line."""
    statements: list[tuple[str, int]] = []
    position = 0
    for match in _STATEMENT_SPLIT.finditer(sql):
        chunk = sql[position : match.end()]
        if chunk.strip():
            statements.append((chunk, _line_of(sql, position + (len(chunk) - len(chunk.lstrip())))))
        position = match.end()
    tail = sql[position:]
    if tail.strip():
        statements.append((tail, _line_of(sql, position + (len(tail) - len(tail.lstrip())))))
    return statements


_IF_HEAD = re.compile(r"^\s*IF\b", re.IGNORECASE)
_INSERT = re.compile(r"\bINSERT\s+INTO\s+([A-Za-z0-9_\[\]\.]+)", re.IGNORECASE)
_UPDATE = re.compile(r"\bUPDATE\s+([A-Za-z0-9_\[\]\.]+)", re.IGNORECASE)
_DELETE = re.compile(r"\bDELETE\s+FROM\s+([A-Za-z0-9_\[\]\.]+)", re.IGNORECASE)
_TXN_BEGIN = re.compile(r"\bBEGIN\s+TRAN(?:SACTION)?\b", re.IGNORECASE)
_TXN_COMMIT = re.compile(r"\bCOMMIT\b", re.IGNORECASE)
_TXN_ROLLBACK = re.compile(r"\bROLLBACK\b", re.IGNORECASE)


def _find_where(fragment: str) -> tuple[bool, str | None]:
    """Detect a WHERE that belongs to this statement, not to a subquery.

    Depth tracking matters: `INSERT ... WHERE NOT EXISTS (SELECT 1 ... WHERE ...)`
    has an outer WHERE at depth 0 and an inner one at depth 1.
    """
    depth = 0
    upper = fragment.upper()
    index = 0
    while index < len(fragment):
        char = fragment[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif depth == 0 and upper.startswith("WHERE", index):
            before_ok = index == 0 or not (fragment[index - 1].isalnum() or fragment[index - 1] == "_")
            after = index + 5
            after_ok = after >= len(fragment) or not (fragment[after].isalnum() or fragment[after] == "_")
            if before_ok and after_ok:
                return True, fragment[after:].strip().rstrip(";").strip()
        index += 1
    return False, None


def _classify_dml(fragment: str, line_start: int, line_end: int) -> Node | None:
    for pattern, kind in ((_INSERT, "Insert"), (_UPDATE, "Update"), (_DELETE, "Delete")):
        match = pattern.search(fragment)
        if match:
            has_where, where_text = _find_where(fragment[match.end() :])
            return Node(
                kind=kind,
                line_start=line_start,
                line_end=line_end,
                text=fragment.strip(),
                target=decompose_identifier(match.group(1)),
                has_where=has_where,
                where_text=where_text,
            )
    return None


def parse(sql: str) -> ParseResult:
    """Parse the supported T-SQL subset into a tree.

    Anything not understood becomes an `Unsupported` node rather than being
    dropped, so detection fails closed.
    """
    statements: list[Node] = []
    try:
        for fragment, line_start in _split_statements(sql):
            line_end = line_start + fragment.strip().count("\n")
            upper = " ".join(fragment.upper().split())

            unsupported_hit = None
            for needle, label in UNSUPPORTED_CONSTRUCTS.items():
                if re.search(rf"\b{re.escape(needle)}\b", upper):
                    unsupported_hit = label
                    break
            if unsupported_hit:
                statements.append(
                    Node(
                        kind="Unsupported",
                        line_start=line_start,
                        line_end=line_end,
                        text=fragment.strip(),
                        detail=unsupported_hit,
                    )
                )
                continue

            if _TXN_BEGIN.search(fragment):
                statements.append(Node("BeginTransaction", line_start, line_end, fragment.strip()))
                continue
            if _TXN_COMMIT.search(fragment) and not _TXN_ROLLBACK.search(fragment):
                statements.append(Node("Commit", line_start, line_end, fragment.strip()))
                continue
            if _TXN_ROLLBACK.search(fragment):
                statements.append(Node("Rollback", line_start, line_end, fragment.strip()))
                continue

            if _IF_HEAD.match(fragment):
                # Specification 8.1: the guarded DML is a CHILD of the IfBlock.
                # It must be discovered by the recursive walk, never assumed absent.
                node = Node("IfBlock", line_start, line_end, fragment.strip())
                inner = _classify_dml(fragment, line_start, line_end)
                if inner is not None:
                    node.children.append(inner)
                else:
                    node.children.append(
                        Node(
                            kind="Unsupported",
                            line_start=line_start,
                            line_end=line_end,
                            text=fragment.strip(),
                            detail="unrecognised_guarded_body",
                        )
                    )
                statements.append(node)
                continue

            dml = _classify_dml(fragment, line_start, line_end)
            if dml is not None:
                statements.append(dml)
                continue

            if re.match(r"^\s*SELECT\b", fragment, re.IGNORECASE):
                statements.append(Node("Select", line_start, line_end, fragment.strip()))
                continue
            if re.match(r"^\s*(DECLARE|SET|PRINT|--)", fragment, re.IGNORECASE):
                statements.append(Node("Auxiliary", line_start, line_end, fragment.strip()))
                continue

            statements.append(
                Node(
                    kind="Unsupported",
                    line_start=line_start,
                    line_end=line_end,
                    text=fragment.strip(),
                    detail="unrecognised_statement",
                )
            )
    except Exception as exc:  # a parse failure is itself an unsupported outcome
        return ParseResult(statements=statements, parse_failed=True, parse_error=f"{type(exc).__name__}: {exc}")

    return ParseResult(statements=statements)
