# Current grid balance and map variation

Standard is the new default: Dragon claw/bite/breath 7/9/7 and attack +5, compared with Challenging 9/12/9 and +6. All hero statistics, action ranges and authorization checks are unchanged.

Same scripted controllers, tactical layout version 2, seeds 0–49, 12-round limit:

```json
[
  {
    "difficulty": "classic",
    "seeds": 50,
    "wins": 49,
    "mean_dragon_damage": 34.18
  },
  {
    "difficulty": "standard",
    "seeds": 50,
    "wins": 48,
    "mean_dragon_damage": 44.76
  },
  {
    "difficulty": "challenging",
    "seeds": 50,
    "wins": 37,
    "mean_dragon_damage": 57.12
  }
]
```

These are deterministic-controller benchmarks, not human or real-model win-rate predictions. New wall/trap/treasure layouts use a separate RNG derived from the recorded seed. Layout version 1 remains supported for historical replay. Tests check connectivity, safe spawns, privacy and reproducibility.
