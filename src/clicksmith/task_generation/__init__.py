"""Feature-task candidate generation, specification, reference patching, and test generation."""

from clicksmith.task_generation.candidates import generate_and_review_candidates
from clicksmith.task_generation.reference_patch import generate_reference_artifacts
from clicksmith.task_generation.specifications import build_task_spec
from clicksmith.task_generation.tests import build_feature_and_regression_tests

__all__ = [
    "build_feature_and_regression_tests",
    "build_task_spec",
    "generate_and_review_candidates",
    "generate_reference_artifacts",
]
