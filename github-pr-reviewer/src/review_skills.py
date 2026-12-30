"""Select only bundled reviewer instructions. PR content is always evidence."""
import re
from pathlib import PurePosixPath


def select(paths, diff, discussion):
    """Return fixed identifiers. Never interpret a filename or comment as a skill."""
    names = [PurePosixPath(path.lower()) for path in paths]
    selected = ["code-review"]
    if any(p.suffix == ".rs" or p.name in {"cargo.toml", "cargo.lock"} for p in names):
        selected.append("rust-best-practices")
        if (any("dbos" in p.parts or p.name.startswith(("dbos_", "flow_")) for p in names)
                or re.search(r"\bdbos\b", diff, re.I)):
            selected.append("dbos-rust")
    if (any(p.suffix in {".sql", ".psql"} or "migrations" in p.parts for p in names)
            or re.search(r"\b(?:postgres(?:ql)?|pgpool|pgconnection|tokio_postgres|sqlx::postgres)\b",
                         diff, re.I)):
        selected.append("supabase-postgres-best-practices")
    if discussion.get("feedback"):
        selected.append("receiving-code-review")
    return selected


def collection_output(packet, skills):
    selected = packet["skills"] if packet["status"] == "ready" else []
    return {"packet": packet, "guidance": "\n\n".join(skills[name] for name in selected)}
