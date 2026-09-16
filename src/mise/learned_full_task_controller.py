"""Closed-loop execution of the learned full-task ACT motor policy."""

from __future__ import annotations

import time

import numpy as np


class LearnedFullTaskController:
    def __init__(
        self,
        env,
        policy,
        phase_action_budgets: dict[int, int],
        *,
        execution_steps: int = 3,
        action_delta_limit: float = 0.08,
    ):
        if execution_steps < 1:
            raise ValueError("execution_steps must be positive")

        expected = set(range(1, 7))
        if set(phase_action_budgets) != expected:
            raise ValueError(
                "phase_action_budgets must contain phases 1..6"
            )

        self.env = env
        self.policy = policy

        self.phase_action_budgets = {
            int(k): int(v)
            for k, v in phase_action_budgets.items()
        }

        self.execution_steps = execution_steps
        self.action_delta_limit = action_delta_limit

        self.phase_id = 1
        self.phase_actions = 0
        self.total_actions = 0

        self._phase_started = float(
            env.data.time
        )

        self._action = np.asarray(
            env.joint_positions(),
            dtype=float,
        )

        self._chunk = None
        self._chunk_index = 0

        self.done = False
        self.failed_reason = None

        self.events = []
        self.inference_ms = []

        self.evidence = {
            "learned_policy": True,
            "method": "FullTaskACT",
            "controller_inputs": [
                "overhead_rgb",
                "wrist_a_rgb",
                "wrist_b_rgb",
                "robot_joint_positions",
                "execution_phase_id",
            ],
            "execution_steps": execution_steps,
            "action_delta_limit_rad": action_delta_limit,
            "phase_schedule_source":
                "median action counts from successful training demonstrations",
        }

        self.events.append(
            {
                "type": "phase_started",
                "phase": self.phase_id,
                "budget_actions":
                    self.phase_action_budgets[self.phase_id],
            }
        )

    def _start_next_phase(self):

        self.events.append(
            {
                "type": "phase_completed",
                "phase": self.phase_id,
                "actions": self.phase_actions,
            }
        )

        if self.phase_id == 6:
            self.done = True
            return

        self.phase_id += 1

        self.phase_actions = 0
        self._chunk = None
        self._chunk_index = 0

        self._phase_started = float(
            self.env.data.time
        )

        self.events.append(
            {
                "type": "phase_started",
                "phase": self.phase_id,
                "budget_actions":
                    self.phase_action_budgets[self.phase_id],
            }
        )

    def advance(self):

        if self.done or self.failed_reason:
            return self._action.copy()

        try:

            if (
                self.phase_actions
                >= self.phase_action_budgets[self.phase_id]
            ):
                self._start_next_phase()

                if self.done:
                    return self._action.copy()

            #
            # Reobserve every three control actions by default.
            #
            # Collection used 10 Hz observations and 30 Hz controls,
            # so execution_steps=3 matches the demonstration cadence.
            #

            if (
                self._chunk is None
                or self._chunk_index >= self.execution_steps
            ):

                observation = self.env.observe()

                began = time.perf_counter()

                chunk = self.policy.predict_chunk(
                    observation,
                    self.phase_id,
                    previous_action=self._action.copy(),
                    elapsed_phase_s=(
                        float(self.env.data.time)
                        - self._phase_started
                    ),
                )

                latency = (
                    time.perf_counter() - began
                ) * 1000.0

                chunk = np.asarray(
                    chunk,
                    dtype=float,
                )

                if (
                    chunk.ndim != 2
                    or chunk.shape[1] != 12
                    or len(chunk) < self.execution_steps
                    or not np.isfinite(chunk).all()
                ):
                    raise ValueError(
                        "Policy returned an invalid action chunk"
                    )

                self._chunk = chunk
                self._chunk_index = 0

                self.inference_ms.append(
                    latency
                )

            target = self._chunk[
                self._chunk_index
            ]

            #
            # Safety guard only.
            # No simulator object state is used here.
            #

            target = np.clip(
                target,
                self._action - self.action_delta_limit,
                self._action + self.action_delta_limit,
            )

            ranges = self.env.model.actuator_ctrlrange[
                self.env._arm_ctrl.ravel()
            ]

            target = np.clip(
                target,
                ranges[:, 0],
                ranges[:, 1],
            )

            self._action = target

            self._chunk_index += 1
            self.phase_actions += 1
            self.total_actions += 1

            return self._action.copy()

        except Exception as exc:
            self.failed_reason = str(exc)

            self.events.append(
                {
                    "type": "policy_failure",
                    "phase": self.phase_id,
                    "reason": str(exc),
                }
            )

            return self._action.copy()