#!/usr/bin/env bash
# Show training progress without touching the run.
STORE=/home/asgala/backups/wearsense/runs
tmux has-session -t wearsense 2>/dev/null && echo "tmux session 'wearsense': alive" || echo "tmux session 'wearsense': NOT running"
pgrep -af "wearsense run" | head -3
tail -n 4 "$STORE/launch.log" 2>/dev/null
cat /home/asgala/projects/wearsense-run/results/primary/*/progress.json 2>/dev/null
grep -E "start fit|end fit|unit done|run " "$STORE/train.log" 2>/dev/null | tail -n 6
tail -n 2 "$STORE/train.log" 2>/dev/null
df -h /home | tail -1
