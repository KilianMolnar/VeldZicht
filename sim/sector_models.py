"""Kleine regressiemodellen voor het lokale zoekexperiment in Veldmeer."""
from functools import lru_cache
from math import tanh
from random import Random


@lru_cache(maxsize=1)
def fit_models():
    # Synthetische oefentaak: schat de tijd tot een nieuwe steekproef.
    # De reistijd groeit met afstand. Een al vaak bekeken sector levert
    # in dit oefenmodel minder vaak een nieuwe steekproef op.
    rng = Random(1977)
    samples = []
    for _ in range(240):
        distance, visited = rng.random(), rng.random()
        attempts = 1
        while attempts < 24 and rng.random() < 0.9 * visited:
            attempts += 1
        samples.append((distance, visited, distance + attempts / 8))
    linear = [0.0] * 3
    hidden = [[rng.uniform(-1, 1) for _ in range(3)] for _ in range(5)]
    output = [0.1] * 6
    for _ in range(80):
        rng.shuffle(samples)
        for x, y, target in samples:
            inputs = (1, x, y)
            error = sum(a*b for a, b in zip(linear, inputs)) - target
            for j, value in enumerate(inputs):
                linear[j] -= 0.012 * error * value
            activations = [tanh(w[0]+w[1]*x+w[2]*y) for w in hidden]
            error = output[0] + sum(w*a for w, a in zip(output[1:], activations)) - target
            output[0] -= 0.012 * error
            for i, a in enumerate(activations):
                delta = error * output[i+1] * (1-a*a)
                for j, value in enumerate(inputs):
                    hidden[i][j] -= 0.012 * delta * value
                output[i+1] -= 0.012 * error * a
    return linear, hidden, output


def sector_cost(method, distance, seen):
    if method == "nearest":
        return distance
    if method == "least_seen":
        return seen, distance
    linear, hidden, output = fit_models()
    x, y = min(distance / 350, 1), seen / (seen + 5)
    if method == "linear":
        return linear[0] + linear[1]*x + linear[2]*y
    return output[0] + sum(w*tanh(b + a*x + c*y)
                           for w, (b, a, c) in zip(output[1:], hidden))
