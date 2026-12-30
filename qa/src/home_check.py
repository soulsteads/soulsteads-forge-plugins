"""Exercise the documented Agent Home create flow using a private disposable fixture."""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from run_record import require

from suite import digest


def homes(path, checkout, scope):
    revision = scope["builds"].get("home", "")
    require(
        checkout and re.fullmatch("[0-9a-f]{40}", revision),
        "Supply --checkout and the approved builds.home Git commit",
    )
    roles = scope["roles"]
    require(
        roles.get("worker") == "worker" and roles.get("reviewer") == "reviewer",
        "Use the worker and reviewer fixture identities",
    )
    with tempfile.TemporaryDirectory(prefix="qa-", dir=path) as temp:
        root = Path(temp)
        code = root / "source"
        env = {
            "HOME": temp,
            "TMPDIR": temp,
            "LANG": "C.UTF-8",
            "PATH": os.environ["PATH"],
            "GIT_TERMINAL_PROMPT": "0",
            "PYTHONNOUSERSITE": "1",
        }

        def run(*argv, cwd=root):
            return subprocess.run(
                argv,
                cwd=cwd,
                env=env,
                timeout=60,
                capture_output=True,
                stdin=subprocess.DEVNULL,
                text=True,
                check=True,
            ).stdout.strip()

        require(
            (checkout / ".git").exists(), "Use the trusted local Agent Home checkout"
        )
        run(
            "git",
            "clone",
            "--quiet",
            "--no-checkout",
            "--no-hardlinks",
            "--",
            checkout.resolve(),
            code,
        )
        run("git", "checkout", "--detach", revision, cwd=code)
        require(
            run("git", "rev-parse", "HEAD", cwd=code) == revision, "Unexpected build"
        )
        result = {}
        for identity in ("worker", "reviewer"):
            target = root / ".soulsteads" / "home" / "agents" / identity
            created = run(
                sys.executable,
                "-B",
                "-m",
                "soulsteads",
                "create",
                identity,
                "--runtime",
                "opencode",
                "--no-skills",
                cwd=code,
            )
            require(target.is_dir() and not target.is_symlink(), "Check created Home")
            files = run("git", "ls-files", cwd=target).splitlines()
            tracked = {}
            for name in ("AGENTS.md", "SOUL.md", "USER.md"):
                file = target / name
                if (
                    name in files
                    and file.is_file()
                    and not file.is_symlink()
                    and os.access(file, os.R_OK | os.W_OK)
                ):
                    tracked[name] = digest(file.read_bytes())
            result[identity] = {
                "identity": identity,
                "build": revision,
                "path_matches": created == str(target),
                "tracked_editable_files": tracked,
                "match": created == str(target) and len(tracked) == 3,
            }
        return result
