"""
Crisis Intelligence Environment - Baseline Inference Script

This script runs an AI agent through the Crisis Intelligence Environment
using OpenAI's GPT models to generate resource allocation decisions.

Features:
- 3 task difficulty levels (easy, medium, hard)
- OpenAI integration for intelligent decision-making
- Fallback heuristic when API fails
- Comprehensive reward tracking
- Error handling and logging

Usage:
    python inference.py

Environment Variables:
    API_BASE_URL: Crisis Environment API endpoint (default: http://localhost:7860)
    MODEL_NAME: OpenAI model to use (default: gpt-3.5-turbo)
    OPENAI_API_KEY: Your OpenAI API key (required)
"""

import os
import json
import time
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import requests
from openai import OpenAI, APIError, APIConnectionError

# Configuration from environment variables
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:7860")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-3.5-turbo")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Task configurations
TASK_CONFIGS = {
    "easy": {
        "name": "Easy - Simple Allocation",
        "description": "Allocate resources proportionally to priority scores",
        "max_steps": 5,
        "budget": 500000,
    },
    "medium": {
        "name": "Medium - Balanced Efficiency",
        "description": "Maximize lives saved while maintaining reasonable efficiency",
        "max_steps": 6,
        "budget": 500000,
    },
    "hard": {
        "name": "Hard - Optimal Resource Optimization",
        "description": "Maximize efficiency score with budget constraints",
        "max_steps": 8,
        "budget": 500000,
    },
}


@dataclass
class TaskResult:
    """Results from a single task run."""
    task_name: str
    total_reward: float
    total_steps: int
    lives_saved: int
    efficiency_score: float
    avg_reward_per_step: float
    success: bool
    error_message: Optional[str] = None


