"""Constant-velocity Kalman filter for 3D airborne track estimation."""

from __future__ import annotations

import math

import numpy as np

from app.models import Position3D, Velocity3D

# State vector layout: [x, y, z, vx, vy, vz]
_POS = slice(0, 3)
_VEL = slice(3, 6)


class ConstantVelocityKalmanFilter:
    """
    Linear Kalman filter with a constant-velocity motion model.

    The state vector estimates position and velocity in a shared ENU frame:
        x = [px, py, pz, vx, vy, vz]

    Prediction (time update):
        p(t+dt) = p(t) + v(t) * dt
        v(t+dt) = v(t)

    Correction (measurement update):
        Fused detections provide noisy position and optionally velocity.
        Measurement noise R is derived from fusion confidence.
    """

    def __init__(
        self,
        position: Position3D,
        velocity: Velocity3D,
        position_variance: float = 400.0,
        velocity_variance: float = 100.0,
    ) -> None:
        self.x = np.array(
            [position.x, position.y, position.z, velocity.vx, velocity.vy, velocity.vz],
            dtype=float,
        )
        self.P = np.diag([position_variance] * 3 + [velocity_variance] * 3)

        # Process noise — how much we expect the true state to drift per second
        self._process_noise_position = 2.0
        self._process_noise_velocity = 1.0

    def predict(self, dt_seconds: float) -> None:
        """Advance state estimate forward in time."""
        if dt_seconds <= 0:
            return

        F = np.eye(6)
        F[0, 3] = dt_seconds
        F[1, 4] = dt_seconds
        F[2, 5] = dt_seconds

        # Process noise grows with timestep (random acceleration model)
        q_pos = self._process_noise_position * dt_seconds
        q_vel = self._process_noise_velocity * dt_seconds
        Q = np.diag([q_pos] * 3 + [q_vel] * 3)

        self.x = F @ self.x
        self.P = F @ self.P @ F.T + Q

    def update(
        self,
        position: Position3D,
        velocity: Velocity3D | None,
        measurement_noise: float,
    ) -> None:
        """Incorporate a fused measurement into the state estimate."""
        pos_std = max(measurement_noise, 5.0)
        vel_std = max(measurement_noise * 0.5, 2.0)

        if velocity is not None:
            z = np.array(
                [position.x, position.y, position.z, velocity.vx, velocity.vy, velocity.vz]
            )
            H = np.eye(6)
            R = np.diag([pos_std**2] * 3 + [vel_std**2] * 3)
        else:
            z = np.array([position.x, position.y, position.z])
            H = np.zeros((3, 6))
            H[0, 0] = H[1, 1] = H[2, 2] = 1.0
            R = np.diag([pos_std**2] * 3)

        innovation = z - H @ self.x
        S = H @ self.P @ H.T + R
        K = self.P @ H.T @ np.linalg.inv(S)
        self.x = self.x + K @ innovation
        self.P = (np.eye(6) - K @ H) @ self.P

    @property
    def position(self) -> Position3D:
        return Position3D(x=float(self.x[0]), y=float(self.x[1]), z=float(self.x[2]))

    @property
    def velocity(self) -> Velocity3D:
        return Velocity3D(vx=float(self.x[3]), vy=float(self.x[4]), vz=float(self.x[5]))

    @property
    def altitude(self) -> float:
        return float(self.x[2])

    def predict_position(self, horizon_seconds: float) -> Position3D:
        """Extrapolate position using the current velocity estimate."""
        return Position3D(
            x=float(self.x[0] + self.x[3] * horizon_seconds),
            y=float(self.x[1] + self.x[4] * horizon_seconds),
            z=float(self.x[2] + self.x[5] * horizon_seconds),
        )

    @staticmethod
    def heading_deg(velocity: Velocity3D) -> float:
        """Heading in degrees (0 = North, clockwise)."""
        return (math.degrees(math.atan2(velocity.vx, velocity.vy)) + 360.0) % 360.0
