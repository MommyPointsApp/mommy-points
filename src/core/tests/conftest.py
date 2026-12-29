import pytest
from django.core import mail


@pytest.fixture(autouse=True)
def clear_mail():
    mail.outbox = []
    yield
    mail.outbox = []


@pytest.fixture(autouse=True)
def use_locmem_email(settings):
    settings.MAILERS = {
        "default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}
    }
