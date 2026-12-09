#!/usr/bin/env python3
"""
Integration test: Hook -> Policy check -> Audit log chain.

Verifies components work together, not just individually.
"""

import json
import subprocess
import sys
import tempfile
import os
from pathlib import Path

# Get the repo root (parent of tests directory)
REPO_ROOT = Path(__file__).resolve().parent.parent


def test_hook_to_audit_chain():
    """Test: blocked tool call gets logged to audit."""
    tool_call = {
        "tool": "bash",
        "input": {"command": "rm -rf /"}
    }
    hook_script = REPO_ROOT / "02-hooks" / "claude" / "pre_tool_call.py"

    # The hook logs to Path.home() / ".claude" / "hook_audit.log", so point HOME at a
    # temp dir to keep the test off the real audit log.
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run(
            [sys.executable, str(hook_script)],
            input=json.dumps(tool_call),
            capture_output=True,
            text=True,
            env={**os.environ, "HOME": home},
        )

        assert result.returncode == 2, f"Expected block (exit 2), got {result.returncode}. stderr: {result.stderr}"
        assert "BLOCKED" in result.stdout or "BLOCKED" in result.stderr, f"Expected BLOCKED message. stdout: {result.stdout}, stderr: {result.stderr}"

        audit_log = Path(home) / ".claude" / "hook_audit.log"
        assert audit_log.exists(), "Audit log should be created"
        entries = [json.loads(line) for line in audit_log.read_text().splitlines() if line.strip()]
        blocked_entries = [e for e in entries if e.get("event") == "blocked"]
        assert blocked_entries, f"Should have a blocked entry. Entries: {entries}"


if __name__ == "__main__":
    test_hook_to_audit_chain()
