#!/usr/bin/env bash
# Wait for both G5 approval comments on one commit, then freeze and train.
# Uses no AI. Safe to restart: finished fits are skipped.
# Usage: scripts/g5_watch_and_launch.sh <release-commit>
# Set G5_EVIDENCE_MEMBER1/2 only for approvals actually given outside GitHub.
set -uo pipefail
REPO=/home/asgala/projects/wearsense
RUN=/home/asgala/projects/wearsense-run
STORE=/home/asgala/backups/wearsense/runs
SLUG=AndreGalaGarza/wearsense
PY=$REPO/.venv/bin/python
mkdir -p "$STORE"
LOG=$STORE/launch.log
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
SHA=$(git -C "$REPO" rev-parse --verify "$1^{commit}") || { say "unknown commit $1"; exit 2; }

if [ -n "${G5_EVIDENCE_MEMBER1:-}" ] && [ -n "${G5_EVIDENCE_MEMBER2:-}" ]; then
  # Approvals given outside GitHub; the references below say exactly how.
  U1=$G5_EVIDENCE_MEMBER1; U2=$G5_EVIDENCE_MEMBER2
  say "approvals recorded outside GitHub for ${SHA:0:12}"
else
  say "waiting for 'G5 APPROVE ${SHA:0:12}' from both students"
  until URLS=$(gh api --paginate "repos/$SLUG/issues/comments" 2>>"$LOG" \
               | "$PY" "$(dirname "$0")/g5_approval.py" "$SHA"); do
    sleep 120
  done
  U1=$(sed -n 1p <<<"$URLS"); U2=$(sed -n 2p <<<"$URLS")
  say "both approvals found: $U1 $U2"
fi

if [ ! -d "$RUN" ]; then git -C "$REPO" worktree add --detach "$RUN" "$SHA" >>"$LOG" 2>&1; fi
[ "$(git -C "$RUN" rev-parse HEAD)" = "$SHA" ] || { say "STOP: $RUN is at another commit"; exit 2; }
[ -e "$RUN/data" ] || ln -s "$REPO/data" "$RUN/data"
cd "$RUN" || exit 2
"$PY" -m wearsense preflight >>"$LOG" 2>&1 || { say "STOP: preflight failed"; exit 2; }
if [ ! -f results/primary/freeze.json ]; then
  "$PY" -m wearsense freeze --member1 "Andre Gala-Garza" --member1-evidence "$U1" \
      --member2 "Shirley Toribio" --member2-evidence "$U2" >>"$LOG" 2>&1 \
      || { say "STOP: freeze refused"; exit 2; }
fi
cp results/primary/freeze.json "$STORE/freeze.json"
say "training started"
for attempt in 1 2 3; do
  "$PY" -m wearsense run --mirror "$STORE/primary" >>"$STORE/train.log" 2>&1
  code=$?
  say "runner attempt $attempt exit $code"
  [ $code -eq 0 ] && break
  sleep 60
done
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
tar -czf "$STORE/results-$STAMP.tar.gz" results && sha256sum "$STORE/results-$STAMP.tar.gz" >>"$STORE/SHA256SUMS"
say "finished with exit $code; results backup $STORE/results-$STAMP.tar.gz"
