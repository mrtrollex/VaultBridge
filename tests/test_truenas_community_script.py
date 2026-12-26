"""Host-side guards and the published Community form. No live TrueNAS required."""

import io
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app import community_upgrade as upgrade
from scripts import upgrade_truenas_community as host
from tests.test_community_package import _render, _values
from tests.test_community_upgrade import action, commit
from tests.test_community_upgrade import backend as backend
from tests.test_community_upgrade import community as community
from tests.test_local_account import claim

ORIGIN = "https://vaultbridge.example.test"
PEER = "192.0.2.8"
NAME = "vaultbridge-test"


def split(previous):
    document = json.loads(previous[host.SPACE])
    document["spaces"][0]["semantic_data_path"] = "/data/index"
    return dict(previous, KNOWLEDGE_SPACES_JSON=json.dumps(document), VAULTBRIDGE_DATA_LAYOUT="split",
                STORAGE_IDENTITY_FILE="/data/operator/storage.json", APP_STATE_PATH="/data/state",
                APP_STATE_GUARD_PATH="/data/continuity", ACCOUNT_HTTPS_ORIGIN=ORIGIN, FORWARDED_ALLOW_IPS=PEER)


def test_update_render_and_edit(monkeypatch):
    values = _values()
    section = values["vaultbridge"]
    section.update(watch_enabled=True, watch_debounce_seconds=3)
    section["additional_envs"].extend([dict(name="ACCOUNT_HTTPS_ORIGIN", value=ORIGIN),
                                       dict(name="FORWARDED_ALLOW_IPS", value=""),
                                       dict(name="UNRELATED", value="preserve")])
    before = _render(values, monkeypatch)
    original = deepcopy(values)
    updated = host.updated_section(section, split(host.environment(section)))
    assert original == values
    values.update(vaultbridge=updated)
    assert updated == host.updated_section(updated, host.environment(updated))
    names = [entry["name"] for entry in updated["additional_envs"]]
    assert len(set(names)) == len(names) and not set(names) & {"SEMANTIC_DATA_PATH", "API_KEY", "API_KEY_PREVIOUS"}
    for cpu in (2, 3):
        values["resources"]["limits"]["cpus"] = cpu
        service = _render(values, monkeypatch)
        assert service["environment"] == split(before["environment"])
        for field in ("user", "image", "volumes", "ports"):
            assert service[field] == before[field]


@pytest.mark.parametrize("change", ["duplicate", "reserved", "blank", "masked", "missing", "fresh", "other"])
def test_profile_refusals(change):
    section = _values()["vaultbridge"]
    rows = section["additional_envs"]
    if change == "duplicate":
        rows.append(rows[0])
    elif change == "reserved":
        rows.append(dict(name="SEMANTIC_DATA_PATH", value="/data/index"))
    elif change == "blank":
        section["api_key"] = ""
    elif change == "masked":
        section["api_key_previous"] = "********"
    elif change == "missing":
        del section["api_key_previous"]
    elif change == "fresh":
        rows.clear()
    else:
        rows[0]["value"] = rows[0]["value"].replace('"default"', '"other"')
    with pytest.raises((host.Refused, KeyError)):
        host.environment(section)


def test_conflicting_storage_and_modes(tmp_path):
    values = _values()
    for path in ("vault", "data", "private"):
        (tmp_path / path).mkdir()
    values["ix_volumes"]["data"] = str(tmp_path / "data")
    values["storage"]["vault"] = dict(type="host_path", read_only=True,
                                      host_path_config=dict(path=str(tmp_path / "vault")))
    assert host.storage(values, tmp_path / "private")["/vault"]["read_only"]
    with pytest.raises(host.Refused):
        host.storage(values, tmp_path / "data")
    values["ix_volumes"]["data"] = str(tmp_path / "vault")
    with pytest.raises(host.Refused):
        host.storage(values, tmp_path / "private")


@pytest.mark.parametrize("acl", [True, False])
@pytest.mark.parametrize("name", ["vault", "data"])
def test_host_path_selection(installed, acl, name, tmp_path):
    source = installed.config["ix_volumes"][name]
    other = str(tmp_path / "private")
    options = dict(acl_enable=acl, path=other if acl else source, acl=dict(path=source if acl else other))
    installed.config["storage"][name] = dict(type="host_path", host_path_config=options)
    assert host.storage(installed.config, installed.path.parent)["/" + name]["source"] == source
    del (options["acl"] if acl else options)["path"]
    with pytest.raises(host.Refused):
        installed.run()
    assert not installed.jobs


