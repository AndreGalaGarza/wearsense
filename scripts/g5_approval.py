"""Find each student's G5 approval comment for one commit. Reads only.

An approval is a GitHub issue or pull-request comment, written from that
student's own account, whose FIRST line is exactly ``G5 APPROVE <sha12>``.
Any ``G5 HOLD <sha12>`` first line from either student blocks the launch.

Usage: ``gh api --paginate .../issues/comments | python scripts/g5_approval.py <sha>``
Prints two comment URLs (member1, member2) and exits 0 only when both approved.
"""

from __future__ import annotations

import json
import sys

APPROVERS = ("AndreGalaGarza", "shirleytor")  # member1, member2


def find_approvals(comments: list[dict], sha: str) -> tuple[str, str] | None:
    short = sha[:12]
    found: dict[str, str] = {}
    for comment in comments:
        login = comment["user"]["login"]
        lines = comment["body"].strip().splitlines()
        first = lines[0].strip() if lines else ""
        if login not in APPROVERS:
            continue
        if first == f"G5 HOLD {short}":
            return None
        if first == f"G5 APPROVE {short}":
            found.setdefault(login, comment["html_url"])
    if set(found) != set(APPROVERS):
        return None
    return found[APPROVERS[0]], found[APPROVERS[1]]


def main() -> int:
    decoder, text, comments = json.JSONDecoder(), sys.stdin.read().strip(), []
    while text:  # --paginate concatenates one JSON array per page
        page, end = decoder.raw_decode(text)
        comments += page
        text = text[end:].strip()
    result = find_approvals(comments, sys.argv[1])
    if result is None:
        return 1
    print(*result, sep="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
