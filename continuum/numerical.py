"""Original reviewed numerical built-ins; logical interfaces, not a sandbox."""

from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
import random

from . import study as study_module
from .study import Study


@dataclass(frozen=True, slots=True)
class Point:
    x: float
    y: float

    def to_list(self) -> list[float]:
        return [self.x, self.y]


class EvaluatorMismatch(RuntimeError):
    """Accepted evaluator identity differs from this execution."""


def objective(point: Point) -> float:
    """Rosenbrock's dimensionless sum of nonnegative square terms."""
    return 100.0 * (point.y - point.x * point.x) ** 2 + (1.0 - point.x) ** 2


def sphere(point: Point) -> float:
    return point.x ** 2 + point.y ** 2


def ellipsoid(point: Point) -> float:
    return point.x ** 2 + 100.0 * point.y ** 2


OBJECTIVE_INFO = {
    "rosenbrock-2d-v1": {"formula": "100(y − x²)² + (1 − x)²", "minimum": [1.0, 1.0], "control": [0.0, 0.0], "control_value": 1.0},
    "sphere-2d-v1": {"formula": "x² + y²", "minimum": [0.0, 0.0], "control": [1.0, 1.0], "control_value": 2.0},
    "ellipsoid-2d-v1": {"formula": "x² + 100y²", "minimum": [0.0, 0.0], "control": [1.0, 1.0], "control_value": 101.0},
}
_ORIGINAL_FUNCTIONS = tuple((name, func, func.__code__) for name, func in
                            (("objective", objective), ("sphere", sphere), ("ellipsoid", ellipsoid)))
_OBJECTIVES = {"rosenbrock-2d-v1": objective, "sphere-2d-v1": sphere, "ellipsoid-2d-v1": ellipsoid}

_ORIGINAL_REGISTRY = _OBJECTIVES.copy()

_ORIGINAL_OBJECTIVE = objective
_ORIGINAL_CODE = objective.__code__