@pytest.mark.parametrize("user", ["568:568", "1000:1000"])
def test_offline_request_is_private(monkeypatch, user):
    section = _values()["vaultbridge"]
    previous = host.environment(section)
    run = Mock(return_value=SimpleNamespace(returncode=0, stdout=b"{}"))
    monkeypatch.setattr(host.subprocess, "run", run)
    host.offline(dict(user=user, image_id="sha256:example",
                      mounts={"/vault": dict(source="/mnt/example", read_only=True)}), "prepare", previous)
    args, = run.call_args.args
    assert "--network=none" in args and "--log-driver=none" in args
    assert user in args and "type=bind,src=/mnt/example,dst=/vault,readonly" in args
    assert [args[i + 1] for i, arg in enumerate(args) if arg == "--group-add"] == ["568"]
    assert not any(previous[k] in str(args) for k in ("API_KEY", "API_KEY_PREVIOUS"))
    assert json.loads(run.call_args.kwargs["input"])["previous"] == previous


def test_redirect_refused(monkeypatch):
    monkeypatch.setattr(host.sys, "stdout", SimpleNamespace(isatty=lambda: False))
    with pytest.raises(host.Refused):
        host.private_terminal()


@pytest.mark.parametrize("state", ["unclaimed", "claimed", "unrelated"])
def test_interrupted_account_preview_and_resume(community, monkeypatch, state):
    ticket, handoff = commit(community, action(), monkeypatch)
    store = upgrade.AccountStore(upgrade.Settings.from_env(handoff.environment))
    if state == "claimed":
        claim(store, handoff.proof.get_secret_value())
    if state == "unrelated":
        guard = store._guard_value()
        guard[1] = ".upgrade-" + "0" * 32
        store._write_guard(guard)

    # Force dirty pages to disk, then lose the process before commit or close.
    subprocess.run([sys.executable, "-c", """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("PRAGMA cache_size=2")
db.execute("BEGIN IMMEDIATE")
db.execute("UPDATE installation SET epoch=hex(zeroblob(131072))")
os._exit(0)
""", str(store.database)], check=True)
    journal = store.database.with_name(store.database.name + "-journal")
    before = [p.read_bytes() for p in (store.database, journal, store.guard)]
    with closing(sqlite3.connect(store.database.as_uri() + "?mode=ro", uri=True)) as db:
        with pytest.raises(sqlite3.OperationalError) as error:
            store._account(db)
        assert error.value.sqlite_errorcode == sqlite3.SQLITE_READONLY_ROLLBACK

    def run(operation, pending):
        request = dict(previous=community, action=operation, ticket=pending, origin=ORIGIN, peer=PEER)
        output = io.StringIO()
        with monkeypatch.context() as patch:
            patch.setattr(sys, "path", sys.path.copy())
            patch.setattr(sys, "stdin", io.StringIO(json.dumps(request)))
            patch.setattr(sys, "stdout", output)
            exec(host.RUNNER, {})
        return json.loads(output.getvalue())

    pending = asdict(ticket)
    for wrong in (None, dict(pending, account_identity=[]), dict(pending, profile="wrong")):
        with pytest.raises(SystemExit) as refused:
            run("preview", wrong)
        assert refused.value.code == 20
    with pytest.raises(sqlite3.OperationalError):
        run("verify", pending)
    assert run("preview", pending)["account_check_deferred"] is True
    assert before == [p.read_bytes() for p in (store.database, journal, store.guard)]
    if state != "unclaimed":
        with pytest.raises(upgrade.UpgradeError):
            run("complete", pending)
        assert store.guard.read_bytes() == before[2]
        if state == "claimed":
            with pytest.raises(SystemExit) as refused:
                run("preview", pending)
            assert refused.value.code == 21
        return
    result = run("complete", pending)
    assert not journal.exists() and store._checked_database() == ticket.account_identity
    assert "account_check_deferred" not in run("verify", pending)
    claim(store, result["proof"])


def published(*ips, port=30491, protocol="tcp", target=8000):
    return [dict(protocol=protocol, container_port=target,
                 host_ports=[dict(host_ip=ip, host_port=port) for ip in ips])]


