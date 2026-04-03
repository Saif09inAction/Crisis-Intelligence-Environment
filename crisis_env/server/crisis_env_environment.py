# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
Crisis Intelligence Environment Implementation.

Simulates disaster response scenarios with corrupted data that must be cleaned,
analyzed, and resource-optimized.
"""

import random
from uuid import uuid4
from typing import List, Dict

from models import (
    CrisisAction,
    CrisisObservation,
    DisasterData,
    CleanedDisasterData,
    ResourceAllocation,
    StepResponse,
)


class CrisisEnvironment:
    """
    Crisis Intelligence Environment (CIE).

    Agents receive corrupted disaster data, must clean/normalize it,
    and allocate limited resources optimally to maximize lives saved.
    """

    MAX_STEPS = 5
    INITIAL_BUDGET = 500000  # $500k total budget
    SEVERITY_TO_SCORE = {
        "critical": 1.0,
        "high": 0.75,
        "medium": 0.5,
        "low": 0.25,
    }
    CORRUPTION_TYPES = ["typo", "missing", "garbled"]

    def __init__(self):
        """Initialize environment."""
        self.episode_id = str(uuid4())
        self.step_count = 0
        self.total_budget = self.INITIAL_BUDGET
        self.remaining_budget = self.INITIAL_BUDGET
        self.allocated_resources: Dict[str, ResourceAllocation] = {}
        self.raw_disasters: List[DisasterData] = []
        self.cleaned_disasters: List[CleanedDisasterData] = []
        self.lives_saved = 0
        self.efficiency_score = 0.0

    def _generate_corrupted_data(self) -> List[DisasterData]:
        """Generate random disaster data with corruption."""
        locations = ["Tokyo", "Mumbai", "Lagos", "São Paulo", "Jakarta"]
        disaster_types = ["earthquake", "flood", "fire", "hurricane"]
        base_populations = [500000, 800000, 300000, 1200000, 600000]

        disasters = []
        for i in range(random.randint(2, 4)):  # 2-4 disasters
            location = locations[i]
            dtype = random.choice(disaster_types)
            base_pop = base_populations[i]
            urgency = random.randint(1, 48)

            # Generate raw severity (may be corrupted)
            severity_raw = random.choice(list(self.SEVERITY_TO_SCORE.keys()))
            if random.random() < 0.3:  # 30% corruption rate
                corruption = random.choice(self.CORRUPTION_TYPES)
                if corruption == "typo":
                    severity_raw = severity_raw[:-1] + ("x" if severity_raw[-1] != "x" else "l")
                elif corruption == "missing":
                    severity_raw = severity_raw[: len(severity_raw) // 2]
                elif corruption == "garbled":
                    severity_raw = "?????"

            # Generate affected population (may be corrupted)
            pop_raw = str(base_pop)
            if random.random() < 0.25:  # 25% corruption
                corruption = random.choice(self.CORRUPTION_TYPES)
                if corruption == "typo":
                    pop_raw = str(base_pop + random.randint(-100000, 100000))
                elif corruption == "missing":
                    pop_raw = "????"
                elif corruption == "garbled":
                    pop_raw = "?????"

            disasters.append(
                DisasterData(
                    location=location,
                    disaster_type=dtype,
                    severity=severity_raw,
                    affected_population=pop_raw,
                    urgency_hours=urgency,
                )
            )

        return disasters

    def _clean_and_normalize(self, raw_data: List[DisasterData]) -> List[CleanedDisasterData]:
        """Clean corrupted data and compute priorities."""
        cleaned = []

        for disaster in raw_data:
            # Clean severity
            severity_str = disaster.severity.lower().strip()
            severity = self.SEVERITY_TO_SCORE.get(severity_str, 0.5)  # Default to medium

            # Clean affected population
            pop_str = disaster.affected_population.strip()
            if "?" in pop_str or not pop_str.isdigit():
                # Estimate based on disaster type and location
                affected_pop = random.randint(100000, 500000)
            else:
                affected_pop = int(pop_str)

            # Compute priority: severity * urgency_factor * population_factor
            urgency_factor = max(0.5, 1.0 - (disaster.urgency_hours / 72.0))  # Decay over 72h
            population_factor = min(1.0, affected_pop / 1000000.0)  # Normalize to 1M
            priority = (severity * 0.5 + urgency_factor * 0.3 + population_factor * 0.2)

            cleaned.append(
                CleanedDisasterData(
                    location=disaster.location,
                    disaster_type=disaster.disaster_type,
                    severity=severity,
                    affected_population=affected_pop,
                    urgency_hours=disaster.urgency_hours,
                    priority_score=min(1.0, priority),
                )
            )

        # Sort by priority (highest first)
        cleaned.sort(key=lambda x: x.priority_score, reverse=True)
        return cleaned

    def _compute_allocation_reward(
        self, action: CrisisAction, cleaned_data: List[CleanedDisasterData]
    ) -> float:
        """Compute reward based on allocation quality."""
        if not action.allocations:
            return -0.5  # Penalty for no allocation

        total_allocated = sum(a.budget_allocated for a in action.allocations)
        efficiency = total_allocated / max(1, self.total_budget)

        # Score each allocation
        reward = 0.0
        for allocation in action.allocations:
            # Find matching disaster
            disaster = next(
                (d for d in cleaned_data if d.location == allocation.location), None
            )
            if not disaster:
                reward -= 0.1  # Penalty: allocating to non-existent location
                continue

            # Reward: allocation * priority * efficiency
            lives_helped = min(
                disaster.affected_population,
                allocation.budget_allocated // 10 + allocation.personnel_deployed * 50,
            )
            self.lives_saved += lives_helped

            allocation_quality = (
                (allocation.budget_allocated / disaster.affected_population)
                * disaster.priority_score
            )
            reward += min(1.0, allocation_quality)

        return min(1.0, max(-1.0, reward / len(action.allocations)))

    def reset(self) -> CrisisObservation:
        """Reset environment for new episode."""
        self.episode_id = str(uuid4())
        self.step_count = 0
        self.remaining_budget = self.INITIAL_BUDGET
        self.allocated_resources = {}
        self.lives_saved = 0
        self.efficiency_score = 0.0

        # Generate corrupted disaster data
        self.raw_disasters = self._generate_corrupted_data()
        self.cleaned_disasters = self._clean_and_normalize(self.raw_disasters)

        return CrisisObservation(
            raw_data=self.raw_disasters,
            cleaned_data=self.cleaned_disasters,
            allocated_resources=self.allocated_resources,
            step_count=self.step_count,
            total_budget_remaining=self.remaining_budget,
            episode_info={
                "episode_id": self.episode_id,
                "lives_saved": self.lives_saved,
                "efficiency": self.efficiency_score,
            },
        )

    def step(self, action: CrisisAction) -> StepResponse:
        """Execute one step: process resource allocation and return reward."""
        self.step_count += 1

        # Compute reward for this allocation
        reward = self._compute_allocation_reward(action, self.cleaned_disasters)

        # Update remaining budget
        for allocation in action.allocations:
            self.remaining_budget -= allocation.budget_allocated
            self.allocated_resources[allocation.location] = allocation

        # Compute efficiency: lives saved per dollar spent
        spent = self.INITIAL_BUDGET - self.remaining_budget
        self.efficiency_score = self.lives_saved / max(1, spent / 1000)  # Lives per k$

        # Episode done after MAX_STEPS or budget exhausted
        done = self.step_count >= self.MAX_STEPS or self.remaining_budget <= 10000

        observation = CrisisObservation(
            raw_data=self.raw_disasters,
            cleaned_data=self.cleaned_disasters,
            allocated_resources=self.allocated_resources,
            step_count=self.step_count,
            total_budget_remaining=self.remaining_budget,
            episode_info={
                "episode_id": self.episode_id,
                "lives_saved": self.lives_saved,
                "efficiency": self.efficiency_score,
                "num_allocations": len(action.allocations),
            },
        )

        info = {
            "allocation_quality": reward,
            "lives_saved_this_step": self.lives_saved,
            "efficiency_score": self.efficiency_score,
            "budget_remaining": self.remaining_budget,
        }

        return StepResponse(
            observation=observation,
            reward=reward,
            done=done,
            info=info,
        )
