# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
Data models for the Crisis Intelligence Environment (CIE).

Models represent disaster scenarios with corrupted data that agents must clean,
prioritize, and allocate resources for efficiently.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Dict, List, Optional


class DisasterData(BaseModel):
    """Represents a single disaster event (potentially corrupted)."""
    location: str = Field(..., description="Disaster location (may contain typos)")
    disaster_type: str = Field(..., description="Type: earthquake, flood, fire")
    severity: str = Field(..., description="Severity: critical, high, medium, low (may be corrupted)")
    affected_population: str = Field(..., description="Number affected (may have ???? or typos)")
    urgency_hours: int = Field(..., description="Hours until situation worsens")


class CleanedDisasterData(BaseModel):
    """Cleaned and normalized disaster data."""
    location: str = Field(..., description="Normalized location")
    disaster_type: str = Field(..., description="Normalized disaster type")
    severity: float = Field(..., description="Severity score 0.0-1.0")
    affected_population: int = Field(..., description="Actual population affected")
    urgency_hours: int = Field(..., description="Hours until escalation")
    priority_score: float = Field(..., description="Computed priority (0.0-1.0)")


class ResourceAllocation(BaseModel):
    """Resource allocation decision for a disaster."""
    location: str = Field(..., description="Target location")
    budget_allocated: int = Field(..., ge=0, description="USD allocated (must be non-negative)")
    personnel_deployed: int = Field(..., ge=0, description="Number of personnel (must be non-negative)")
    vehicles_deployed: int = Field(..., ge=0, description="Number of vehicles (must be non-negative)")

    @field_validator("location")
    @classmethod
    def validate_location(cls, v: str) -> str:
        """Ensure location is not empty."""
        if not v or not v.strip():
            raise ValueError("Location cannot be empty")
        return v.strip()


class CrisisAction(BaseModel):
    """Agent action: decide resource allocation across disaster zones."""
    allocations: List[ResourceAllocation] = Field(
        ..., description="Resource allocation decisions for each disaster location"
    )
    strategy_notes: Optional[str] = Field(
        default=None, description="Optional notes about allocation strategy"
    )


class CrisisObservation(BaseModel):
    """Environment observation: corrupted raw data and cleaned state."""
    raw_data: List[DisasterData] = Field(
        ..., description="Raw corrupted disaster data"
    )
    cleaned_data: List[CleanedDisasterData] = Field(
        ..., description="Cleaned and normalized disaster data with priorities"
    )
    allocated_resources: Dict[str, ResourceAllocation] = Field(
        default_factory=dict, description="Current resource allocations by location"
    )
    step_count: int = Field(..., description="Current step number")
    total_budget_remaining: int = Field(..., description="Remaining budget for allocation")
    episode_info: Dict = Field(
        default_factory=dict, description="Episode metadata (lives_saved, efficiency_score, etc)"
    )


class StepResponse(BaseModel):
    """Response from a step in the environment."""
    observation: CrisisObservation = Field(..., description="Current observation")
    reward: float = Field(..., description="Reward for this step's allocation")
    done: bool = Field(..., description="Whether episode is complete")
    info: Dict = Field(..., description="Additional info (allocation_quality, etc)")