@pytest.mark.parametrize("web,actual", [
    ({}, published("::", "0.0.0.0")),
    (dict(host_ips=[]), published("0.0.0.0", "::")),
    (dict(host_ips=["0.0.0.0"]), published("0.0.0.0")),
    (dict(host_ips=["::"]), published("::")),
    (dict(host_ips=["192.0.2.1", "2001:db8::1"]), published("2001:db8:0::1", "192.0.2.1")),
    (dict(bind_mode="exposed"), []),
    (dict(bind_mode=""), []),
])
def test_published_port_semantics(web, actual, monkeypatch):
    config = _values()
    saved = config["network"]["web_port"]
    saved.update(web)
    rendered = _render(config, monkeypatch)
    addresses = []
    for port in rendered.get("ports", []):
        assert port["protocol"] == "tcp" and port["target"] == 8000 and port["published"] == 30491
        addresses.extend([port["host_ip"]] if "host_ip" in port else ["0.0.0.0", "::"])
    assert sorted(addresses) == sorted((web.get("host_ips") or ["0.0.0.0", "::"]) if actual else [])
    host.check_ports(saved, actual)


@pytest.mark.parametrize("change", ["digest", "key", "user", "mode", "source", "app", "image", "groups", "extra"])
def test_real_selection_must_match_saved_form_and_pin(monkeypatch, change):
    config = _values()
    if change in ("groups", "extra"):
        config["run_as"] = dict(user=1000, group=1000)
    pin = "sha256:" + "a" * 64
    ref = host.REPOSITORY + "@" + pin
    service = dict(service_name="vaultbridge", state="running", id="b" * 64, image=ref,
                   port_config=published("::", "0.0.0.0"))
    app = dict(id=NAME, metadata={"app_version": "1.7.2-test"}, active_workloads={"container_details": [service]})
    rendered = _render(config, monkeypatch)
    assert rendered["group_add"] == [568]
    env = rendered["environment"]
    labels = {"com.docker.compose.project": "ix-" + NAME, "com.docker.compose.service": "vaultbridge"}
    definition = dict(User=rendered["user"], Image=ref, Labels=labels, Env=[f"{k}={v}" for k, v in env.items()])
    volumes = [dict(Type="bind", Destination="/" + k, Source=v, RW=True) for k, v in config["ix_volumes"].items()]
    container = dict(State={"Running": True}, Config=definition, Image="local", Mounts=volumes,
                     HostConfig={"GroupAdd": ["568"]})
    image = dict(Id="local", RepoDigests=[ref])
    mounts = {"/" + k: dict(source=v, read_only=False) for k, v in config["ix_volumes"].items()}
    monkeypatch.setattr(host, "docker", lambda kind, *_: json.dumps([container if kind == "container" else image]))
    assert host.running_image(app, config, mounts, pin)["image_id"] == "local"
    if change == "digest":
        pin = "sha256:" + "f" * 64
    elif change == "key":
        config["vaultbridge"]["api_key_previous"] = ""
    elif change == "user":
        definition["User"] = "0:0"
    elif change in ("groups", "extra"):
        container["HostConfig"]["GroupAdd"] = [] if change == "groups" else ["568", "999"]
    elif change == "mode":
        volumes[0]["RW"] = False
    elif change == "source":
        volumes[0]["Source"] = "/other"
    elif change == "app":
        labels["com.docker.compose.project"] = "ix-other"
    else:
        image["Id"] = "different"
    with pytest.raises(host.Refused):
        host.running_image(app, config, mounts, pin)


