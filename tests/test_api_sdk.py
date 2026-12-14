"""Public SDK tests (Phase 2, Unit 1).

The SDK must wrap the trusted kernel/certificate path, keep the 13
verification dimensions separate, and never let a caller collapse a
result into a bare VERIFIED.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica import SemanticProject, VerificationResult, __version__
from semantica.api import DIMENSIONS

AGE_SOURCE = "A person must be at least 18 years old."


def test_version_still_exposed():
    assert __version__ == "0.1.0"


def test_open_missing_project_fails():
    with pytest.raises(FileNotFoundError):
        SemanticProject.open("/nonexistent/semantica/project")


def test_verify_correct_candidate(tmp_path):
    project = SemanticProject.open(tmp_path)
    result = project.verify(AGE_SOURCE, "must(age ≥ 18)")
    assert isinstance(result, VerificationResult)
    assert result.state == "VERIFIED"
    assert result.certificate is not None
    ok, problems = project.replay_certificate(result.certificate)
    assert ok, problems


def test_verify_wrong_candidate_refuted_with_counterexample(tmp_path):
    project = SemanticProject.open(tmp_path)
    result = project.verify(AGE_SOURCE, "must(age > 18)")
    assert result.state == "REFUTED"
    assert result.counterexample == {"age": 18}


def test_dimensions_are_separate_and_never_all_verified(tmp_path):
    project = SemanticProject.open(tmp_path)
    result = project.verify(AGE_SOURCE, "must(age ≥ 18)")
    assert set(result.to_json()["dimensions"]) == set(DIMENSIONS)
    assert len(DIMENSIONS) == 13
    # Formal correspondence is verified; dimensions this path does
    # not establish must say so instead of inheriting VERIFIED.
    assert result.dimension("formal_correspondence").status == "verified"
    assert result.dimension("independent_review_status").status == "not_checked"
    assert result.dimension("dependency_closure").status == "not_checked"
    assert result.dimension("formal_declaration_identity").status == "not_checked"


def test_verify_expressions_wraps_kernel(tmp_path):
    from semantica.parser import parse_model_text
    from semantica.sir import int_domain
    project = SemanticProject.open(tmp_path)
    domain = int_domain("age", 0, 150, unit="years")
    result = project.verify_expressions(
        parse_model_text("age ≥ 18"), parse_model_text("age ≥ 21"), domain)
    assert result.state == "REFUTED"
    assert result.counterexample == {"age": 18}
    assert result.certificate is None


def test_list_bindings_empty_project(tmp_path):
    project = SemanticProject.open(tmp_path)
    assert project.list_bindings() == []
    assert project.list_dimension_names() == list(DIMENSIONS)
