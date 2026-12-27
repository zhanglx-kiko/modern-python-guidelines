"""Exercise the actual Windows YAML block under pwsh with the Actions runner footer."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from tools._common import REPO_ROOT

# Simulate earlier native commands with controlled exit codes to exercise the
# workflow branch. The real mixed-input CLI is run by the workflow itself.
_STUB = """
import sys
from pathlib import Path
stage, stop, code = sys.argv[1:4]
with Path(__file__).with_name('calls').open('a',encoding='ascii') as log:
    print(stage,file=log)
sys.exit(int(code) if stop == stage else 0)
"""
_FOOTER = r"if ((Test-Path -LiteralPath variable:\LASTEXITCODE)) { exit $LASTEXITCODE }"


def main() -> None:
    workflow = (REPO_ROOT / ".github/workflows/verify.yml").read_text(encoding="utf-8")
    block = (
        workflow.split("Run read-only verification suite (Windows)\n", 1)[1]
        .split("        run: |\n", 1)[1]
        .split("\n      - name:", 1)[0]
    )
    body = textwrap.dedent(block).replace(
        "${{ matrix.python-version }}", sys.version.split()[0]
    )
    stages = (
        "uv lock",
        "uv sync",
        "& $venvPy -m tools.generate",
        "& $venvPy -m tools.check_diagnostics",
        "& $venvPy -m tools.verify",
        "& $venvPy -m examples.replenishment",
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        stub = root / "native.py"
        stub.write_text(_STUB, encoding="utf-8")
        script = root / "runner.ps1"
        calls = root / "calls"
        python = sys.executable.replace("'", "''")
        for stop, code in [
            (-1, 2),
            *((i, 17) for i in range(5)),
            (5, 0),
            (5, 1),
            (5, 2),
            (5, 3),
            (5, 19),
        ]:
            calls.write_bytes(b"")
            run = body.replace("'target/ci-venv/Scripts/python.exe'", f"'{python}'")
            for index, command in enumerate(stages):
                if run.count(command) != 1:
                    raise RuntimeError(f"unexpected step layout for {command}")
                if index == 5 and stop == -1:
                    continue
                run = run.replace(
                    command,
                    f"& '{python}' '{str(stub).replace(chr(39), chr(39) * 2)}' {index} {stop} {code}",
                )
            script.write_text(
                "$ErrorActionPreference = 'stop'\n" + run + "\n" + _FOOTER + "\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(script)],
                cwd=REPO_ROOT,
                capture_output=True,
                timeout=30,
            )
            if stop == -1 or (stop == 5 and code == 3):
                expected = 0
            elif stop == 5:
                expected = 1
            else:
                expected = code
            sequence = calls.read_text(encoding="ascii").splitlines()
            if result.returncode != expected or sequence != [
                str(n) for n in range(5 if stop == -1 else stop + 1)
            ]:
                raise RuntimeError(
                    f"stage={stop} input={code} exit={result.returncode} calls={sequence}"
                )
            print(f"{stages[stop]} input={code} exit={result.returncode}")


if __name__ == "__main__":
    main()
