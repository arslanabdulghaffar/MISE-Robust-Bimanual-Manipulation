**Table 3. Main study and population index**

| Study | Seed block | N / unit | Model | Endpoint / conclusion | Freeze / limitation |
| --- | --- | --- | --- | --- | --- |
| REC / REG | 2001–2100 | 100 matched; 5 recovery arms | none | Completion; default 96/100 | Historical; no prospective freeze |
| ROB / VIS | 3001–3100 | 100 matched × 4 severities | none | 91/62/31/12 successes | Joint factors; historical |
| HANDOFF-DIAG | Selected 3001–3100 | 50 cases / 28 seeds | none | 39 retention failures | Selected failures |
| READY-CONF | 5001–5100 | 100; 93 reached | none | TP56/FP0/TN27/FN10 | Threshold frozen; metadata caveat |
| DWELL-CONF | 7001–7100 | 100 × 3; 93 reached | none | 68/72/73; primary p=.1796875 | Prospective comparison |
| VLA-FIVE | 42,123,2026,3407,7777 (fits) | 4 test trajectories; 1,665 records | all 5 | 100% narrow-test accuracy | Corrected weighting; reused test |
| VLA-FRESH / OOD | 8001–8025 except 8024 | 24 successful sources; 10,080 records | all 5 | 97.3333% clean mean | Frozen; success-conditioned |
| VLA-CL50 | 9001–9050 | 50 × 7 = 350 episodes | all 5 + 2 controls | 47/50 in every arm | Frozen matched; no gate veto |
| VLA-CONTRAST (prior) | 9101–9130 | 30 × 4 = 120 episodes | 2026 | 29/30 clean; 0/30 strong | Earlier one-checkpoint study |
| Experiment A | 11001–11050 | 200 slots; 197 observed | 5 VLA + 5 image-only | 0/49 B3 invalid VLA rejects | Frozen; primary inference withheld |
| Experiment B | 12001–12030 | 450/450 gated; 29/30 ungated | all 5 | 30/30 clean/mod.; 0/30 strong | V4/V5 post-interruption amendment |
| ACT / Intel | 63000 / benchmark samples | 2 same-seed smokes / 300 calls/device | development / historical | 0/1 each / runtime only | Limited binding; secondary |

This compact index does not pool studies. Table S1 supplies scientific question, exact populations, models/checkpoints, controller revision, perturbation, endpoint, statistical unit, protocol chronology and source pointers for all 31 historical records plus Experiments A/B and A3. Matching controller blobs is not proof of historical executed repository HEAD.
