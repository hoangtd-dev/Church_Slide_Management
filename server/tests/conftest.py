from datetime import date

import pytest

from app.domain.layout import LayoutSettings
from app.domain.measure import TextMeasurer
from app.domain.models import ServiceConfig
from app.domain.slides.context import ComposeContext
from app.pptx.analyzer import analyze_template
from tests.factory import make_template


@pytest.fixture(scope="session")
def settings() -> LayoutSettings:
    return LayoutSettings()


@pytest.fixture(scope="session")
def measurer(settings) -> TextMeasurer:
    return TextMeasurer(settings)


@pytest.fixture(scope="session")
def template() -> bytes:
    return make_template()


@pytest.fixture(scope="session")
def analysis(template):
    return analyze_template(template)


@pytest.fixture
def context(analysis, settings, measurer) -> ComposeContext:
    return ComposeContext(analysis, settings, measurer)


@pytest.fixture
def config() -> ServiceConfig:
    return ServiceConfig(service_date=date(2026, 11, 29))