@pytest.fixture
def installed(tmp_path, monkeypatch):
    config = _values()
    for name in ("vault", "data", "private"):
        (tmp_path / name).mkdir()
    config["ix_volumes"] = {name: str(tmp_path / name) for name in ("vault", "data")}
    meta = dict(train="community", name="vaultbridge", version="1.0.19", app_version="1.7.2-test")
    old = dict(meta, version="1.0.18", app_version="1.7.1")
    config["ix_context"] = dict(app_name=NAME, app_metadata=meta, operation="UPGRADE",
                                upgrade_metadata={"old_version_metadata": old})
    pin = "sha256:" + "a" * 64
    ref = host.REPOSITORY + "@" + pin
    service = dict(service_name="vaultbridge", state="running", id="b" * 64, image=ref,
                   port_config=published("::", "0.0.0.0"))
    app = dict(name=NAME, id=NAME, metadata=meta, custom_app=False, version=meta["version"],
               state="RUNNING", active_workloads={"container_details": [service]})
    state = SimpleNamespace(app=app, config=config, jobs=[], actions=[], versions=["1.0.16", "1.0.18"],
                            path=tmp_path / "private" / "record", fault=None, approved=True, service=service,
                            start_ports=None)

    def call(method, name, *args, job=False):
        assert name == NAME
        if method == "app.get_instance":
            return deepcopy(app)
        if method == "app.rollback_versions":
            return state.versions
        if method == "app.config":
            return deepcopy(config)
        assert job is True
        state.jobs.append(method)
        if method == "app.stop":
            stop_fault = state.fault if "app.start" in state.jobs else None
            if stop_fault == "still-running":
                return
            app["state"] = "STOPPED"
            if stop_fault == "active-container":
                return
            app["active_workloads"]["container_details"] = []
            if stop_fault == "stop-failed":
                # TrueNAS can announce STOPPED even when the job failed.
                raise RuntimeError("private job failure")
        if method == "app.update":
            assert app["state"] == "STOPPED" and set(args[0]["values"]) == {"vaultbridge"}
            config.update(args[0]["values"])
            config["ix_context"]["operation"] = "UPDATE"
            if state.fault == "drift":
                config["resources"]["limits"]["cpus"] += 1
        if state.fault == method:
            raise RuntimeError("job failed")
        if method == "app.start":
            app["state"] = "RUNNING"
            app["active_workloads"]["container_details"] = [service]
            if state.start_ports is not None:
                service["port_config"] = state.start_ports

    def offline(record, action, previous):
        state.actions.append(action)
        assert previous == original
        if action in ("preview", "verify"):
            return {"approved": {"directories": []}}
        assert app["state"] == "STOPPED"
        if action == "prepare":
            return {"stage": "only-once"}
        assert json.loads(state.path.read_bytes())["ticket"] == {"stage": "only-once"}
        return dict(environment=split(previous), wizard=ORIGIN + "/ui/account/?open=upgrade", proof="synthetic-proof")

    def docker(kind, *_):
        if kind == "ps":
            return b""
        if kind == "image":
            return json.dumps([dict(Id="local", RepoDigests=[ref])])
        assert kind == "container"
        env = host.environment(config["vaultbridge"])
        labels = {"com.docker.compose.project": "ix-" + NAME, "com.docker.compose.service": "vaultbridge"}
        definition = dict(User="568:568", Image=ref, Labels=labels, Env=[f"{k}={v}" for k, v in env.items()])
        mounts = [dict(Type="bind", Destination="/" + k, Source=v, RW=True) for k, v in config["ix_volumes"].items()]
        return json.dumps([dict(State={"Running": True}, Config=definition, Image="local", Mounts=mounts,
                                HostConfig={"GroupAdd": ["568"]})])

    original = host.environment(config["vaultbridge"])
    if os.name == "nt":
        # Windows lacks Linux directory fsync and POSIX ownership.
        monkeypatch.setattr(host, "save", lambda path, record: path.write_text(json.dumps(record)))
        monkeypatch.setattr(host, "load", lambda path: json.loads(path.read_bytes()) if path.exists() else None)
    monkeypatch.setattr(host, "offline", offline)
    monkeypatch.setattr(host, "docker", docker)
    monkeypatch.setattr(host, "private_terminal", lambda: None)
    answers = iter([pin, ORIGIN, PEER])
    monkeypatch.setattr("builtins.input", lambda prompt: ("UPGRADE " + NAME if state.approved else "cancel")
                        if "confirm" in prompt else next(answers))
    state.run = lambda: host.upgrade(SimpleNamespace(call=call), NAME, state.path)
    return state


@pytest.mark.parametrize("web,actual", [
    ({}, published("127.0.0.1", port=33333)),
    ({}, published("::", "0.0.0.0", port=33333)),
    ({}, published("::", "0.0.0.0", protocol="udp")),
    ({}, published("::", "0.0.0.0", target=8001)),
    ({}, published("0.0.0.0")),
    ({}, published("0.0.0.0", "::", "::")),
    ({}, published("::", "0.0.0.0") + published("127.0.0.1", target=8001)),
    ({}, []),
    (dict(host_ips=["127.0.0.1"]), published("0.0.0.0")),
    (dict(bind_mode="exposed"), published("127.0.0.1")),
    (dict(bind_mode=""), published("127.0.0.1")),
])
def test_unexpected_publication_before_stop(installed, web, actual):
    installed.config["network"]["web_port"].update(web)
    installed.service["port_config"] = actual
    with pytest.raises(host.Refused):
        installed.run()
    assert not installed.jobs and not installed.path.exists() and not installed.actions
    assert installed.app["state"] == "RUNNING"


def bind_loopback(installed):
    installed.config["network"]["web_port"]["host_ips"] = ["127.0.0.1"]
    installed.service["port_config"] = published("127.0.0.1")


