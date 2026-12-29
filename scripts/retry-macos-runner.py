#!/usr/bin/env python3
"""Retry a Modules run only when a hosted macOS runner was never acquired."""

# Copyright 2026 otterIO contributors.
# SPDX-License-Identifier: Apache-2.0

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


MACOS_JOB_NAME = "macOS arm64 / selected packages"
GATE_JOB_NAME = "Modules gate"
ACQUISITION_MARKER = "not acquired by runner"
MAX_ATTEMPTS = 4
SUPPORTED_EVENTS = ("push", "pull_request")
PASSING_CONCLUSIONS = {"success", "skipped", "neutral"}


def fetch_json(base_url, path, token, method="GET", payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "openstor-kits-ci-retry",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        base_url.rstrip("/") + path, data=data, method=method, headers=headers
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
    return json.loads(body.decode("utf-8")) if body else {}


def decide(run, jobs, macos_annotations, current_head, max_attempts=MAX_ATTEMPTS):
    """Return whether this completed run is a retryable macOS acquisition failure."""
    if not isinstance(run, dict):
        return False, "workflow run payload is invalid"
    if run.get("conclusion") != "failure":
        return False, f"workflow conclusion is {run.get('conclusion')!r}"
    if run.get("event") not in SUPPORTED_EVENTS:
        return False, f"event {run.get('event')!r} is not automatically retried"
    attempt = run.get("run_attempt")
    if not isinstance(attempt, int) or attempt < 1:
        return False, f"run attempt is invalid: {attempt!r}"
    if attempt >= max_attempts:
        return False, f"run attempt {attempt} reached retry limit {max_attempts}"
    if not current_head or current_head != run.get("head_sha"):
        return False, "the tested commit is no longer the current head"
    by_name = {}
    for job in jobs if isinstance(jobs, list) else []:
        if isinstance(job, dict) and isinstance(job.get("name"), str):
            by_name[job["name"]] = job
    macos = by_name.get(MACOS_JOB_NAME)
    if macos is None:
        return False, "macOS job was not selected"
    gate = by_name.get(GATE_JOB_NAME)
    if gate is None or gate.get("conclusion") != "failure":
        return False, "Modules gate did not fail as the dependent job"
    for name, job in by_name.items():
        if name in (MACOS_JOB_NAME, GATE_JOB_NAME):
            continue
        conclusion = job.get("conclusion")
        if conclusion not in PASSING_CONCLUSIONS:
            return False, f"job {name!r} concluded {conclusion!r}; not a runner-only failure"
    if macos.get("conclusion") != "cancelled":
        return False, f"macOS job conclusion is {macos.get('conclusion')!r}"
    if macos.get("runner_id") not in (0, None) or macos.get("runner_name") not in ("", None):
        return False, "macOS job was assigned a runner, so acquisition did not fail"
    steps = macos.get("steps")
    if not isinstance(steps, list) or steps:
        return False, "macOS job executed steps, so acquisition did not fail"
    annotations = macos_annotations if isinstance(macos_annotations, list) else []
    if not any(
        isinstance(annotation, dict)
        and ACQUISITION_MARKER in str(annotation.get("message", "")).lower()
        for annotation in annotations
    ):
        return False, "hosted runner acquisition annotation is absent"
    return True, "hosted macOS runner was not acquired before any step ran"


def current_head(run, repo, fetch):
    event = run.get("event")
    if event == "push":
        branch = run.get("head_branch")
        if not isinstance(branch, str) or not branch:
            return None, "push run has no head branch"
        encoded = urllib.parse.quote(branch, safe="/")
        data = fetch("GET", f"/repos/{repo}/git/ref/heads/{encoded}")
        head = data.get("object", {}).get("sha") if isinstance(data, dict) else None
        return head, f"branch {branch}"
    if event == "pull_request":
        pulls = run.get("pull_requests")
        numbers = [
            pull.get("number")
            for pull in pulls if isinstance(pulls, list)
            if isinstance(pull, dict) and isinstance(pull.get("number"), int)
        ] if isinstance(pulls, list) else []
        if not numbers:
            return None, "pull request run has no pull request number"
        number = numbers[0]
        data = fetch("GET", f"/repos/{repo}/pulls/{number}")
        if not isinstance(data, dict) or data.get("state") != "open":
            state = data.get("state") if isinstance(data, dict) else None
            return None, f"pull request #{number} state is {state!r}"
        head = data.get("head", {}).get("sha") if isinstance(data.get("head"), dict) else None
        return head, f"pull request #{number}"
    return None, f"event {event!r} has no freshness check"


def list_jobs(repo, run_id, fetch):
    jobs = []
    page = 1
    while True:
        data = fetch(
            "GET",
            f"/repos/{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=100&page={page}",
        )
        page_jobs = data.get("jobs") if isinstance(data, dict) else None
        if not isinstance(page_jobs, list):
            raise ValueError("jobs response is missing the jobs array")
        jobs.extend(page_jobs)
        total = data.get("total_count", len(jobs))
        if not isinstance(total, int):
            raise ValueError("jobs response has an invalid total_count")
        if not page_jobs or len(jobs) >= total:
            return jobs
        page += 1


def attempt_retry(repo, token, api_url, event, fetch=None, max_attempts=MAX_ATTEMPTS):
    if fetch is None:
        def fetch(method, path, payload=None):
            return fetch_json(api_url, path, token, method=method, payload=payload)

    workflow_run = event.get("workflow_run") if isinstance(event, dict) else None
    run_id = workflow_run.get("id") if isinstance(workflow_run, dict) else None
    if not isinstance(run_id, int):
        raise ValueError("workflow_run event payload is missing a numeric run id")
    run = fetch("GET", f"/repos/{repo}/actions/runs/{run_id}")
    if not isinstance(run, dict):
        raise ValueError("workflow run response is invalid")
    if run.get("conclusion") != "failure":
        return False, f"workflow conclusion is {run.get('conclusion')!r}"
    if run.get("event") not in SUPPORTED_EVENTS:
        return False, f"event {run.get('event')!r} is not automatically retried"
    attempt = run.get("run_attempt")
    if not isinstance(attempt, int) or attempt < 1:
        return False, f"run attempt is invalid: {attempt!r}"
    if attempt >= max_attempts:
        return False, f"run attempt {attempt} reached retry limit {max_attempts}"

    head, source = current_head(run, repo, fetch)
    if not head or head != run.get("head_sha"):
        return False, f"tested commit is not the current head of {source}"

    jobs = list_jobs(repo, run_id, fetch)
    macos = next((job for job in jobs
                  if isinstance(job, dict) and job.get("name") == MACOS_JOB_NAME), None)
    if macos is None or not isinstance(macos.get("id"), int):
        return False, "macOS job was not selected"
    annotations = fetch(
        "GET", f"/repos/{repo}/check-runs/{macos['id']}/annotations?per_page=100"
    )
    if not isinstance(annotations, list):
        raise ValueError("annotations response is not an array")
    eligible, reason = decide(run, jobs, annotations, head, max_attempts=max_attempts)
    if not eligible:
        return False, reason
    fetch(
        "POST",
        f"/repos/{repo}/actions/runs/{run_id}/rerun-failed-jobs",
        {"enable_debug_logging": False},
    )
    return True, (
        f"requested retry attempt {attempt + 1}/{max_attempts} for run {run_id}: {reason}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", default=os.environ.get("GITHUB_EVENT_PATH"))
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument("--api-url", default=os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    parser.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS)
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not args.event or not args.repo or not token:
        parser.error("GITHUB_EVENT_PATH, GITHUB_REPOSITORY and GITHUB_TOKEN are required")
    if args.max_attempts < 2:
        parser.error("--max-attempts must be at least 2")
    try:
        with open(args.event, encoding="utf-8") as stream:
            event = json.load(stream)
        retried, reason = attempt_retry(
            args.repo, token, args.api_url, event, max_attempts=args.max_attempts
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError,
            urllib.error.HTTPError, urllib.error.URLError) as error:
        print(f"macOS runner retry failed: {error}", file=sys.stderr)
        return 1
    print(("Retry triggered: " if retried else "Retry skipped: ") + reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
