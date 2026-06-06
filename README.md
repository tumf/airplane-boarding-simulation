# Airplane Boarding Simulation

Single-aisle airplane boarding strategy simulator.

This repository was created to compare the common claim that random boarding can be faster than back-to-front boarding. The main comparison here includes a more airline-like `rear-middle-front groups` strategy: rear block first, middle block second, front block last, with passengers random inside each block.

## Strategies

- `random`
- `strict back-to-front by row`
- `window-middle-aisle`
- `rear-middle-front groups`
- `rear-middle-front + WMA inside groups`

## Model assumptions

- Aircraft: 30 rows x 6 seats = 180 passengers
- Single aisle
- Rear block: rows 20-30
- Middle block: rows 10-19
- Front block: rows 1-9
- Random ordering inside each block for the airline-like group strategy
- Carry-on stowage time is randomized
- Seat interference is modeled when aisle or middle passengers are already seated

This is a small transparent model, not a full physical passenger simulation.

## Run

```bash
python3 boarding_sim.py
```

Run with more simulations:

```bash
python3 boarding_sim.py --runs 10000 --seed 42
```

## Example result

With the default 1000 runs:

```text
Assumptions: 30 rows x 6 seats, single aisle, rear=rows 20-30 / middle=10-19 / front=1-9, 1000 Monte Carlo runs.

strict back-to-front by row: mean=4.5 min, stdev=0.1, p10-p90=4.3-4.7 min, relative=0.78x
rear-middle-front + WMA inside groups: mean=5.1 min, stdev=0.2, p10-p90=4.8-5.4 min, relative=0.88x
rear-middle-front groups: mean=5.8 min, stdev=0.3, p10-p90=5.4-6.2 min, relative=1.00x
window-middle-aisle: mean=6.2 min, stdev=0.3, p10-p90=5.8-6.5 min, relative=1.06x
random: mean=7.4 min, stdev=0.4, p10-p90=6.8-8.0 min, relative=1.27x
```

## Interpretation

In this model, realistic rear-middle-front group boarding is faster than fully random boarding.

Strict row-by-row back-to-front boarding is fastest here, but it is also less realistic because it assumes passengers line up in exact row order. Actual airline operations usually call broad groups, not exact row sequences.
