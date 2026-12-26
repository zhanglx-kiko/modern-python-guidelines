"""The regular and free-threaded builds must never substitute for each other."""

import sys
import sysconfig
from types import SimpleNamespace

import pytest

from tools.verify import _verify_interpreter


def test_build_identity_and_runtime_gil(monkeypatch: pytest.MonkeyPatch) -> None:
    version = ".".join(map(str, sys.version_info[:3]))
    monkeypatch.setattr(sysconfig, "get_config_var", lambda name: 0)
    monkeypatch.setattr(sys, "_is_gil_enabled", lambda: True, raising=False)
    assert _verify_interpreter(version).passed
    assert not _verify_interpreter(version + "t").passed
    assert not _verify_interpreter(version + "rc1").passed
    assert not _verify_interpreter("3.14.999").passed
    monkeypatch.setattr(sysconfig, "get_config_var", lambda name: 1)
    assert not _verify_interpreter(version).passed
    assert not _verify_interpreter(version + "t").passed
    assert not _verify_interpreter(None).passed
    monkeypatch.setattr(sys, "_is_gil_enabled", lambda: False)
    assert _verify_interpreter(version + "t").passed
    assert not _verify_interpreter(version).passed
    monkeypatch.delattr(sys, "_is_gil_enabled")
    assert not _verify_interpreter(version + "t").passed


def test_reject_nonfinal_and_other_implementations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("platform.python_implementation", lambda: "PyPy")
    assert not _verify_interpreter(None).passed
    monkeypatch.setattr("platform.python_implementation", lambda: "CPython")
    candidate = SimpleNamespace(major=3, minor=14, micro=11, releaselevel="candidate")
    monkeypatch.setattr(sys, "version_info", candidate)
    assert not _verify_interpreter("3.14.11").passed
    assert not _verify_interpreter("3.14.11t").passed
