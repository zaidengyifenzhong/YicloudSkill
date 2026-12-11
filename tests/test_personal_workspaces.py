import json

import httpx
import pytest
from click.testing import CliRunner

from yicloud.cli import main
from yicloud.client import YicloudClient
from yicloud.config import read_state, write_state


@pytest.fixture(autouse=True)
def profiles():
    write_state(
        {
            "accounts": {
                "work": {"public_key": "work-public", "secret_key": "work-secret"},
                "other": {"public_key": "other-public", "secret_key": "other-secret"},
            },
            "current": "other",
            "contexts": {"lab": {"account": "work", "project": "p", "zone": "z"}},
            "current_context": "lab",
        }
    )


@pytest.fixture
def mock_api(monkeypatch):
    def install(handler):
        def client(account):
            return YicloudClient(account, transport=httpx.MockTransport(handler))

        monkeypatch.setattr("yicloud.cli_support.YicloudClient", client)

    return install


def ok(data):
    return httpx.Response(200, json={"Code": 0, "Data": data})


@pytest.mark.parametrize("by_name", [False, True])
def test_mine_resolves_identity_once_and_filters_each_page(mock_api, by_name):
    row = {"Name": "dev", "WorkspaceId": "w", "Project": "p", "ZoneId": "z", "Status": "Running"}
    calls = []

    def handler(request):
        action = request.url.path.split("/")[-1]
        calls.append(action)
        params = request.url.params
        assert request.method == "GET"
        assert request.headers["X-OGW-PUBLIC-KEY"] == "work-public"
        assert params["Project"] == "p"
        if action == "ListJobs":
            assert dict(params) == {"Project": "p", "ZoneId": "z", "Self": "true", "Limit": "5"}
            jobs = [{"Creator": "alice"}, {"Creator": "alice", "RealCreator": "alice"}]
            return ok({"Items": jobs, "Total": 35})
        if action == "ListWorkspaces":
            assert params["ZoneId"] == "z" and params["Creator"] == "alice"
            workspace = (
                row if params["Offset"] == "1" else dict(row, Name="another", WorkspaceId="v")
            )
            return ok({"Items": [workspace], "Total": 2})
        assert action == "GetWorkspace"
        assert params["WorkspaceId"] == "w" and "Creator" not in params
        return ok(row)

    mock_api(handler)
    command = ["status", "dev", "--by-name"] if by_name else ["list", "--all"]
    result = CliRunner().invoke(main, ["--json", "workspace", *command, "--mine"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)["data"]
    assert (data if by_name else data["Items"][1]) == row
    assert calls == ["ListJobs", "ListWorkspaces", "ListWorkspaces"] + (
        ["GetWorkspace"] if by_name else []
    )
    assert "platform_username" not in read_state()["accounts"]["work"]


@pytest.mark.parametrize(
    "status,data",
    [
        (200, {"Items": [], "Total": 0}),
        (200, {"Items": [{"Creator": "alice"}, {"Creator": "bob"}]}),
        (200, {"Items": [{"Creator": "alice", "RealCreator": "bob"}]}),
        (200, {"Items": [{"Creator": "alice"}, {}]}),
        (403, None),
    ],
)
def test_unconfirmed_identity_is_an_error_before_workspace_query(mock_api, status, data):
    def handler(request):
        assert request.url.path.endswith("/ListJobs")
        return ok(data) if status == 200 else httpx.Response(status)

    mock_api(handler)
    result = CliRunner().invoke(main, ["--json", "workspace", "list", "--all", "--mine"])
    assert result.exit_code == 1
    payload = json.loads(result.output)
    assert payload["ok"] is False and "username is unconfirmed" in payload["error"]["message"]
    assert "account set-username" in payload["error"]["hints"][-1]


@pytest.mark.parametrize("override", [None, "auth", "region", "host", "account"])
def test_saved_username_is_reused_only_for_its_profile_and_route(mock_api, monkeypatch, override):
    runner = CliRunner()
    saved = runner.invoke(main, ["account", "set-username", "work", "confirmed-user"])
    assert saved.exit_code == 0, saved.output
    assert "platform_username" not in read_state()["accounts"]["other"]
    if override == "auth":
        monkeypatch.setenv("YICLOUD_AUTHN_TOKEN", "environment-token")
    options = {
        "region": ["--region", "other-region"],
        "host": ["--host", "https://other.invalid"],
        "account": ["--account", "other"],
    }.get(override, [])
    current = runner.invoke(main, ["--json", *options, "account", "current"])
    assert current.exit_code == 0, current.output
    data = json.loads(current.output)["data"]
    assert data.get("platform_username") == ("confirmed-user" if override is None else None)

    def handler(request):
        if override is None:
            assert request.url.path.endswith("/ListWorkspaces")
            assert request.url.params["Creator"] == "confirmed-user"
            return ok({"Items": [], "Total": 0})
        assert request.url.path.endswith("/ListJobs")
        return ok({"Items": [], "Total": 0})

    mock_api(handler)
    result = runner.invoke(main, ["--json", *options, "workspace", "list", "--mine", "--all"])
    assert result.exit_code == (0 if override is None else 1), result.output


@pytest.mark.parametrize(
    "command",
    [
        ["list", "--set", 'Creator="other"'],
        ["list", "--file", "-"],
        ["status", "w"],
        ["status", "dev", "--by-name", "--lookup-set", 'Creator="other"'],
    ],
)
def test_mine_rejects_incompatible_options_before_http(mock_api, command):
    def handler(_):
        pytest.fail("Invalid personal workspace query must fail before HTTP")

    mock_api(handler)
    result = CliRunner().invoke(main, ["--json", "workspace", *command, "--mine"])
    assert result.exit_code == 1
    assert json.loads(result.output)["error"]["kind"] == "input"
