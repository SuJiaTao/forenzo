import numpy as np
import numpy.typing as npt

from tools.crawler.gui.graph.constants import (
    CENTERING,
    DAMPING,
    EPSILON,
    MIN_DISTANCE,
    REPULSION,
    SPRING_LENGTH,
    SPRING_STIFFNESS,
)

type FloatArray = npt.NDArray[np.float64]
type IntArray = npt.NDArray[np.intp]


def step(positions: FloatArray, velocities: FloatArray, edges: IntArray, temperature: float) -> None:
    delta = positions[:, np.newaxis, :] - positions[np.newaxis, :, :]
    distance_sq = np.maximum(np.einsum("ijk,ijk->ij", delta, delta), MIN_DISTANCE**2)
    forces = REPULSION * (delta / distance_sq[..., np.newaxis] ** 1.5).sum(axis=1)
    parents, children = edges[:, 0], edges[:, 1]
    span = positions[children] - positions[parents]
    length = np.maximum(np.linalg.norm(span, axis=1), MIN_DISTANCE)
    pull = (SPRING_STIFFNESS * (length - SPRING_LENGTH) / length)[:, np.newaxis] * span
    np.add.at(forces, parents, pull)
    np.add.at(forces, children, -pull)
    forces -= CENTERING * positions
    velocities[:] = (velocities + forces) * DAMPING
    speed = np.maximum(np.linalg.norm(velocities, axis=1, keepdims=True), EPSILON)
    positions += velocities * np.minimum(1.0, temperature / speed)
