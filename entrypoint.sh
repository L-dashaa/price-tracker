#!/bin/sh
# Entrypoint for the price tracker.
#
# Behaviour:
#   - If RUN_INTERVAL_SECONDS is set, run on a loop forever, sleeping between runs
#     (turns the container into a self-scheduling scraper).
#   - Otherwise, run once and exit (good for an external scheduler or a CronJob).
#
# All arguments are forwarded to main.py, e.g. `--pages 3 --export`.

set -e

if [ -n "$RUN_INTERVAL_SECONDS" ]; then
    echo "Scheduled mode: running every ${RUN_INTERVAL_SECONDS}s. Args: $*"
    while true; do
        # Don't let one failed run kill the loop.
        python main.py "$@" || echo "Run failed; retrying after the interval."
        echo "Sleeping ${RUN_INTERVAL_SECONDS}s until next run..."
        sleep "$RUN_INTERVAL_SECONDS"
    done
else
    echo "One-shot mode. Args: $*"
    exec python main.py "$@"
fi
