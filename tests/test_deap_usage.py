"""Sanity checks for the DEAP dependency."""
from __future__ import annotations

import random

from deap import base, creator, tools


def _ensure_creators() -> None:
    if not hasattr(creator, "FitnessMax"):
        creator.create("FitnessMax", base.Fitness, weights=(1.0,))
    if not hasattr(creator, "Individual"):
        creator.create("Individual", list, fitness=creator.FitnessMax)


def test_deap_basic_genetic_algorithm_cycle() -> None:
    random.seed(42)
    _ensure_creators()

    toolbox = base.Toolbox()
    toolbox.register("attr_bool", random.randint, 0, 1)
    toolbox.register("individual", tools.initRepeat, creator.Individual, toolbox.attr_bool, 8)
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)
    toolbox.register("evaluate", sum)
    toolbox.register("mate", tools.cxTwoPoint)
    toolbox.register("mutate", tools.mutFlipBit, indpb=0.1)
    toolbox.register("select", tools.selTournament, tournsize=3)

    population = toolbox.population(n=10)

    # Evaluate initial population fitness
    for individual in population:
        individual.fitness.values = (toolbox.evaluate(individual),)

    # Run a single genetic algorithm iteration
    offspring = list(map(toolbox.clone, toolbox.select(population, len(population))))
    for child1, child2 in zip(offspring[::2], offspring[1::2]):
        if random.random() < 0.5:
            toolbox.mate(child1, child2)
            del child1.fitness.values
            del child2.fitness.values
    for mutant in offspring:
        if random.random() < 0.2:
            toolbox.mutate(mutant)
            del mutant.fitness.values

    invalid_offspring = [ind for ind in offspring if not ind.fitness.valid]
    for individual in invalid_offspring:
        individual.fitness.values = (toolbox.evaluate(individual),)

    best = max(population + offspring, key=lambda ind: ind.fitness.values[0])
    assert 0 <= best.fitness.values[0] <= 8
    assert isinstance(best, creator.Individual)
