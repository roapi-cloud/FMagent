"""Evolution utilities built on top of DEAP."""
from __future__ import annotations

import random
import uuid
from typing import Iterable, List, Sequence

from deap import base, creator, tools

from .models import AgentTaskSpec, Candidate
from .strategies import MutationStrategy


def _ensure_creators() -> None:
    """Create global DEAP creator classes if they do not exist."""

    if not hasattr(creator, "FitnessMax"):
        creator.create("FitnessMax", base.Fitness, weights=(1.0,))
    if not hasattr(creator, "Individual"):
        creator.create("Individual", list, fitness=creator.FitnessMax)


class DeapMutationEngine(MutationStrategy):
    """Generate mutated task specifications using a simple DEAP GA."""

    def __init__(
        self,
        mutation_phrases: Sequence[str],
        *,
        population_size: int = 8,
        generations: int = 2,
        mutation_probability: float | None = None,
    ) -> None:
        if not mutation_phrases:
            raise ValueError("mutation_phrases must not be empty")
        _ensure_creators()
        # Deduplicate phrases while preserving order
        self._phrases: List[str] = list(dict.fromkeys(mutation_phrases))
        self._population_size = max(population_size, 2)
        self._generations = max(generations, 1)
        self._mutation_probability = (
            mutation_probability if mutation_probability is not None else 1.0 / len(self._phrases)
        )
        self._target_selection = min(2, len(self._phrases))

    @property
    def phrases(self) -> Sequence[str]:
        return tuple(self._phrases)

    def mutate_candidate(self, candidate: Candidate, *, round_id: int) -> AgentTaskSpec:
        """Produce a new task spec derived from a parent candidate."""

        base_objective = candidate.metadata.get("objective") or f"Refine: {candidate.content[:60]}"
        selected_phrases = self._evolve_phrase_selection()
        if not selected_phrases:
            # Ensure at least one mutation phrase is applied
            selected_phrases = [self._phrases[round_id % len(self._phrases)]]

        mutated_objective = self._compose_objective(base_objective, selected_phrases)
        context = {
            "previous_content": candidate.content[-200:],
            "parent_id": candidate.id,
            "lineage": candidate.lineage + [candidate.id],
            "mutation_phrases": selected_phrases,
        }
        mutation_parameters = {
            "mutation_engine": "deap-bitstring",
            "selected_phrases": selected_phrases,
            "round_id": round_id,
        }
        return AgentTaskSpec(
            task_id=f"deap_mutation_{round_id}_{uuid.uuid4().hex[:8]}",
            objective=mutated_objective,
            context=context,
            parameters=mutation_parameters,
        )

    def mutate_population(self, parents: Iterable[Candidate], *, round_id: int) -> List[AgentTaskSpec]:
        return [self.mutate_candidate(candidate, round_id=round_id) for candidate in parents]

    # MutationStrategy protocol implementation
    def mutate(self, parents: Sequence[Candidate], round_id: int) -> List[AgentTaskSpec]:  # type: ignore[override]
        return self.mutate_population(parents, round_id=round_id)

    def _compose_objective(self, base_objective: str, phrases: Sequence[str]) -> str:
        additions = " ".join(phrases)
        if additions:
            return f"{base_objective.strip()} | {additions.strip()}"
        return base_objective

    def _evolve_phrase_selection(self) -> List[str]:
        toolbox = self._build_toolbox()
        population = toolbox.population(n=self._population_size)

        # Evaluate initial population
        for individual in population:
            individual.fitness.values = toolbox.evaluate(individual)

        for _ in range(self._generations):
            offspring = list(map(toolbox.clone, toolbox.select(population, len(population))))
            # Apply crossover
            for child1, child2 in zip(offspring[::2], offspring[1::2]):
                if random.random() < 0.5:
                    toolbox.mate(child1, child2)
                    del child1.fitness.values
                    del child2.fitness.values
            # Apply mutation
            for mutant in offspring:
                if random.random() < 0.5:
                    toolbox.mutate(mutant)
                    del mutant.fitness.values
            # Re-evaluate invalid individuals
            invalid = [ind for ind in offspring if not ind.fitness.valid]
            for individual in invalid:
                individual.fitness.values = toolbox.evaluate(individual)
            population = offspring

        best = max(population, key=lambda ind: ind.fitness.values[0])
        selected_phrases = [phrase for bit, phrase in zip(best, self._phrases) if bit]
        return selected_phrases

    def _build_toolbox(self) -> base.Toolbox:
        toolbox = base.Toolbox()
        toolbox.register("attr_bit", random.randint, 0, 1)
        toolbox.register("individual", tools.initRepeat, creator.Individual, toolbox.attr_bit, len(self._phrases))
        toolbox.register("population", tools.initRepeat, list, toolbox.individual)
        toolbox.register("evaluate", self._evaluate_individual)
        toolbox.register("mate", tools.cxTwoPoint)
        toolbox.register("mutate", tools.mutFlipBit, indpb=self._mutation_probability)
        toolbox.register("select", tools.selTournament, tournsize=3)
        return toolbox

    def _evaluate_individual(self, individual: creator.Individual) -> tuple[float]:
        selected = sum(individual)
        if selected == 0:
            return (0.0,)
        diversity_bonus = 0.2 if selected >= self._target_selection else 0.0
        return (float(selected) + diversity_bonus,)
