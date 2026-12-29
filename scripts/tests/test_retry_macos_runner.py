#!/usr/bin/env python3
"""Regression tests for bounded retries of hosted macOS runner acquisition failures."""

# Copyright 2026 otterIO contributors.
# SPDX-License-Identifier: Apache-2.0

import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

import yaml


REPO = Path(__file__).resolve().parents[2]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


retry = load("retry_macos_runner", "retry-macos-runner.py")


class RetryDecisionTests(unittest.TestCase):
    def fixture(self):
        run = {
            "id": 52502430706,
            "conclusion": "failure",
            "event": "push",
            "head_branch": "main",
            "head_sha": "a" * 40,
            "run_attempt": 1,
            "pull_requests": [],
        }
        jobs = [
            {"name": "changes / Detect affected modules", "conclusion": "success"},
            {"name": retry.MACOS_JOB_NAME, "id": 42, "conclusion": "cancelled",
             "runner_id": 0, "runner_name": "", "steps": []},
            {"name": retry.GATE_JOB_NAME, "conclusion": "failure"},
            {"name": "sio / linux", "conclusion": "success"},
        ]
        annotations = [
            {"message": "The job was not acquired by Runner of type hosted even after multiple attempts"},
            {"message": "Due to capacity constraints, jobs targeting macOS arm64 runners may experience longer queue times."},
        ]
        return run, jobs, annotations

    def test_hosted_runner_acquisition_cancellation_is_retryable(self):
        run, jobs, annotations = self.fixture()
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertTrue(eligible, reason)

    def test_code_failure_is_never_retried(self):
        run, jobs, annotations = self.fixture()
        jobs[3]["conclusion"] = "failure"
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertFalse(eligible)
        self.assertIn("sio / linux", reason)

    def test_manual_cancellation_without_acquisition_annotation_is_not_retried(self):
        run, jobs, annotations = self.fixture()
        annotations = [{"message": "The run was canceled by someone"}]
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertFalse(eligible)
        self.assertIn("annotation", reason)

    def test_cancelled_job_with_assigned_runner_is_not_retried(self):
        run, jobs, annotations = self.fixture()
        jobs[1]["runner_id"] = 123
        jobs[1]["runner_name"] = "GitHub Actions 123"
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertFalse(eligible)
        self.assertIn("assigned a runner", reason)

    def test_cancelled_job_that_executed_steps_is_not_retried(self):
        run, jobs, annotations = self.fixture()
        jobs[1]["steps"] = [{"name": "Run tests", "conclusion": "cancelled"}]
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertFalse(eligible)
        self.assertIn("executed steps", reason)

    def test_stale_commit_is_not_retried(self):
        run, jobs, annotations = self.fixture()
        eligible, reason = retry.decide(run, jobs, annotations, "b" * 40)
        self.assertFalse(eligible)
        self.assertIn("no longer the current head", reason)

    def test_attempt_limit_is_enforced(self):
        run, jobs, annotations = self.fixture()
        run["run_attempt"] = retry.MAX_ATTEMPTS
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertFalse(eligible)
        self.assertIn("retry limit", reason)

    def test_missing_macos_job_is_not_retried(self):
        run, jobs, annotations = self.fixture()
        jobs = [job for job in jobs if job.get("name") != retry.MACOS_JOB_NAME]
        eligible, reason = retry.decide(run, jobs, annotations, run["head_sha"])
        self.assertFalse(eligible)
        self.assertIn("not selected", reason)

    def test_workflow_conclusion_must_be_failure(self):
        run, jobs, annotations = self.fixture()
        for conclusion in ("success", "cancelled", "skipped", None):
            run["conclusion"] = conclusion
            with self.subTest(conclusion=conclusion):
                eligible, _ = retry.decide(run, jobs, annotations, run["head_sha"])
                self.assertFalse(eligible)


