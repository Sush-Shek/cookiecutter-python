"""Settings validation tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from {{ cookiecutter.package_name }}.config import Settings


def test_defaults(settings: Settings) -> None:
    assert settings.app_env == "test"
    assert settings.otel_service_name == "{{ cookiecutter.project_slug }}"


def test_invalid_environment_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="staging")  # type: ignore[arg-type,call-arg]