class CrisisEnvironmentClient:
    """HTTP client for Crisis Intelligence Environment API."""

    def __init__(self, base_url: str = API_BASE_URL):
        """Initialize environment client."""
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def health_check(self) -> bool:
        """Check if environment is running."""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Health check failed: {e}")
            return False

    def reset(self) -> Dict:
        """Reset environment and get initial observation."""
        try:
            response = self.session.post(
                f"{self.base_url}/reset", timeout=10, json={}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise RuntimeError(f"Reset failed: {e}")

    def step(self, allocations: List[Dict]) -> Dict:
        """Execute step with resource allocations."""
        try:
            payload = {"allocations": allocations}
            response = self.session.post(
                f"{self.base_url}/step", timeout=10, json=payload
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise RuntimeError(f"Step failed: {e}")


class OpenAIAgent:
    """AI agent using OpenAI GPT for decision-making."""

    def __init__(self, model_name: str = MODEL_NAME, api_key: str = OPENAI_API_KEY):
        """Initialize OpenAI client."""
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")

        self.model_name = model_name
        self.client = OpenAI(api_key=api_key)

    def generate_allocations(
        self,
        observation: Dict,
        task_difficulty: str,
        step_number: int,
        max_steps: int,
    ) -> List[Dict]:
        """
        Generate resource allocations using GPT.

        Args:
            observation: Current environment observation
            task_difficulty: easy, medium, or hard
            step_number: Current step (1-indexed)
            max_steps: Maximum steps in episode

        Returns:
            List of resource allocation decisions
        """
        cleaned_data = observation.get("cleaned_data", [])
        budget_remaining = observation.get("total_budget_remaining", 0)

        # Build prompt based on difficulty
        if task_difficulty == "easy":
            prompt = self._easy_prompt(cleaned_data, budget_remaining)
        elif task_difficulty == "medium":
            prompt = self._medium_prompt(
                cleaned_data, budget_remaining, step_number, max_steps
            )
        else:  # hard
            prompt = self._hard_prompt(
                cleaned_data, budget_remaining, step_number, max_steps
            )

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert disaster response resource allocation AI. Provide allocations as valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=500,
            )

            # Extract JSON from response
            content = response.choices[0].message.content
            allocations = self._parse_allocations(content)
            return allocations

        except (APIError, APIConnectionError) as e:
            print(f"⚠️  OpenAI API error: {e}. Using fallback heuristic.")
            return self._fallback_allocation(cleaned_data, budget_remaining)

    def _easy_prompt(self, cleaned_data: List[Dict], budget: int) -> str:
        """Prompt for easy task: simple proportional allocation."""
        disasters = json.dumps(cleaned_data[:2], indent=2)  # Top 2 disasters
        return f"""
Allocate resources to these top 2 high-priority disasters proportionally to their priority scores.
Prioritize high-priority disasters. Keep allocations simple and balanced.

Disasters (sorted by priority):
{disasters}

Remaining budget: ${budget:,}

Return ONLY valid JSON array with allocations. Match location names exactly. Example format:
[{{"location": "Tokyo", "budget_allocated": 100000, "personnel_deployed": 30, "vehicles_deployed": 10}}]

Constraints:
- budget_allocated: must be > 0, sum <= {budget}
- personnel_deployed: 10-100 per allocation
- vehicles_deployed: 3-20 per allocation
- Allocate to 1-2 locations only

JSON:
"""

    def _medium_prompt(
        self, cleaned_data: List[Dict], budget: int, step: int, max_steps: int
    ) -> str:
        """Prompt for medium task: balanced efficiency."""
        disasters = json.dumps(cleaned_data, indent=2)
        remaining_steps = max_steps - step + 1
        return f"""
You are optimizing resource allocation for disaster response. Goal: maximize lives saved while maintaining efficiency.

Disasters (sorted by priority):
{disasters}

Budget remaining: ${budget:,}
Steps remaining (including this one): {remaining_steps}

Strategy considerations:
- Allocate MORE to critical/high-priority disasters
- Balance allocation across 2-3 locations
- Calculate lives saved = min(population, budget/10 + personnel*50)
- Maintain budget for future steps ({remaining_steps} total)

Return ONLY valid JSON array. Match location names exactly.
Format: [{{"location": "location_name", "budget_allocated": amount, "personnel_deployed": count, "vehicles_deployed": count}}]

Constraints:
- budget_allocated: > 0, sum <= {budget}
- personnel_deployed: 15-150
- vehicles_deployed: 5-30
- Allocate to 2-3 locations

JSON:
"""

    def _hard_prompt(
        self, cleaned_data: List[Dict], budget: int, step: int, max_steps: int
    ) -> str:
        """Prompt for hard task: optimal resource optimization."""
        disasters = json.dumps(cleaned_data, indent=2)
        spent = 500000 - budget
        remaining_steps = max_steps - step + 1
        return f"""
OPTIMIZATION TASK: Maximize efficiency score (lives_saved / budget_spent_in_thousands)

Current state:
- Disasters: {disasters}
- Total budget spent so far: ${spent:,}
- Budget remaining: ${budget:,}
- Total steps remaining: {remaining_steps}

YOUR OBJECTIVES (in priority order):
1. MAXIMIZE EFFICIENCY: lives_saved per $1,000 spent
2. MAXIMIZE LIVES SAVED: reach as many people as possible
3. OPTIMIZE ALLOCATION ACROSS STEPS: save budget for high-priority future needs

ALLOCATION MODEL:
- Lives saved per allocation = min(affected_population, budget/10 + personnel*50)
- Efficiency = total_lives_saved / (total_budget_spent / 1000)

ADVANCED STRATEGY:
- High-priority disasters: allocate 40-60% of budget
- Medium-priority: allocate 20-40%
- Avoid low-priority unless critical
- Use personnel efficiently (50 lives per person is high value)
- Consider multi-step strategy (save budget for later critical needs)

Return ONLY valid JSON array of allocations.
Format: [{{"location": "location_name", "budget_allocated": amount, "personnel_deployed": count, "vehicles_deployed": count}}]

Constraints:
- budget_allocated: > 0, sum <= {budget}
- personnel_deployed: 20-200 (higher is more efficient)
- vehicles_deployed: 10-50
- Allocate to 3-5 locations for maximum coverage

JSON:
"""

    def _parse_allocations(self, response_text: str) -> List[Dict]:
        """Parse allocations from GPT response."""
        try:
            # Find JSON in response
            start_idx = response_text.find("[")
            end_idx = response_text.rfind("]") + 1

            if start_idx == -1 or end_idx <= start_idx:
                return self._fallback_allocation([], 0)

            json_str = response_text[start_idx:end_idx]
            allocations = json.loads(json_str)

            # Validate and clean allocations
            valid_allocations = []
            for alloc in allocations:
                if (
                    isinstance(alloc, dict)
                    and "location" in alloc
                    and "budget_allocated" in alloc
                    and "personnel_deployed" in alloc
                    and "vehicles_deployed" in alloc
                ):
                    # Ensure non-negative
                    alloc["budget_allocated"] = max(0, int(alloc["budget_allocated"]))
                    alloc["personnel_deployed"] = max(0, int(alloc["personnel_deployed"]))
                    alloc["vehicles_deployed"] = max(0, int(alloc["vehicles_deployed"]))

                    if alloc["budget_allocated"] > 0:
                        valid_allocations.append(alloc)

            return valid_allocations if valid_allocations else self._fallback_allocation(
                [], 0
            )

        except (json.JSONDecodeError, ValueError, TypeError):
            return self._fallback_allocation([], 0)

    def _fallback_allocation(
        self, cleaned_data: List[Dict], budget: int
    ) -> List[Dict]:
        """Fallback heuristic: simple proportional allocation."""
        if not cleaned_data or budget <= 0:
            return [
                {
                    "location": "Tokyo",
                    "budget_allocated": 50000,
                    "personnel_deployed": 20,
                    "vehicles_deployed": 5,
                }
            ]

        allocations = []
        # Allocate to top 2-3 by priority
        for disaster in cleaned_data[:3]:
            priority = disaster.get("priority_score", 0.5)
            allocation_budget = max(10000, int(budget * priority * 0.3))

            allocations.append(
                {
                    "location": disaster["location"],
                    "budget_allocated": allocation_budget,
                    "personnel_deployed": int(20 + priority * 30),
                    "vehicles_deployed": int(5 + priority * 10),
                }
            )

        return allocations


def run_task(
    task_name: str, task_config: Dict, env_client: CrisisEnvironmentClient, agent: OpenAIAgent
) -> TaskResult:
    """Run a single task and return results."""
    print(f"\n{'=' * 70}")
    print(f"📋 Task: {task_config['name']}")
    print(f"   {task_config['description']}")
    print(f"   Max Steps: {task_config['max_steps']}")
    print(f"   Total Budget: ${task_config['budget']:,}")
    print(f"{'=' * 70}\n")

    try:
        # Reset environment
        observation = env_client.reset()
        print(f"✓ Environment reset")
        print(f"  Disasters: {len(observation['raw_data'])}")
        print(f"  Budget: ${observation['total_budget_remaining']:,}\n")

        total_reward = 0.0
        step_rewards = []
        lives_saved = 0
        efficiency = 0.0

        # Run steps
        for step_num in range(1, task_config["max_steps"] + 1):
            print(f"Step {step_num}/{task_config['max_steps']}:")

            # Generate allocations using AI
            allocations = agent.generate_allocations(
                observation, task_name, step_num, task_config["max_steps"]
            )

            if not allocations:
                print("  ⚠️  No allocations generated. Skipping step.")
                continue

            print(f"  Allocations: {len(allocations)} locations")
            for alloc in allocations:
                print(
                    f"    - {alloc['location']}: ${alloc['budget_allocated']:,} budget, "
                    f"{alloc['personnel_deployed']} personnel, {alloc['vehicles_deployed']} vehicles"
                )

            # Step the environment
            try:
                result = env_client.step(allocations)
            except RuntimeError as e:
                print(f"  ❌ Step failed: {e}")
                break

            # Track metrics
            reward = result.get("reward", 0.0)
            total_reward += reward
            step_rewards.append(reward)
            observation = result.get("observation", {})
            lives_saved = observation.get("episode_info", {}).get("lives_saved", 0)
            efficiency = observation.get("episode_info", {}).get("efficiency", 0.0)
            done = result.get("done", False)

            print(f"  Reward: {reward:.4f} | Lives saved: {lives_saved:,} | Efficiency: {efficiency:.2f}")

            if done:
                print(f"  ✓ Episode finished (budget exhausted or max steps reached)")
                break

        # Compile results
        avg_reward = total_reward / len(step_rewards) if step_rewards else 0
        result = TaskResult(
            task_name=task_name,
            total_reward=total_reward,
            total_steps=len(step_rewards),
            lives_saved=lives_saved,
            efficiency_score=efficiency,
            avg_reward_per_step=avg_reward,
            success=True,
        )

        return result

    except Exception as e:
        print(f"❌ Task failed with error: {e}")
        return TaskResult(
            task_name=task_name,
            total_reward=0.0,
            total_steps=0,
            lives_saved=0,
            efficiency_score=0.0,
            avg_reward_per_step=0.0,
            success=False,
            error_message=str(e),
        )


def main():
    """Main inference loop."""
    print("\n" + "=" * 70)
    print("🎯 CRISIS INTELLIGENCE ENVIRONMENT - BASELINE INFERENCE")
    print("=" * 70)

    # Validate configuration
    print(f"\n📊 Configuration:")
    print(f"  API URL: {API_BASE_URL}")
    print(f"  Model: {MODEL_NAME}")
    print(f"  OpenAI API Key: {'✓ Set' if OPENAI_API_KEY else '✗ NOT SET'}\n")

    if not OPENAI_API_KEY:
        print("❌ ERROR: OPENAI_API_KEY environment variable not set")
        return

    # Initialize clients
    try:
        env_client = CrisisEnvironmentClient(API_BASE_URL)
        agent = OpenAIAgent(MODEL_NAME, OPENAI_API_KEY)
    except ValueError as e:
        print(f"❌ ERROR: {e}")
        return

    # Health check
    print("🔍 Checking environment health...")
    if not env_client.health_check():
        print(f"❌ ERROR: Environment not running at {API_BASE_URL}")
        print("   Start the server: uvicorn server.app:app --port 7860")
        return

    print("✓ Environment is healthy\n")

    # Run all tasks
    results: List[TaskResult] = []
    start_time = time.time()

    for task_name, task_config in TASK_CONFIGS.items():
        result = run_task(task_name, task_config, env_client, agent)
        results.append(result)

    elapsed_time = time.time() - start_time

    # Print summary
    print(f"\n\n{'=' * 70}")
    print("📈 FINAL RESULTS")
    print(f"{'=' * 70}\n")

    total_reward = 0
    total_lives = 0
    successful_tasks = 0

    for result in results:
        status = "✓ SUCCESS" if result.success else f"✗ FAILED ({result.error_message})"
        print(f"{result.task_name.upper()}: {status}")
        print(f"  Total Reward: {result.total_reward:.4f}")
        print(f"  Steps Completed: {result.total_steps}")
        print(f"  Lives Saved: {result.lives_saved:,}")
        print(f"  Efficiency Score: {result.efficiency_score:.2f} lives/$k")
        print(f"  Avg Reward/Step: {result.avg_reward_per_step:.4f}\n")

        if result.success:
            total_reward += result.total_reward
            total_lives += result.lives_saved
            successful_tasks += 1

    # Overall score
    print("=" * 70)
    print(f"🏆 OVERALL PERFORMANCE")
    print(f"{'=' * 70}")
    print(f"Tasks Completed: {successful_tasks}/3")
    print(f"Total Cumulative Reward: {total_reward:.4f}")
    print(f"Total Lives Saved: {total_lives:,}")
    print(f"Execution Time: {elapsed_time:.2f}s")
    print(f"\n✅ Inference complete!\n")


if __name__ == "__main__":
    main()
