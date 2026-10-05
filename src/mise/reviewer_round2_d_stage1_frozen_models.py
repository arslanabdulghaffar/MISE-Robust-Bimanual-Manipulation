"""Explicit helper route for the private, unchanged scientific model module."""
from mise.reviewer_round2_d_stage1_bridge import load_frozen_module

_EXPORTED = {"CELLS", "FIT_SEEDS", "REGISTRY_PATH", "model_authority", "load_boundary_manifest",
             "load_d2_rows", "train_records", "seal_model_selection_registry"}


def __getattr__(name):
    if name not in _EXPORTED:
        raise AttributeError(name)
    return getattr(load_frozen_module("reviewer_round2_d_models"), name)
