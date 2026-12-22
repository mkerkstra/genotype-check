"""Run every check that GitHub runs, in the same order.

Run: uv run python scripts/check.py          (only looks)
     uv run python scripts/check.py --fix    (also fixes style problems)
"""

import subprocess
import sys


def main() -> None:
    """Run each tool, keep going if one fails, and fail at the end if any did."""
    fix = "--fix" in sys.argv[1:]
    checks = {
        "Lint": ["ruff", "check", *(["--fix"] if fix else [])],
        "Format": ["ruff", "format", *([] if fix else ["--check"])],
        "Types": ["mypy"],
        "Tests": ["pytest", "-q"],
    }
    failed = []
    for name, command in checks.items():
        print(f"\n== {name}: {' '.join(command)}", flush=True)
        if subprocess.run([sys.executable, "-m", *command], check=False).returncode:
            failed.append(name)
    if failed:
        sys.exit(f"\nFAILED: {', '.join(failed)}")
    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
