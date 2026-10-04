**Table 2. Registered six-phase schedule**

| Gate | Symbolic IDs | Operation | Arm | DAG needs | Legal set |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 ∥ 7 | Drawer / mug | A / B | none | {1} |
| 2 | 2 | Plate center | A | none | {1,2} |
| 3 | 3 | Retrieve spoon | A | 1 | {2,3} |
| 4 | 4 | Handoff | A + B | 3 | {3,4} |
| 5 | 5 | Spoon right | B | 4 | {4,5} |
| 6 | 6 | Fork left | A | 1 | {5,6} |

Legal sets apply after successful monotonic completion of prior phases. DAG dependencies do not encode every serialized controller-order constraint. Symbolic completion is [1,7,2,3,4,5,6].
