# Study map

The current manuscript is **MiSE: A Paired Evaluation of Visual Monitoring and Recovery After a Simulated Bimanual Handoff**. Its analysis is in [`journal/`](../journal/README.md).

| Material | Role |
|---|---|
| D4 | Executed frozen-monitor comparison: 3,600 branches, 100 sources, three conditions. |
| D5 | Executed supervision and authorization comparison: 19,600 branches, 500 distinct final sources, 700 source-condition assignments. |
| D6, D7, D7b | Development and feasibility studies. Failed screens, missing outcomes, and inadequate coverage remain explicit. |
| Earlier progress classifier | Historical language-conditioned task-progress gate. Not the language-free D5 model and not a learned motor controller. |
| Ten-seed demonstration | Earlier task demonstration under a bounded configuration. Not an estimate of D4/D5 performance. |
| Intel benchmarks | Prepared-input inference on retained samples for an earlier model. Not end-to-end robot-task latency. |
| D1, D2, D3 and older analyses | Historical studies with their own denominators, targets, and inferential status. D3 projections are not executed monitored-policy branches. |

The repository's earlier runtime and the journal's retained analysis are separate reproducibility layers. The journal package supports numerical reconstruction. A complete historical D4/D5 simulator replay is not supplied. Internal review documents under `docs/research/` record development decisions; they are not evidence of acceptance or external journal peer review.

Raw historical records retain their identifiers and chronology. No historical numerical result or recorded failure was rewritten for presentation.
