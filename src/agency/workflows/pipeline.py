"""Pipeline — run multiple agents sequentially or in parallel.

Sequential pipeline:
    Each agent receives the output of the previous agent as its input.
    Use when tasks have a strict dependency order.

Parallel pipeline:
    All agents run concurrently on the same input using asyncio.TaskGroup.
    Results are collected as a list.
    Use when tasks are independent.

Usage:
    from agency.workflows.pipeline import Pipeline

    pipeline = Pipeline([researcher, summariser])          # sequential
    result = await pipeline.run_sequential("Research AI trends")

    pipeline = Pipeline([fact_checker_1, fact_checker_2])  # parallel
    results = await pipeline.run_parallel("Is the earth flat?")
"""

import asyncio

import structlog

from agency.agents.base import BaseAgent
from agency.agents.types import AgentResult

logger = structlog.get_logger(__name__)


class Pipeline:
    """Orchestrates multiple agents in sequence or parallel."""

    def __init__(self, agents: list[BaseAgent]) -> None:
        if not agents:
            raise ValueError("Pipeline requires at least one agent.")
        self.agents = agents

    async def run_sequential(self, initial_input: str) -> list[AgentResult]:
        """Run agents in order, feeding each output into the next input.

        Args:
            initial_input: The starting prompt for the first agent.

        Returns:
            List of AgentResult, one per agent, in execution order.
        """
        results: list[AgentResult] = []
        current_input = initial_input

        for i, agent in enumerate(self.agents):
            logger.info(
                "pipeline.sequential.step",
                step=i + 1,
                total=len(self.agents),
                agent=agent.__class__.__name__,
            )
            result = await agent.run(current_input)
            results.append(result)
            current_input = result.output  # next agent gets this agent's output

        logger.info("pipeline.sequential.complete", steps=len(results))
        return results

    async def run_parallel(self, input_message: str) -> list[AgentResult]:
        """Run all agents concurrently on the same input.

        Args:
            input_message: Prompt sent to every agent simultaneously.

        Returns:
            List of AgentResult in the same order as self.agents.
        """
        logger.info("pipeline.parallel.start", agents=len(self.agents))

        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(agent.run(input_message)) for agent in self.agents]

        results = [task.result() for task in tasks]
        logger.info("pipeline.parallel.complete", agents=len(results))
        return results