@pytest.mark.parametrize("actual", [published("0.0.0.0"), published("127.0.0.1", port=33333), []])
def test_drift_after_start_withholds_proof_and_resumes(installed, actual, capsys):
    bind_loopback(installed)
    installed.start_ports = actual
    with pytest.raises(host.Refused, match="saved port bindings") as refusal:
        installed.run()
    assert installed.jobs == ["app.stop", "app.update", "app.start", "app.stop"]
    assert installed.app["state"] == "STOPPED" and not installed.app["active_workloads"]["container_details"]
    assert "may still be running" not in str(refusal.value)
    record = json.loads(installed.path.read_bytes())
    assert record["ticket"] == {"stage": "only-once"} and record["applied"]
    output = capsys.readouterr().out + installed.path.read_text()
    assert "synthetic-proof" not in output and "/ui/account/" not in output

    installed.start_ports = published("127.0.0.1")
    installed.run()
    assert installed.jobs == ["app.stop", "app.update", "app.start", "app.stop", "app.start"]
    assert installed.actions.count("prepare") == 1 and installed.actions.count("complete") == 2
    assert installed.app["state"] == "RUNNING" and "synthetic-proof" in capsys.readouterr().out


@pytest.mark.parametrize("fault", ["stop-failed", "still-running", "active-container"])
def test_drift_after_start_warns_if_stop_unconfirmed(installed, fault, capsys):
    bind_loopback(installed)
    installed.start_ports = published("0.0.0.0")
    installed.fault = fault
    with pytest.raises(host.Refused, match="saved port bindings.*may still be running") as refusal:
        installed.run()
    assert installed.jobs == ["app.stop", "app.update", "app.start", "app.stop"]
    assert json.loads(installed.path.read_bytes())["ticket"] == {"stage": "only-once"}
    output = str(refusal.value) + capsys.readouterr().out + installed.path.read_text()
    assert "private job failure" not in output and "synthetic-proof" not in output and "/ui/account/" not in output


def test_matching_ports_leave_app_running(installed, capsys):
    bind_loopback(installed)
    installed.run()
    assert installed.jobs == ["app.stop", "app.update", "app.start"]
    assert installed.app["state"] == "RUNNING" and "synthetic-proof" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["vault", "data"])
def test_acl_mount_mismatch(installed, name, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    options = dict(acl_enable=True, path=installed.config["ix_volumes"][name], acl=dict(path=str(other)))
    installed.config["storage"][name] = dict(type="host_path", host_path_config=options)
    with pytest.raises(host.Refused):
        installed.run()
    assert not installed.jobs and not installed.path.exists()


@pytest.mark.parametrize("fault", ["cancel", "fresh", "unknown", "custom", "old", "stopped"])
def test_before_changes(installed, fault):
    if fault == "cancel":
        installed.approved = False
    elif fault == "fresh":
        installed.config["ix_context"]["operation"] = "INSTALL"
    elif fault == "unknown":
        installed.versions.remove("1.0.16")
    elif fault == "custom":
        installed.app["custom_app"] = True
    elif fault == "old":
        installed.app["metadata"]["app_version"] = "1.7.1"
    else:
        installed.app["state"] = "STOPPED"
    with pytest.raises(host.Refused):
        installed.run()
    assert not installed.jobs and not installed.path.exists()


@pytest.mark.parametrize("fault", ["app.stop", "app.update", "app.start", "drift"])
def test_jobs_and_private_resume(installed, fault, capsys):
    installed.fault = fault
    with pytest.raises((host.Refused, RuntimeError)):
        installed.run()
    assert installed.jobs[-1] == ("app.update" if fault == "drift" else fault)
    output = capsys.readouterr().out + installed.path.read_text()
    assert "synthetic-proof" not in output
    assert not any(installed.config["vaultbridge"][k] in output for k in ("api_key", "api_key_previous"))
    installed.fault = None
    if fault == "drift":
        with pytest.raises(host.Refused):
            installed.run()
        assert "app.start" not in installed.jobs
    else:
        installed.run()
        assert installed.jobs[-1] == "app.start" and installed.actions.count("prepare") == 1
        assert installed.jobs.count("app.update") == (2 if fault == "app.update" else 1)
        assert "synthetic-proof" in capsys.readouterr().out and "synthetic-proof" not in installed.path.read_text()


def test_other_writable_container_refused(installed, monkeypatch):
    source = installed.config["ix_volumes"]["data"]
    mounts = json.dumps([{"Source": source, "RW": True}]).encode()
    inspect = host.docker
    monkeypatch.setattr(host, "docker", lambda action, *args: b"another" if action == "ps" else
                        mounts if "--format" in args else inspect(action, *args))
    with pytest.raises(host.Refused, match="Another container"):
        installed.run()
    assert installed.jobs == ["app.stop"] and installed.actions == ["preview"]