def _source_identity() -> str:
    digest = hashlib.sha256()
    for name, path in (("numerical.py", Path(__file__)), ("study.py", Path(study_module.__file__))):
        digest.update(name.encode("ascii") + b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


_IMPORTED_SOURCE_IDENTITY = _source_identity()


def evaluator_identity(adapter: object | None = None) -> str:
    # Bind acceptance to this imported release (and custom adapter bytes when supplied).
    if _source_identity() != _IMPORTED_SOURCE_IDENTITY:
        raise EvaluatorMismatch("source changed since import; restart using one unchanged release")
    if adapter is None:
        return _IMPORTED_SOURCE_IDENTITY
    adapter.verify_unchanged()
    digest = hashlib.sha256()
    digest.update(_IMPORTED_SOURCE_IDENTITY.encode("ascii") + b"\0custom-adapter\0")
    digest.update(adapter.sha256.encode("ascii"))
    return digest.hexdigest()


def objective_info(study: Study, adapter: object | None = None) -> dict:
    if study.evaluator in OBJECTIVE_INFO:
        return OBJECTIVE_INFO[study.evaluator]
    if study.schema_version == 3 and adapter is not None and study.evaluator in adapter.objectives:
        return adapter.objectives[study.evaluator].info()
    raise ValueError(f"unknown objective {study.evaluator!r} for schema_version {study.schema_version}")


def _finite_number(value: object, name: str) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number, not a boolean")
    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _valid_point(point: object, domain: tuple) -> Point:
    if type(point) is not Point:
        raise ValueError("proposal must be a typed Point with exactly two coordinates")
    x = _finite_number(point.x, "x")
    y = _finite_number(point.y, "y")
    if any(not low <= value <= high for value, (low, high) in zip((x, y), domain)):
        raise ValueError("proposal is outside the accepted closed domain")
    return Point(x, y)


class Evaluator:
    """Only validated proposals cross the reviewed or source-bound objective boundary."""

    __slots__ = ("_domain", "_identity", "_objective_calls", "_function", "_adapter", "_custom_spec")

    def __init__(self, study: Study, expected_identity: str | None = None, adapter: object | None = None):
        if type(study) is not Study:
            raise ValueError("evaluator requires a validated Study")
        if study.schema_version in (1, 2) and adapter is not None:
            raise ValueError("schema_version 1 and 2 studies do not accept custom adapters")
        if study.schema_version == 3 and adapter is None:
            raise ValueError("schema_version 3 studies require a loaded custom adapter")
        self._adapter = adapter
        self._custom_spec = None
        if study.evaluator in _OBJECTIVES:
            self._function = _OBJECTIVES[study.evaluator]
        elif study.schema_version == 3 and study.evaluator in adapter.objectives:
            self._custom_spec = adapter.objectives[study.evaluator]
            self._function = self._custom_spec.fn
        else:
            raise ValueError(f"evaluator {study.evaluator!r} is not declared in built-ins or adapter")
        self._domain = study.domain
        self._identity = evaluator_identity(adapter) if expected_identity is None else expected_identity
        self._objective_calls = 0
        self.verify_identity()

    @property
    def objective_calls(self) -> int:
        return self._objective_calls

    def verify_identity(self) -> None:
        if (objective is not _ORIGINAL_OBJECTIVE or objective.__code__ is not _ORIGINAL_CODE
                or _OBJECTIVES != _ORIGINAL_REGISTRY
                or any(globals()[name] is not func or func.__code__ is not code
                       for name, func, code in _ORIGINAL_FUNCTIONS)):
            raise EvaluatorMismatch("frozen evaluator identity changed; use the accepted original release")
        if self._custom_spec is None:
            if self._function not in tuple(f for _, f, _ in _ORIGINAL_FUNCTIONS):
                raise EvaluatorMismatch("frozen evaluator identity changed; use the accepted original release")
        else:
            if self._function is not self._custom_spec.fn or getattr(self._function, "__code__", None) is not self._custom_spec.code:
                raise EvaluatorMismatch("custom objective mutated in memory")
        if evaluator_identity(self._adapter) != self._identity:
            raise EvaluatorMismatch("frozen evaluator identity changed; use the accepted original release")

    def evaluate(self, point: Point) -> float:
        self.verify_identity()
        accepted = _valid_point(point, self._domain)
        self._objective_calls += 1
        if self._custom_spec is None:
            raw = self._function(accepted)
        else:
            try:
                raw = self._function(accepted)
            except Exception as exc:  # researcher code: any failure is a contract rejection
                raise ValueError(f"custom objective raised {type(exc).__name__}") from None
        result = _finite_number(raw, "objective")
        if result < 0.0:
            raise ValueError("objective violated its nonnegative invariant")
        return result


class _Policy:
    __slots__ = ("_domain", "_limit", "_count", "_pending")

    def __init__(self, domain: tuple, limit: int):
        self._domain = domain
        self._limit = limit
        self._count = 0
        self._pending = None

    def propose(self) -> Point:
        if self._pending is not None:
            raise RuntimeError("observe the pending proposal before requesting another")
        if self._count >= self._limit:
            raise StopIteration("policy's finite observation allowance exhausted")
        self._pending = self._next()
        return self._pending

    def observe(self, point: Point, value: float | None) -> None:
        accepted = _valid_point(point, self._domain)
        if self._pending is None or accepted != self._pending:
            raise RuntimeError("feedback must name the exact pending proposal")
        if value is not None:
            value = _finite_number(value, "objective feedback")
            if value < 0.0:
                raise ValueError("objective feedback must be nonnegative")
        self._accept(accepted, value)
        self._count += 1
        self._pending = None

    def _next(self) -> Point:
        raise NotImplementedError

    def _accept(self, point: Point, value: float | None) -> None:
        pass


class UniformRandom(_Policy):
    __slots__ = ("_random",)

    def __init__(self, domain: tuple, limit: int, seed: int):
        super().__init__(domain, limit)
        self._random = random.Random(seed)

    def _next(self) -> Point:
        values = [low + (high - low) * self._random.random() for low, high in self._domain]
        return Point(*values)


class GridSearch(_Policy):
    """Cell-centre square lattice; a partial last row still consumes exact allowance."""
    __slots__ = ("_side",)

    def __init__(self, domain: tuple, limit: int):
        super().__init__(domain, limit)
        self._side = math.isqrt(limit - 1) + 1

    def _next(self) -> Point:
        indices = (self._count % self._side, self._count // self._side)
        return Point(*(low + (high - low) * (index + 0.5) / self._side
                       for index, (low, high) in zip(indices, self._domain)))


class CoordinateRefinement(_Policy):
    __slots__ = ("_incumbent", "_best", "_step", "_direction", "_sweep_improved", "_shrink")

    def __init__(self, domain: tuple, limit: int, start: tuple, step: float, shrink: bool = True):
        super().__init__(domain, limit)
        self._incumbent = Point(*start)
        self._best = math.inf
        self._step = step
        self._shrink = shrink
        self._direction = 0
        self._sweep_improved = False

    def _next(self) -> Point:
        if self._count == 0:
            return self._incumbent
        axis, sign = ((0, 1), (0, -1), (1, 1), (1, -1))[self._direction]
        values = self._incumbent.to_list()
        low, high = self._domain[axis]
        values[axis] = min(high, max(low, values[axis] + sign * self._step))
        return Point(*values)

    def _accept(self, point: Point, value: float | None) -> None:
        if value is not None and value < self._best:
            self._incumbent = point
            self._best = value
            if self._count > 0:
                self._sweep_improved = True
        if self._count > 0:
            self._direction += 1
            if self._direction == 4:
                if not self._sweep_improved and self._shrink:
                    self._step *= 0.5
                self._direction = 0
                self._sweep_improved = False


def make_policy(name: str, study: Study, seed: int, adapter: object | None = None) -> _Policy:
    if type(study) is not Study:
        raise ValueError("policy requires a validated Study")
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed must be an integer from zero to 2^32-1")
    if study.schema_version in (1, 2) and adapter is not None:
        raise ValueError("schema_version 1 and 2 studies do not accept custom adapters")
    if study.schema_version == 3 and adapter is None:
        raise ValueError("schema_version 3 studies require a loaded custom adapter")
    if name == "uniform_random":
        return UniformRandom(study.domain, study.evaluations_per_policy, seed)
    if name == "grid_search" and study.schema_version in (2, 3):
        return GridSearch(study.domain, study.evaluations_per_policy)
    if name == "coordinate_refinement" or (name == "coordinate_fixed_step" and study.schema_version in (2, 3)):
        return CoordinateRefinement(study.domain, study.evaluations_per_policy, study.start,
                                    study.initial_step, shrink=name == "coordinate_refinement")
    if study.schema_version == 3 and adapter is not None and name in adapter.policies:
        adapter.verify_unchanged()
        from .adapters import BoundedCustomPolicy
        spec = adapter.policies[name]
        try:
            inner = spec.factory(study.domain, study.evaluations_per_policy, seed, study.start, study.initial_step)
        except Exception as exc:  # researcher code: any failure is a contract rejection
            raise ValueError(f"custom policy factory raised {type(exc).__name__}") from None
        return BoundedCustomPolicy(study.domain, study.evaluations_per_policy, inner)
    raise ValueError("only reviewed built-in or declared custom policies for this schema version are supported")


def controls(study: Study, adapter: object | None = None) -> list[dict]:
    evaluator = Evaluator(study, adapter=adapter)
    records = []
    info = objective_info(study, adapter=adapter)
    for name, point, expected in (
        ("known_minimum", Point(*info["minimum"]), 0.0),
        ("known_nonzero", Point(*info["control"]), info["control_value"]),
    ):
        before = evaluator.objective_calls
        observed = evaluator.evaluate(point)
        records.append({"name": name, "expected": expected, "observed": observed,
                        "passed": observed == expected, "objectiveCalls": evaluator.objective_calls - before})
    for name, invalid in (
        ("reject_nan", Point(math.nan, 1.0)),
        ("reject_infinity", Point(1.0, math.inf)),
        ("reject_boolean", Point(True, 1.0)),
        ("reject_shape", (1.0, 1.0)),
        ("reject_out_of_domain", Point(study.domain[0][1] + 1.0, 1.0)),
    ):
        before = evaluator.objective_calls
        try:
            evaluator.evaluate(invalid)
        except ValueError:
            observed = "rejected"
        else:
            observed = "accepted"
        records.append({"name": name, "expected": "rejected", "observed": observed,
                        "passed": observed == "rejected", "objectiveCalls": evaluator.objective_calls - before})
    try:
        Evaluator(study, expected_identity="0" * 64, adapter=adapter)
    except EvaluatorMismatch:
        observed = "rejected"
    else:
        observed = "accepted"
    records.append({"name": "reject_evaluator_mutation", "expected": "rejected", "observed": observed,
                    "passed": observed == "rejected", "objectiveCalls": 0})
    return records
