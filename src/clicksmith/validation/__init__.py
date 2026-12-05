"""Baseline, oracle, mutation, and quality-gate validation."""

from clicksmith.validation.baseline import (
    parse_pytest_output,
    run_pytest_in_repo,
    run_task_baseline_tests,
    run_upstream_baseline_suite,
)
from clicksmith.validation.mutation import run_mutation_check
from clicksmith.validation.oracle import run_oracle_validation
from clicksmith.validation.quality_gates import validate_task_package

__all__ = [
    "parse_pytest_output",
    "run_mutation_check",
    "run_oracle_validation",
    "run_pytest_in_repo",
    "run_task_baseline_tests",
    "run_upstream_baseline_suite",
    "validate_task_package",
]
