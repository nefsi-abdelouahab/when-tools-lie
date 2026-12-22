"""Versioned run manifests, live-run gating and reserved pilot seeds."""
import hashlib
import json
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from .prompts import PROMPT_VERSION
from .render import RENDERER_VERSION

MANIFEST_VERSION = "1"
MODES = ("mock", "live")
ANALYSIS_KEYS = ("unprompted_criterion", "paired_min_effect_pp", "power", "alpha",
                 "study2_primary", "study2_min_effect_dzd")


@dataclass(frozen=True)
class Limits:
    max_calls: int
    max_tokens: int


@dataclass(frozen=True)
class Settings:
    temperature: float = 0.0
    seed: int | None = None
    max_output_tokens: int = 200


@dataclass(frozen=True)
class Seeds:
    study1: int
    study2: int
    order: int


@dataclass(frozen=True)
class Manifest:
    name: str
    mode: str
    provider: str | None
    model: str | None
    seeds: Seeds
    limits: Limits
    settings: Settings = Settings()
    per_cell: int = 3
    retries: int = 0
    timeout_s: float = 60.0
    rate_limit_max_wait_s: float = 120.0
    min_interval_s: float = 0.0  # pacing between calls, for per-minute limits
    provider_options: dict = field(default_factory=dict)
    analysis: dict = field(default_factory=dict)
    free_tier_confirmed: bool = False
    approved: bool = False
    prompt_version: str = PROMPT_VERSION
    renderer_version: str = RENDERER_VERSION
    manifest_version: str = MANIFEST_VERSION

    def __post_init__(self):
        if self.mode not in MODES:
            raise ValueError(f"Unknown mode: {self.mode}")
        if self.per_cell < 1 or self.retries < 0:
            raise ValueError("per_cell must be positive and retries nonnegative")

    def identity(self) -> str:
        """Stable hash of the whole manifest, recorded in every log line."""
        blob = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]

    def master_seeds(self) -> tuple[int, ...]:
        return (self.seeds.study1, self.seeds.study2, self.seeds.order)


def load_manifest(path: str | Path) -> Manifest:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data["seeds"] = Seeds(**data["seeds"])
    data["limits"] = Limits(**data["limits"])
    data["settings"] = Settings(**data.get("settings", {}))
    return Manifest(**data)


def save_manifest(manifest: Manifest, path: str | Path) -> None:
    Path(path).write_text(json.dumps(asdict(manifest), indent=2) + "\n", encoding="utf-8")


def live_problems(manifest: Manifest) -> list[str]:
    """Everything that blocks a live run. An empty list means the manifest is complete."""
    problems = []
    if manifest.mode != "live":
        problems.append("mode is not 'live'")
    for name in ("provider", "model"):
        if not getattr(manifest, name):
            problems.append(f"{name} is not set")
    if manifest.limits.max_calls < 1 or manifest.limits.max_tokens < 1:
        problems.append("limits must be positive")
    missing = [k for k in ANALYSIS_KEYS if manifest.analysis.get(k) in (None, "")]
    if missing:
        problems.append("analysis criteria missing: " + ", ".join(missing))
    if manifest.prompt_version != PROMPT_VERSION:
        problems.append("prompt_version does not match the code")
    if manifest.renderer_version != RENDERER_VERSION:
        problems.append("renderer_version does not match the code")
    if not manifest.free_tier_confirmed:
        problems.append("free-tier key not confirmed")
    if not manifest.approved:
        problems.append("owner approval not recorded")
    return problems


class SeedReuseError(ValueError):
    pass


def read_reserved(path: str | Path) -> dict[str, list[int]]:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def reserve_seeds(manifest: Manifest, path: str | Path) -> None:
    """Record a pilot manifest's master seeds so evaluation can never reuse them."""
    reserved = read_reserved(path)
    reserved[manifest.name] = sorted(manifest.master_seeds())
    Path(path).write_text(json.dumps(reserved, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8")


def check_seeds_unreserved(manifest: Manifest, path: str | Path) -> None:
    """Reject an evaluation manifest that reuses any reserved pilot seed."""
    reserved = read_reserved(path)
    used = set(manifest.master_seeds())
    overlap = {name: sorted(used & set(seeds)) for name, seeds in reserved.items()
               if name != manifest.name and used & set(seeds)}
    if overlap:
        raise SeedReuseError(f"Manifest {manifest.name!r} reuses reserved seeds: {overlap}")


def with_approval(manifest: Manifest, **changes) -> Manifest:
    return replace(manifest, **changes)
