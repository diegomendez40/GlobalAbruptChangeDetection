# Global Abrupt Change Detection

How quickly can two trailing windows identify a persistent shift in the mean of a noisy signal? This reproducible baseline compares three thresholds on the same simulated signals, with a stationary control and a single-sample spike.

The broader project explores abrupt changes in real data, inspired by my [PhD thesis on Neural-Kalman schemes](https://github.com/diegomendez40/PhD_Thesis_Diego_Mendez-Romero). This experiment uses a simple mean difference. It does not evaluate a Neural-Kalman model or test the market hypothesis.

## Run the experiment

From the repository root, use Python 3.12 and the standard library.

```sh
python3.12 -m unittest
python3.12 benchmark.py --runs 20 --seed 0 > results.csv
python3.12 benchmark.py --help
```

The CSV includes every experiment setting. The first seed and run count specify a consecutive range. To try a separate set of runs, change the seed to 20. Fix the thresholds before evaluating on fresh seeds.

## Results

The command above produced these results with seeds 0 through 19. Counts are totals across 20 runs per row. Mean delay is measured in samples over detected changes only. A dash means no matched changes.

| Signal | Threshold | Detected | Missed | False alarms | Mean delay |
| --- | ---: | ---: | ---: | ---: | ---: |
| rise | 0.6 | 19 | 1 | 5 | 2.105 |
| rise | 1.0 | 20 | 0 | 0 | 4.05 |
| rise | 1.5 | 20 | 0 | 0 | 6.85 |
| fall | 0.6 | 19 | 1 | 5 | 2.632 |
| fall | 1.0 | 20 | 0 | 0 | 4.75 |
| fall | 1.5 | 20 | 0 | 0 | 7.1 |
| stable | 0.6 | 0 | 0 | 6 | — |
| stable | 1.0 | 0 | 0 | 0 | — |
| stable | 1.5 | 0 | 0 | 0 | — |
| spike | 0.6 | 0 | 0 | 12 | — |
| spike | 1.0 | 0 | 0 | 0 | — |
| spike | 1.5 | 0 | 0 | 0 | — |

At 0.6, the detector responded sooner on matched rises but missed one rise and raised five false alarms on those runs. At 1.0 and 1.5 it caught all rises and falls without false alarms in this sample. The higher threshold delayed responses in both directions.

## How to read the benchmark

- Each series contains 200 samples with independent Gaussian noise of standard deviation 0.5. At zero-based index 100, a persistent step changes the mean by +2 or −2. The controls have either no change or a one-sample +2 spike. Each scenario uses the same noise sequence for a given seed.
- At time t, the score is the absolute difference between the means of two consecutive windows of 10 samples ending at t. The first score appears at index 19. No future samples enter that score.
- A crossing from below to at or above the threshold triggers an alarm if at least 20 samples have elapsed since the previous alarm. A crossing suppressed during cooldown does not trigger a delayed alarm.
- Each alarm can match one change, from the change index through 15 samples later, inclusive. Delay is the alarm index minus the change index. Early, late and duplicate alarms count as false alarms. Any alarm on either control also counts as false.

See [signal generation and detection](detection.py) and [the comparison loop](benchmark.py). The noise model, fixed change size and small seed range limit what these results say about other signals. This comparison does not select or validate a production threshold.
