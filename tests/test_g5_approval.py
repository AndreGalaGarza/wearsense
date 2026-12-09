"""The launcher accepts only each student's own exact approval of one commit."""

from __future__ import annotations

import importlib.util

import pytest

from conftest import REPO_ROOT

spec = importlib.util.spec_from_file_location("g5", REPO_ROOT / "scripts/g5_approval.py")
g5 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g5)
SHA = "0123456789ab" + "0" * 28


def _c(login, body, url="u"):
    return {"user": {"login": login}, "body": body, "html_url": f"{url}-{login}"}


GOOD = [_c("AndreGalaGarza", "G5 APPROVE 0123456789ab"),
        _c("shirleytor", "G5 APPROVE 0123456789ab\r\nlooks fine")]


def test_both_exact_approvals() -> None:
    assert g5.find_approvals(GOOD, SHA) == ("u-AndreGalaGarza", "u-shirleytor")


@pytest.mark.parametrize("comments", [
    GOOD[:1], GOOD[1:], [GOOD[0], GOOD[0]],
    [GOOD[0], _c("someone", "G5 APPROVE 0123456789ab")],
    [GOOD[0], _c("shirleytor", "> G5 APPROVE 0123456789ab")],
    [GOOD[0], _c("shirleytor", "please reply:\nG5 APPROVE 0123456789ab")],
    [GOOD[0], _c("shirleytor", "G5 APPROVE ffffffffffff")],
    [GOOD[0], _c("shirleytor", "")],
    GOOD + [_c("shirleytor", "G5 HOLD 0123456789ab")]])
def test_anything_else_blocks(comments) -> None:
    assert g5.find_approvals(comments, SHA) is None