class RetryWorkflowTests(unittest.TestCase):
    def test_retry_workflow_is_bounded_and_targets_modules(self):
        retry_document = yaml.load(
            (REPO / ".github/workflows/retry-macos-runner.yml").read_text(),
            Loader=yaml.BaseLoader,
        )
        modules_document = yaml.load(
            (REPO / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader
        )
        trigger = retry_document["on"]["workflow_run"]
        self.assertEqual(trigger["workflows"], [modules_document["name"]])
        self.assertEqual(trigger["types"], ["completed"])
        self.assertEqual(retry_document["permissions"]["actions"], "write")
        self.assertEqual(retry_document["permissions"]["checks"], "read")
        self.assertEqual(retry_document["permissions"]["contents"], "read")
        job = retry_document["jobs"]["retry"]
        self.assertIn("conclusion == 'failure'", job["if"])
        self.assertNotIn("continue-on-error", job)
        retry_script = (REPO / "scripts/retry-macos-runner.py").read_text()
        self.assertIn("rerun-failed-jobs", retry_script)
        self.assertIn("not acquired by runner", retry_script)

    def test_modules_gate_still_rejects_abandoned_macos_job(self):
        gate_spec = importlib.util.spec_from_file_location(
            "ci_gate_for_retry", REPO / "scripts" / "check-ci-gate.py"
        )
        gate = importlib.util.module_from_spec(gate_spec)
        sys.modules[gate_spec.name] = gate
        gate_spec.loader.exec_module(gate)
        needs = {
            "changes": {"result": "success",
                        "outputs": {"runtime": json.dumps(["md5-simd"])}},
            "modules": {"result": "success"},
            "macos": {"result": "abandoned"},
            "auxiliary": {"result": "success"},
        }
        errors = gate.verify(needs, [("modules", "runtime"), ("macos", "runtime"),
                                     ("auxiliary", "auxiliary")])
        self.assertTrue(errors)
        self.assertIn("macos: expected success, received abandoned", errors)


class RetryFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.calls = []
        self.run = {
            "id": 123,
            "conclusion": "failure",
            "event": "push",
            "head_branch": "main",
            "head_sha": "a" * 40,
            "run_attempt": 1,
            "pull_requests": [],
        }
        self.current = "a" * 40
        self.jobs = [
            {"name": retry.MACOS_JOB_NAME, "id": 42, "conclusion": "cancelled",
             "runner_id": 0, "runner_name": "", "steps": []},
            {"name": retry.GATE_JOB_NAME, "conclusion": "failure"},
        ]
        self.annotations = [
            {"message": "The job was not acquired by Runner of type hosted even after multiple attempts"}
        ]
        self.pull = {"state": "open", "head": {"sha": self.current}}

    def fetch(self, method, path, payload=None):
        self.calls.append((method, path, copy.deepcopy(payload)))
        if path.endswith("/actions/runs/123"):
            return copy.deepcopy(self.run)
        if "/git/ref/heads/" in path:
            return {"object": {"sha": self.current}}
        if "/pulls/" in path:
            return copy.deepcopy(self.pull)
        if "/actions/runs/123/jobs" in path:
            return {"total_count": len(self.jobs), "jobs": copy.deepcopy(self.jobs)}
        if "/check-runs/42/annotations" in path:
            return copy.deepcopy(self.annotations)
        if path.endswith("/actions/runs/123/rerun-failed-jobs") and method == "POST":
            return {}
        raise AssertionError(f"unexpected request {method} {path}")

    def execute(self, event=None):
        event = event or {"workflow_run": {"id": 123}}
        return retry.attempt_retry("openstor/openstor-kits", "token",
                                   "https://api.github.com", event, fetch=self.fetch)

    def test_current_push_run_triggers_rerun_failed_jobs(self):
        eligible, reason = self.execute()
        self.assertTrue(eligible, reason)
        self.assertIn("attempt 2/4", reason)
        posts = [call for call in self.calls if call[0] == "POST"]
        self.assertEqual(len(posts), 1)
        self.assertTrue(posts[0][1].endswith("/actions/runs/123/rerun-failed-jobs"))

    def test_newer_push_head_skips_rerun(self):
        self.current = "b" * 40
        eligible, reason = self.execute()
        self.assertFalse(eligible)
        self.assertIn("not the current head", reason)
        self.assertFalse(any(call[0] == "POST" for call in self.calls))

    def test_current_open_pull_request_triggers_rerun(self):
        self.run.update(event="pull_request", head_branch="feature",
                        pull_requests=[{"number": 7}])
        eligible, reason = self.execute()
        self.assertTrue(eligible, reason)
        self.assertTrue(any(call[0] == "POST" for call in self.calls))

    def test_closed_or_stale_pull_request_skips_rerun(self):
        self.run.update(event="pull_request", head_branch="feature",
                        pull_requests=[{"number": 7}])
        for pull in ({"state": "closed", "head": {"sha": self.current}},
                     {"state": "open", "head": {"sha": "b" * 40}}):
            with self.subTest(pull=pull):
                self.calls.clear()
                self.pull = pull
                eligible, _ = self.execute()
                self.assertFalse(eligible)
                self.assertFalse(any(call[0] == "POST" for call in self.calls))

    def test_workflow_dispatch_failure_is_not_retried(self):
        self.run["event"] = "workflow_dispatch"
        eligible, reason = self.execute()
        self.assertFalse(eligible)
        self.assertIn("not automatically retried", reason)
        self.assertFalse(any(call[0] == "POST" for call in self.calls))


if __name__ == "__main__":
    unittest.main()
