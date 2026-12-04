"""Exercise the handoff and recall through independent CLI processes."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4

from agent import FIXTURES, positive_integer


def expect(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ttl", type=positive_integer, default=15)
    args = parser.parse_args()
    namespace = f"replay-{uuid4().hex[:12]}"
    agent = Path(__file__).with_name("agent.py")
    print(f"Namespace: {namespace}", flush=True)

    def worker(*command, profile="primary", show=True):
        result = subprocess.run(
            [sys.executable, str(agent), "--profile", profile, *command],
            env={**os.environ, "LAB_NAMESPACE": namespace},
            check=True, stdout=subprocess.PIPE, text=True,
        )
        trace = json.loads(result.stdout)
        if show:
            print(json.dumps(trace), flush=True)
        return trace

    def decision_is(trace, fixture_name):
        expected = FIXTURES["decisions"][fixture_name]
        actual = trace["decision"]
        for field in ("memory_id", "source_id", "answer"):
            expect(
                actual and actual[field] == expected[field],
                f"Expected {field}={expected[field]!r}, got {actual!r}",
            )

    fixture = FIXTURES["handoff"]
    thread = fixture["thread"]
    next_thread = fixture["next_thread"]
    question = FIXTURES["query"]

    worker("init")
    original = worker("save", "original")
    worker("save", "unrelated")
    collision = worker("save", "collision", profile="collision")
    expect(original["memory_key"] != collision["memory_key"], "Repository keys collided")

    first = worker("handoff", thread, fixture["release_id"], fixture["pending_check"], "--ttl", str(args.ttl))
    second = worker("resume", thread)
    expect(first["worker_pid"] != second["worker_pid"], "Expected a new worker PID")
    expect(first["thread_key"] == second["thread_key"], "Worker resumed the wrong thread")
    expect(second["release_id"] == fixture["release_id"], "Release ID did not survive")
    expect(second["pending_check"] == fixture["pending_check"], "Pending check did not survive")
    expect(second["fixture_status"] == "passed", "Unexpected fixture status")
    expect(0 <= second["ttl_seconds"] <= first["ttl_seconds"] == args.ttl, "Unexpected thread TTL")

    fresh = worker("recall", next_thread, question)
    expect(fresh["ttl_seconds"] == -2 and fresh["pending_check"] is None, "Fresh thread inherited state")
    decision_is(fresh, "original")
    other = worker("recall", next_thread, question, profile="collision")
    decision_is(other, "collision")
    expect(
        other["decision"]["distance"] < fresh["decision"]["distance"],
        "Collision fixture must be closer to the query than the scoped decision",
    )

    replacement = worker("replace", "replacement")
    expect(replacement["memory_key"] == original["memory_key"], "Replacement changed the key")
    current = worker("recall", next_thread, question)
    decision_is(current, "replacement")
    expect(current["decision"]["memory_key"] == original["memory_key"], "Recall changed the key")

    deadline = monotonic() + args.ttl + 5
    while True:
        expired = worker("resume", thread, show=False)
        if expired["ttl_seconds"] == -2:
            break
        expect(monotonic() < deadline, "Original thread did not expire")
        sleep(0.5)
    print(json.dumps(expired), flush=True)
    expect(expired["release_id"] is None and expired["pending_check"] is None, "Expired thread retained state")
    decision_is(worker("recall", next_thread, question), "replacement")
    print("PASS: worker handoff, filtered recall, in-place replacement, and thread expiry")


if __name__ == "__main__":
    main()
