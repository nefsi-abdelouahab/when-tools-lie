"""Credential loading for live runs. Keys are never returned in errors or logs."""
import os
import re
import subprocess
from pathlib import Path

ENV_FILE = ".env"
_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$")


class CredentialError(RuntimeError):
    pass


def parse_env_file(path: Path) -> dict[str, str]:
    """Accept only NAME=value lines; every other line is ignored."""
    values = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        match = _LINE.match(raw.strip())
        if match and match.group(2):
            values[match.group(1)] = match.group(2).strip().strip('"').strip("'")
    return values


def _git(root: Path, *args: str) -> int:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                              check=False).returncode
    except OSError:
        return -1


def env_file_problems(root: Path) -> list[str]:
    """The .env file must be ignored by Git and never tracked."""
    if not (root / ENV_FILE).exists():
        return []
    problems = []
    if _git(root, "check-ignore", "-q", ENV_FILE) != 0:
        problems.append(".env is not ignored by Git")
    if _git(root, "ls-files", "--error-unmatch", ENV_FILE) == 0:
        problems.append(".env is tracked by Git")
    return problems


def load_credential(name: str, root: Path) -> str:
    """Environment first, then the git-ignored .env. Errors name the variable only."""
    problems = env_file_problems(root)
    if problems:
        raise CredentialError("Live run refused: " + "; ".join(problems))
    value = os.environ.get(name)
    if not value and (root / ENV_FILE).exists():
        value = parse_env_file(root / ENV_FILE).get(name)
    if not value:
        raise CredentialError(f"Missing credential: {name}")
    return value


def load_credential_pool(name: str, root: Path) -> list[str]:
    """NAME, then NAME_1..NAME_n in numeric order, from the environment and the
    git-ignored .env (environment wins per variable). Duplicates are dropped.
    Errors name the variable only."""
    problems = env_file_problems(root)
    if problems:
        raise CredentialError("Live run refused: " + "; ".join(problems))
    values = parse_env_file(root / ENV_FILE) if (root / ENV_FILE).exists() else {}
    values.update({k: v for k, v in os.environ.items() if v})
    numbered = re.compile(rf"^{re.escape(name)}_(\d+)$")
    names = [name] + sorted((k for k in values if numbered.match(k)),
                            key=lambda k: int(numbered.match(k).group(1)))
    keys = list(dict.fromkeys(values[k] for k in names if values.get(k)))
    if not keys:
        raise CredentialError(f"Missing credential: {name} or {name}_1..n")
    return keys
