# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
Crisis Intelligence Environment - FastAPI Server.

Clean, minimal production-ready FastAPI implementation with explicit
state management for the Crisis Intelligence Environment.

Usage:
    uvicorn server.app:app --host 0.0.0.0 --port 7860
    python -m server.app
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import CrisisAction, CrisisObservation, StepResponse
from server.crisis_env_environment import CrisisEnvironment

# Global environment instance (single environment per server)
env: CrisisEnvironment | None = None

# Create FastAPI app
app = FastAPI(
    title="Crisis Intelligence Environment API",
    description="Multi-agent resource allocation for disaster response",
    version="1.0.0",
)


@app.on_event("startup")
async def startup():
    """Initialize environment on server startup."""
    global env
    env = CrisisEnvironment()


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "episode_id": env.episode_id if env else None}


@app.post("/reset", response_model=CrisisObservation)
async def reset():
    """
    Reset the environment and return initial observation.

    Returns:
        CrisisObservation: Initial state with corrupted disaster data
    """
    if env is None:
        raise HTTPException(status_code=500, detail="Environment not initialized")

    try:
        observation = env.reset()
        return observation
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reset failed: {str(e)}")


@app.post("/step", response_model=StepResponse)
async def step(action: CrisisAction):
    """
    Execute one step in the environment.

    Args:
        action: Resource allocation decisions from agent

    Returns:
        StepResponse: observation, reward, done, info
    """
    if env is None:
        raise HTTPException(status_code=500, detail="Environment not initialized")

    try:
        # Validate action
        if not action.allocations:
            raise ValueError("At least one allocation required")

        for allocation in action.allocations:
            if allocation.budget_allocated < 0 or allocation.personnel_deployed < 0:
                raise ValueError("Negative allocation not allowed")

        # Execute step
        response = env.step(action)
        return response

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid action: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Step failed: {str(e)}")


@app.get("/state", response_model=dict)
async def get_state():
    """Get current environment state."""
    if env is None:
        raise HTTPException(status_code=500, detail="Environment not initialized")

    return {
        "episode_id": env.episode_id,
        "step_count": env.step_count,
        "remaining_budget": env.remaining_budget,
        "lives_saved": env.lives_saved,
        "efficiency_score": env.efficiency_score,
    }


def main():
    """Entry point for direct execution."""
    import uvicorn
    import argparse

    parser = argparse.ArgumentParser(description="Crisis Intelligence Environment Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host address")
    parser.add_argument("--port", type=int, default=7860, help="Port number")
    args = parser.parse_args()

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
