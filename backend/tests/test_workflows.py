"""The GitHub workflows keep the properties issue #87 asked for.

These are static checks on the YAML. They cannot prove a deploy works (only a run on main can),
but they fail if someone puts back `on: push`, `vercel@latest` or drops the permissions block.
"""

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")  # PyYAML comes in with uvicorn[standard]

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"


def load(name: str) -> dict:
    doc = yaml.safe_load((WORKFLOWS / name).read_text())
    doc["on"] = doc.pop(True)  # YAML 1.1 reads the bare key `on` as the boolean true
    return doc


@pytest.mark.parametrize("name", ["ci.yml", "deploy.yml"])
def test_token_is_read_only(name):
    assert load(name)["permissions"] == {"contents": "read"}


def test_ci_has_a_concurrency_group_that_never_cancels_main():
    conc = load("ci.yml")["concurrency"]
    assert "github.ref" in conc["group"]
    assert conc["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"


def test_deploy_runs_after_ci_not_on_push():
    ci, deploy = load("ci.yml"), load("deploy.yml")
    assert set(deploy["on"]) == {"workflow_run", "workflow_dispatch"}
    trigger = deploy["on"]["workflow_run"]
    assert trigger == {"workflows": [ci["name"]], "types": ["completed"], "branches": ["main"]}
    assert ci["on"]["push"] == {"branches": ["main"]}  # the CI run the deploy waits for


def test_deploy_requires_a_green_push_to_main_and_deploys_the_tested_commit():
    deploy = load("deploy.yml")
    job = deploy["jobs"]["deploy"]
    for needed in (
        "github.event_name == 'workflow_dispatch'",
        "github.event.workflow_run.conclusion == 'success'",
        "github.event.workflow_run.event == 'push'",
        "github.event.workflow_run.head_branch == 'main'",
        "github.event.workflow_run.head_repository.full_name == github.repository",
    ):
        assert needed in job["if"]
        assert needed in deploy["concurrency"]["group"]
    checkout = job["steps"][0]
    assert checkout["uses"].startswith("actions/checkout@")
    assert checkout["with"]["ref"] == "${{ github.event.workflow_run.head_sha || github.sha }}"


def test_vercel_cli_is_pinned_and_secret_name_is_unchanged():
    deploy = load("deploy.yml")
    text = (WORKFLOWS / "deploy.yml").read_text()
    assert re.fullmatch(r"\d+\.\d+\.\d+", deploy["env"]["VERCEL_CLI_VERSION"])
    run = deploy["jobs"]["deploy"]["steps"][-1]["run"]
    assert 'npx --yes "vercel@${VERCEL_CLI_VERSION}" deploy --prod' in run
    assert "vercel@latest" not in text
    assert re.findall(r"secrets\.(\w+)", text) == ["VERCEL_TOKEN"]
