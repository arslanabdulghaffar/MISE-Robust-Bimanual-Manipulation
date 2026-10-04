**Table S5. Strong-contrast rejected classes and legal sets**

| Fit | First boundary | Prediction | Legal set | Episodes | Denominator scope |
| --- | --- | --- | --- | --- | --- |
| 42 | 1 | 6 | [1] | 26 | 30 episodes/model; reached-boundary denominator differs |
| 42 | 3 | 6 | [2, 3] | 4 | 30 episodes/model; reached-boundary denominator differs |
| 123 | 4 | 6 | [3, 4] | 30 | 30 episodes/model; reached-boundary denominator differs |
| 2026 | 4 | 2 | [3, 4] | 30 | 30 episodes/model; reached-boundary denominator differs |
| 3407 | 4 | 2 | [3, 4] | 30 | 30 episodes/model; reached-boundary denominator differs |
| 7777 | 4 | 1 | [3, 4] | 1 | 30 episodes/model; reached-boundary denominator differs |
| 7777 | 4 | 2 | [3, 4] | 29 | 30 episodes/model; reached-boundary denominator differs |

At checkpoint 42, boundary 3 is reached in four strong episodes and rejects 4/4 conditional on reaching it, not 4/30 as a conditional rate. Checkpoints 2026/3407 give sequence 1,1,2,2 (lag/stall, not temporal regression). Post-veto transitions remain unobserved.
