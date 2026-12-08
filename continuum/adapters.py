"""Source-bound custom objective and policy adapter contract (0.6).

Local researcher modules run in the trusted local process; this is NOT an
adversarial sandbox (Wave 07 containment is required before running untrusted
third-party code). Every adapter file is read once as bounded regular bytes,
hashed with SHA-256, compiled from those exact bytes (eliminating TOCTOU drift),
and bound into the study's evaluator digest and ledger source records.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import os
from pathlib import Path
import re
import stat
from typing import Callable

from . import numerical


MAX_ADAPTER_BYTES = 256 * 1024
CUSTOM_ID_RE = re.compile(r"custom:[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def is_custom_id(name: object) -> bool:
    return type(name) is str and CUSTOM_ID_RE.fullmatch(name) is not None


def _read_adapter_bytes(path: Path) -> bytes:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Custom adapter must be a regular file, not a symlink or special file")
        if info.st_size == 0 or info.st_size > MAX_ADAPTER_BYTES:
            raise ValueError(f"Custom adapter size must be 1..{MAX_ADAPTER_BYTES} bytes")
        raw = handle.read(MAX_ADAPTER_BYTES + 1)
        if len(raw) != info.st_size:
            raise ValueError("Custom adapter file changed while reading")
    return raw


def _finite_pair(value: object, name: str) -> tuple[float, float]:
    if type(value) not in (list, tuple) or len(value) != 2:
        raise ValueError(f"Adapter {name} must be a 2-coordinate sequence")
    coords = []
    for coord in value:
        if type(coord) not in (int, float):
            raise ValueError(f"Adapter {name} coordinates must be finite numbers, not booleans")
        num = float(coord)
        if not math.isfinite(num):
            raise ValueError(f"Adapter {name} coordinates must be finite")
        coords.append(num)
    return (coords[0], coords[1])


class BoundedCustomPolicy(numerical._Policy):
    """Wraps a custom policy instance to enforce finite budget, sequencing, and closed domain."""

    __slots__ = ("_inner",)

    def __init__(self, domain: tuple, limit: int, inner: object):
        super().__init__(domain, limit)
        if not callable(getattr(inner, "propose", None)) or not callable(getattr(inner, "observe", None)):
            raise ValueError("Custom policy instance must provide callable propose() and observe(point, value)")
        self._inner = inner

    def _next(self) -> numerical.Point:
        try:
            proposed = self._inner.propose()
        except Exception as exc:  # researcher code: any failure is a contract rejection
            raise ValueError(f"custom policy propose() raised {type(exc).__name__}") from None
        if type(proposed) is not numerical.Point:
            raise ValueError("Custom policy must propose a continuum.numerical.Point")
        return numerical._valid_point(proposed, self._domain)

    def _accept(self, point: numerical.Point, value: float | None) -> None:
        try:
            self._inner.observe(point, value)
        except Exception as exc:  # researcher code: any failure is a contract rejection
            raise ValueError(f"custom policy observe() raised {type(exc).__name__}") from None


@dataclass(frozen=True, slots=True)
class CustomObjectiveSpec:
    name: str
    fn: Callable[[numerical.Point], float]
    code: object
    formula: str
    minimum: tuple[float, float]
    control: tuple[float, float]
    control_value: float

    def info(self) -> dict:
        return {
            "formula": self.formula,
            "minimum": list(self.minimum),
            "control": list(self.control),
            "control_value": self.control_value,
        }


@dataclass(frozen=True, slots=True)
class CustomPolicySpec:
    name: str
    factory: Callable[..., object]
    code: object
    stochastic: bool


@dataclass(frozen=True, slots=True)
class AdapterBundle:
    path: Path
    sha256: str
    objectives: dict[str, CustomObjectiveSpec]
    policies: dict[str, CustomPolicySpec]

    def verify_unchanged(self) -> None:
        try:
            raw = _read_adapter_bytes(self.path)
        except OSError as exc:
            raise numerical.EvaluatorMismatch(f"Custom adapter file unreadable: {exc}") from exc
        if hashlib.sha256(raw).hexdigest() != self.sha256:
            raise numerical.EvaluatorMismatch("Custom adapter source changed since freeze; restart using the original file")
        for spec in self.objectives.values():
            if getattr(spec.fn, "__code__", None) is not spec.code:
                raise numerical.EvaluatorMismatch(f"Custom objective {spec.name} mutated in memory")
        for spec in self.policies.values():
            if getattr(spec.factory, "__code__", None) is not spec.code:
                raise numerical.EvaluatorMismatch(f"Custom policy {spec.name} mutated in memory")


def load_adapter(path: str | Path, *, expected_sha256: str | None = None) -> AdapterBundle:
    """Read, hash, compile, and validate a local custom objective/policy module."""
    resolved = Path(path).absolute()
    if resolved.is_symlink():
        raise ValueError("Custom adapter path must not be a symbolic link")
    raw = _read_adapter_bytes(resolved)
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise numerical.EvaluatorMismatch("Custom adapter source digest mismatch")

    namespace: dict[str, object] = {
        "__name__": f"continuum_custom_adapter_{digest[:12]}",
        "__file__": str(resolved),
        "Point": numerical.Point,
    }
    try:
        source_text = raw.decode("utf-8")
        compiled = compile(source_text, str(resolved), "exec")
        exec(compiled, namespace)
    except Exception as exc:
        raise ValueError(f"Failed to load custom adapter {resolved.name}: {exc}") from exc

    raw_objectives = namespace.get("OBJECTIVES", {})
    raw_policies = namespace.get("POLICIES", {})
    if type(raw_objectives) is not dict or type(raw_policies) is not dict:
        raise ValueError("Adapter OBJECTIVES and POLICIES must be dicts when declared")
    if not raw_objectives and not raw_policies:
        raise ValueError("Custom adapter must declare at least one entry in OBJECTIVES or POLICIES")

    objectives: dict[str, CustomObjectiveSpec] = {}
    for name, entry in raw_objectives.items():
        if not is_custom_id(name):
            raise ValueError(f"Custom objective id must match custom:<id>: {name!r}")
        if type(entry) is not dict or not {"fn", "minimum", "control", "control_value", "formula"} <= set(entry):
            raise ValueError(f"Custom objective {name} must define fn, formula, minimum, control, control_value")
        fn = entry["fn"]
        if not callable(fn) or getattr(fn, "__code__", None) is None:
            raise ValueError(f"Custom objective {name}.fn must be a Python function")
        formula = entry["formula"]
        if type(formula) is not str or not formula.strip() or len(formula) > 200:
            raise ValueError(f"Custom objective {name}.formula must be nonempty text")
        minimum = _finite_pair(entry["minimum"], f"{name}.minimum")
        control = _finite_pair(entry["control"], f"{name}.control")
        if type(entry["control_value"]) not in (int, float) or not math.isfinite(float(entry["control_value"])) or float(entry["control_value"]) < 0.0:
            raise ValueError(f"Custom objective {name}.control_value must be a finite nonnegative number")
        control_value = float(entry["control_value"])
        objectives[name] = CustomObjectiveSpec(
            name=name,
            fn=fn,
            code=fn.__code__,
            formula=formula,
            minimum=minimum,
            control=control,
            control_value=control_value,
        )

    policies: dict[str, CustomPolicySpec] = {}
    for name, entry in raw_policies.items():
        if not is_custom_id(name):
            raise ValueError(f"Custom policy id must match custom:<id>: {name!r}")
        if type(entry) is not dict or "factory" not in entry:
            raise ValueError(f"Custom policy {name} must define factory")
        factory = entry["factory"]
        if not callable(factory) or getattr(factory, "__code__", None) is None:
            raise ValueError(f"Custom policy {name}.factory must be a Python function")
        stochastic = entry.get("stochastic", False)
        if type(stochastic) is not bool:
            raise ValueError(f"Custom policy {name}.stochastic must be a boolean")
        policies[name] = CustomPolicySpec(
            name=name,
            factory=factory,
            code=factory.__code__,
            stochastic=stochastic,
        )

    return AdapterBundle(path=resolved, sha256=digest, objectives=objectives, policies=policies)
