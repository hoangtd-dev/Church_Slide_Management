import stat

import pytest

from app.errors import AuthNotConfiguredError, TooManyAttemptsError, UnauthorizedError
from app.infra.disk_files import DiskFileStore
from app.infra.secret import load_or_create_secret
from app.services.auth import LOCK_SECONDS, MAX_FAILURES, AuthService

SECRET = b"s" * 32


class Clock:
    now = 1_000_000.0

    def __call__(self):
        return self.now


def service(username="admin", password="bi-mat", secret=SECRET, clock=None):
    return AuthService(username, password, lambda: secret, 3600, clock or Clock())


def test_token_is_valid_until_it_expires():
    clock = Clock()
    auth = service(clock=clock)
    token = auth.login("admin", "bi-mat")

    assert auth.verify(token)
    clock.now += 3601
    assert not auth.verify(token)


@pytest.mark.parametrize("forged", ["", "abc", "9999999999.", "9999999999.đ", "²." + "a" * 64])
def test_forged_tokens_are_rejected(forged):
    assert not service().verify(forged)


def test_expiry_cannot_be_extended():
    token = service().login("admin", "bi-mat")
    expires, signature = token.split(".")
    assert not service().verify(f"{int(expires) + 10_000}.{signature}")


@pytest.mark.parametrize(
    "changed", [{"password": "moi"}, {"username": "khac"}, {"secret": b"x" * 32}]
)
def test_changing_credentials_or_secret_ends_old_sessions(changed):
    token = service().login("admin", "bi-mat")
    assert not service(**changed).verify(token)


@pytest.mark.parametrize(("username", "password"), [("", "x"), ("admin", ""), ("", "")])
def test_nobody_gets_in_without_configured_credentials(username, password):
    auth = service(username, password)
    with pytest.raises(AuthNotConfiguredError):
        auth.login(username, password)
    assert not auth.verify(service().login("admin", "bi-mat"))


def test_repeated_failures_lock_login_for_a_while():
    clock = Clock()
    auth = service(clock=clock)
    for _ in range(MAX_FAILURES):
        with pytest.raises(UnauthorizedError):
            auth.login("admin", "sai")

    with pytest.raises(TooManyAttemptsError):
        auth.login("admin", "bi-mat")

    clock.now += LOCK_SECONDS + 1
    assert auth.verify(auth.login("admin", "bi-mat"))


def test_secret_is_created_once_and_kept_private(tmp_path):
    path = tmp_path / "data" / "session.key"
    files = DiskFileStore(path.parent)
    secret = load_or_create_secret(files)

    assert len(secret) == 32 and load_or_create_secret(files) == secret
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
