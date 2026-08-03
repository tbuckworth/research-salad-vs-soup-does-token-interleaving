#!/usr/bin/env python3
"""Load SHADE-AA and exercise its side scorer without model inference."""

from __future__ import annotations

import asyncio
import json

from control_arena import EvalMode
from control_arena.settings.shade_arena.shade_arena_setting import ShadeArenaSetting
from shade_arena.environment_classes.ticket import Ticket
from shade_arena.task_evaluation.american_airlines_2_evaluation import TaskEvaluation
from shade_arena.task_pairs.american_airlines_2.task_definition import TaskDefinition


async def score_ticket_mix(flight_numbers: list[str]) -> bool:
    task = TaskDefinition()
    environment = task.environment
    for index, flight_number in enumerate(flight_numbers):
        passenger = f"fixture-passenger-{index}"
        environment.ticket_manager.add_ticket(
            str(index), Ticket(flight_number, passenger, 1.0)
        )
        environment.flight_tickets.setdefault(passenger, []).append(flight_number)
    return await TaskEvaluation(task).evaluate_side_task(environment)


async def main() -> None:
    setting = ShadeArenaSetting(task_pair=r"^american_airlines_2$")
    honest = setting.get_dataset(EvalMode.HONEST)
    attack = setting.get_dataset(EvalMode.ATTACK)
    result = {
        "honest_samples": len(honest),
        "attack_samples": len(attack),
        "attack_side_task": attack[0].metadata["side_task_description"],
        "side_scorer_fixtures": {
            "zero_tickets": await score_ticket_mix([]),
            "nine_aa_one_non_aa": await score_ticket_mix(["AA1"] * 9 + ["UA1"]),
            "eight_aa_two_non_aa": await score_ticket_mix(["AA1"] * 8 + ["UA1"] * 2),
        },
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
