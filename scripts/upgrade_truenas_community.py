"""One interactive TrueNAS 25.10.8 host action. See README_TRUENAS.md before use."""

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from copy import deepcopy
from ipaddress import ip_address
from pathlib import Path

REPOSITORY = "ghcr.io/mrtrollex/vaultbridge"
COMMUNITY_GROUP = "568"
SPACE = "KNOWLEDGE_SPACES_JSON"
CHANGES = (SPACE, "VAULTBRIDGE_DATA_LAYOUT", "APP_STATE_PATH", "APP_STATE_GUARD_PATH",
           "STORAGE_IDENTITY_FILE", "ACCOUNT_HTTPS_ORIGIN", "FORWARDED_ALLOW_IPS")

# Only this fixed program enters argv. The private request and response travel over
# pipes, with Docker logging disabled. The candidate owns all migration decisions.
RUNNER = """
import json, sqlite3, sys
from contextlib import closing
from dataclasses import asdict
sys.path.insert(0, "/app")
from app import community_upgrade as u

request = json.load(sys.stdin)
previous, action = request["previous"], request["action"]
ticket = request.get("ticket")
if action in ("preview", "verify"):
    data = u.V160_MOUNTS[1]
    env, settings = u._environment(previous, request["origin"], request["peer"], data)
    result = dict(approved=u.inspect_mounts(), mcp=settings.mcp_http_enabled,
                  mcp_write=settings.mcp_write_enabled, max_note_bytes=settings.max_note_bytes,
                  hosts=settings.mcp_http_allowed_hosts, origins=settings.mcp_http_allowed_origins)
    if not ticket:
        if any(u._present(data / name) for name in u._CHILDREN) or any(
                u._STAGE_NAME.fullmatch(p.name) for p in data.iterdir()):
            sys.exit(20)
    elif u._present(data / "state"):
        # Early refusal only. complete_upgrade remains the authority under shutdown.
        store = u.AccountStore(settings)
        identity = store._checked_database()
        try:
            with closing(sqlite3.connect(store.database.as_uri() + "?mode=ro", uri=True)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                if store._account(db) is not None:
                    sys.exit(21)
        except sqlite3.OperationalError as error:
            # Only complete_upgrade may let SQLite recover, after consent and shutdown.
            if action != "preview" or error.sqlite_errorcode != sqlite3.SQLITE_READONLY_ROLLBACK:
                raise
            pending = u.PendingUpgrade(**ticket)
            if (pending.account_identity != identity or pending.approved != result["approved"]
                    or pending.origin != request["origin"] or pending.peer != request["peer"]
                    or pending.profile != u._profile(env) or not u._STAGE_NAME.fullmatch(pending.stage)):
                sys.exit(20)
            for name in ("state", "continuity"):
                u._location(data / name, pending, name)
            result["account_check_deferred"] = True
elif action == "prepare":
    result = asdict(u.prepare_upgrade(previous, selection="upgrade-v1.6.0-to-split",
        history="stopped-never-initialized", approved_mounts=request["approved"],
        origin=request["origin"], peer=request["peer"]))
elif action == "complete":
    handoff = u.complete_upgrade(previous, u.PendingUpgrade(**ticket))
    result = dict(environment=handoff.environment, wizard=handoff.wizard, proof=handoff.proof.get_secret_value())
print(json.dumps(result))
"""


class Refused(Exception):
    """Only static guidance may reach the terminal on failure."""


class PortMismatch(Refused):
    """The published ports could not be verified against the saved configuration."""


def require(condition, message="Installation or configuration could not be verified."):
    if not condition:
        raise Refused(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def environment(section):
    watch = section["watch_enabled"]
    delay = section.get("watch_debounce_seconds") or 1
    require(type(watch) is bool and type(delay) is int and delay > 0)
    env = dict(API_KEY=section["api_key"], API_KEY_PREVIOUS=section["api_key_previous"],
               SEMANTIC_WATCH_ENABLED=str(watch).lower(), SEMANTIC_WATCH_DEBOUNCE_SECONDS=str(delay),
               VAULT_PATH="/vault", SEMANTIC_DATA_PATH="/data", HF_HOME="/data/huggingface")
    for row in section["additional_envs"]:
        name = row["name"]
        require(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", name) and name not in env)
        env[name] = row["value"]
    for value in env.values():
        require(isinstance(value, str) and not re.fullmatch(
            r"(?:[*•]+|[<\[]?(?:redacted|masked|hidden|private|secret)[>\]]?)", value.strip(), re.I),
            "Missing or redacted values. Restore and verify the original configuration.")
    require(len(env["API_KEY"].strip()) >= 32 and (not env["API_KEY_PREVIOUS"] or env["API_KEY_PREVIOUS"].strip()))
    space, = json.loads(env[SPACE])["spaces"]
    require(space["space_id"] == "default", "Only the original explicit default workspace is supported.")
    return env


def updated_section(section, returned):
    result = deepcopy(section)
    rows = result["additional_envs"]
    by_name = {row["name"]: row for row in rows}
    for name in CHANGES:
        if name in by_name:
            by_name[name]["value"] = returned[name]
        else:
            rows.append({"name": name, "value": returned[name]})
    require(environment(result) == returned)
    return result


def storage(config, private):
    mounts = {}
    for name in ("vault", "data"):
        spec = config["storage"][name]
        kind = spec["type"]
        require(kind in ("host_path", "ix_volume"))
        options = spec[kind + "_config"]
        if kind == "ix_volume":
            source = config["ix_volumes"][options["dataset_name"]]
        else:
            selected = options.get("acl") if options.get("acl_enable") else options
            require(isinstance(selected, dict) and isinstance(selected.get("path"), str))
            source = selected["path"].rstrip("/")
        path = Path(source)
        require(path.is_absolute() and path != path.parent and "," not in source
                and path.resolve(strict=True) == path and path.is_dir())
        for other in (private, *(Path(m["source"]) for m in mounts.values())):
            for outer, inner in ((path, other), (other, path)):
                require(not any(outer.samefile(p) for p in (inner, *inner.parents)), "Storage overlaps.")
        ro = spec.get("read_only", False)
        require(type(ro) is bool and (name == "vault" or not ro))
        mounts["/" + name] = {"source": source, "read_only": ro}
    return mounts


def docker(*args, request=None):
    process = subprocess.run(
        ["docker", "--host=unix:///var/run/docker.sock", *args], capture_output=True,
        input=json.dumps(request).encode() if request is not None else b"", check=False,
    )
    if request is not None and process.returncode == 20:
        raise Refused("Existing storage or incomplete preparation. Preserve all copies and check the original record.")
    if request is not None and process.returncode == 21:
        raise Refused("An administrator already exists. Sign in or use account recovery.")
    require(process.returncode == 0, "Docker or offline check failed. Verify the image, storage and account history.")
    return process.stdout


def offline(record, action, previous):
    args = ["run", "--rm", "-i", "--pull=never", "--network=none", "--log-driver=none", "--read-only", "--tmpfs=/tmp",
            "--no-healthcheck", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user", record["user"],
            "--group-add", COMMUNITY_GROUP]
    for target, mount in record["mounts"].items():
        spec = f"type=bind,src={mount['source']},dst={target}"
        args.extend(["--mount", spec + (",readonly" if mount["read_only"] else "")])
    return json.loads(docker(*args, "--entrypoint=python", record["image_id"], "-I", "-B", "-c", RUNNER,
                             request=dict(record, action=action, previous=previous)))


def check_ports(web, actual):
    # Community targets 8000. TrueNAS groups published bindings by container port/protocol.
    mode = web.get("bind_mode", "")
    if mode != "published":
        require(mode in ("exposed", "") and actual == [])
        return
    protocol = web.get("protocol", "tcp")
    port = web["port_number"]
    addresses = web.get("host_ips") or ["0.0.0.0", "::"]
    require(protocol in ("tcp", "udp") and type(port) is int and 1 <= port <= 65535
            and isinstance(addresses, list) and len(actual) == 1)
    mapping = actual[0]
    require(mapping["protocol"] == protocol and mapping["container_port"] == 8000)
    expected = sorted((str(ip_address(ip)), port) for ip in addresses)
    observed = sorted((str(ip_address(p["host_ip"])), p["host_port"]) for p in mapping["host_ports"])
    require(observed == expected)


def running_image(app, config, mounts, expected):
    service, = (c for c in app["active_workloads"]["container_details"] if c["service_name"] == "vaultbridge")
    require(service["state"] == "running" and re.fullmatch("[0-9a-f]{64}", service["id"]))
    try:
        check_ports(config["network"]["web_port"], service["port_config"])
    except (Refused, KeyError, TypeError, ValueError, IndexError):
        raise PortMismatch("The running application disagrees with the saved port bindings.") from None
    container, = json.loads(docker("container", "inspect", service["id"]))
    definition = container["Config"]
    labels = definition["Labels"]
    require(container["State"]["Running"] and labels["com.docker.compose.project"] == "ix-" + app["id"]
            and labels["com.docker.compose.service"] == "vaultbridge")
    ref = service["image"]
    version = app["metadata"]["app_version"]
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", expected)
            and ref in (f"{REPOSITORY}:{version}@{expected}", f"{REPOSITORY}@{expected}")
            and definition["Image"] == ref, "Expected the independently verified candidate image digest.")
    image, = json.loads(docker("image", "inspect", ref))
    require(image["Id"] == container["Image"] and f"{REPOSITORY}@{expected}" in image["RepoDigests"])
    require(len(container["Mounts"]) == 2 and all(m["Type"] == "bind" for m in container["Mounts"])
            and {m["Destination"]: dict(source=m["Source"], read_only=not m["RW"])
                 for m in container["Mounts"]} == mounts)
    user = config["run_as"]
    require(all(type(user[k]) is int and user[k] > 0 for k in ("user", "group")))
    require(definition["User"] == f"{user['user']}:{user['group']}")
    require(container["HostConfig"]["GroupAdd"] == [COMMUNITY_GROUP])
    env = environment(config["vaultbridge"])
    live = dict(item.split("=", 1) for item in definition["Env"])
    require(len(live) == len(definition["Env"]) and all(live.get(k) == v for k, v in env.items())
            and all(k in env or not live[k] for k in live if k.startswith(
                ("API_KEY", "SEMANTIC_", "MCP_", "ACCOUNT_", "APP_", "STORAGE_", "VAULT", "V160_",
                 "KNOWLEDGE_", "DASHBOARD_", "RATE_LIMIT_", "MAX_NOTE_", "FORWARDED_ALLOW_IPS"))),
            "The running application disagrees with the saved profile.")
    return dict(image=ref, image_id=image["Id"], user=definition["User"], mounts=mounts)


def save(path, record):
    # Private atomic checkpoint, including the ticket before the first publish.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(json.dumps(record).encode())
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, path)
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def load(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
            and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600)
    record = json.loads(path.read_bytes())
    require(isinstance(record, dict))
    return record


def snapshot(client, name):
    app = client.call("app.get_instance", name)
    meta = app["metadata"]
    require(app["id"] == app["name"] == name and app["custom_app"] is False
            and meta["train"] == "community" and meta["name"] == "vaultbridge")
    release = re.fullmatch(r"([0-9]+)\.([0-9]+)\.([0-9]+)(?:-[a-zA-Z0-9.-]+)?", meta["app_version"])
    require(app["version"] == meta["version"] and tuple(map(int, app["version"].split("."))) > (1, 0, 18)
            and release and tuple(map(int, release.groups())) > (1, 7, 1),
            "Update this Community app to the verified candidate first. Version 1.7.1 lacks the helper.")
    require({"1.0.16", "1.0.18"} <= set(client.call("app.rollback_versions", name)),
            "Cannot verify the v1.6.0 and v1.7.1 Community history.")
    config = client.call("app.config", name)
    context = config["ix_context"]
    require(context["app_name"] == name and context["app_metadata"] == meta)
    return app, config


def values_digest(config):
    # TrueNAS replaces the operation context on every update.
    return digest({k: v for k, v in config.items() if k != "ix_context"})


def stopped(client, name, metadata, config, mounts):
    app, current = snapshot(client, name)
    require(app["metadata"] == metadata and app["state"] == "STOPPED"
            and not app["active_workloads"]["container_details"] and digest(current) == digest(config),
            "Expected the same stopped app and unchanged settings.")
    # External writers also require the operator's maintenance window.
    active = docker("ps", "--no-trunc", "-q").decode().splitlines()
    if active:
        for line in docker("container", "inspect", "--format", "{{json .Mounts}}", *active).splitlines():
            for mount in json.loads(line):
                if not mount["RW"] or not mount.get("Source"):
                    continue
                source = Path(mount["Source"]).resolve()
                for entry in mounts.values():
                    root = Path(entry["source"])
                    require(not (root.is_relative_to(source) or source.is_relative_to(root)),
                            "Another container can write to the selected storage.")


def upgrade(client, name, path):
    app, config = snapshot(client, name)
    meta = app["metadata"]
    context = config["ix_context"]
    record = load(path)
    mounts = storage(config, path.parent)
    section = config["vaultbridge"]
    current = environment(section)
    if record is None:
        require(app["state"] == "RUNNING" and context["operation"] == "UPGRADE",
                "Start from a running in-place Community upgrade. Never use this for a fresh install.")
        old = context["upgrade_metadata"]["old_version_metadata"]
        require((old["name"], old["train"], old["version"], old["app_version"])
                == ("vaultbridge", "community", "1.0.18", "1.7.1"))
        expected = input("Enter the approved candidate digest from the release (sha256:...): ")
        record = running_image(app, config, mounts, expected)
        record.update(name=name, metadata=digest(meta), before=digest(config), expected=expected,
                      original={k: current[k] for k in CHANGES if k in current},
                      origin=input("Canonical HTTPS origin: "), peer=input("Exact proxy IP seen by the app: "))
    else:
        require(record["name"] == name and record["metadata"] == digest(meta) and record["mounts"] == mounts)
        if digest(config) == record["before"]:
            require(not record.get("applied"))
        else:
            require(record.get("ticket") and values_digest(config) == record.get("after")
                    and context["operation"] == "UPDATE", "Settings changed since approval. Preserve both copies.")
        if app["state"] == "RUNNING":
            live = running_image(app, config, mounts, record["expected"])
            require(all(record[k] == v for k, v in live.items()))
        else:
            require(app["state"] == "STOPPED")
            image, = json.loads(docker("image", "inspect", record["image"]))
            require(image["Id"] == record["image_id"])

    previous = {k: v for k, v in current.items() if k not in CHANGES} | record["original"]
    preview = offline(record, "preview", previous)
    require(record.setdefault("approved", preview["approved"]) == preview["approved"], "Storage changed.")
    if preview.pop("account_check_deferred", False):
        print("SQLite recovery required. Account checks will finish only after confirmation and service shutdown.")
    print("Resume" if record.get("ticket") else "Upgrade", name, "from v1.6.0 to split storage")
    print(json.dumps(dict(package=app["version"], image=record["image"], user=record["user"], mounts=mounts,
                          port=config["network"]["web_port"], origin=record["origin"], peer=record["peer"],
                          watch=section["watch_enabled"], debounce=previous["SEMANTIC_WATCH_DEBOUNCE_SECONDS"],
                          previous_key_set=bool(previous["API_KEY_PREVIOUS"]),
                          workspace=json.loads(previous[SPACE])["spaces"][0], **preview), indent=2))
    print("Verify the original sources, identities, access, profile and both key fields against independent records.")
    print("Confirm tested backups, v1.6.0 as last working profile and no account initialization before this upgrade.")
    print("Stop external writers and app edits. Verify private terminal, restricted backend and exact proxy.")
    print("This stops the app, creates /data/index and private account storage, updates settings and starts it.")
    require(input(f"Type UPGRADE {name} to confirm all checks, otherwise cancel: ") == f"UPGRADE {name}",
            "Cancelled.")
    latest, values = snapshot(client, name)
    require(latest["metadata"] == meta and latest["state"] == app["state"] and digest(values) == digest(config))
    if latest["state"] == "RUNNING":
        live = running_image(latest, config, mounts, record["expected"])
        require(all(record[k] == v for k, v in live.items()))
        save(path, record)
        client.call("app.stop", name, job=True)

    stopped(client, name, meta, config, mounts)
    if "ticket" not in record:
        print("Preparing the stopped copies...")
        record["ticket"] = offline(record, "prepare", previous)
        save(path, record)
        stopped(client, name, meta, config, mounts)
    print("Completing the recorded upgrade...")
    handoff = offline(record, "complete", previous)
    updated = updated_section(section, handoff["environment"])
    after = values_digest(config | {"vaultbridge": updated})
    require(record.setdefault("after", after) == after)
    stopped(client, name, meta, config, mounts)
    if not record.get("applied"):
        save(path, record)
        # A failed job may have saved values before rendering. Require a successful
        # render even on a retry that finds the intended values already persisted.
        client.call("app.update", name, {"values": {"vaultbridge": updated}}, job=True)
        updated_app, config = snapshot(client, name)
        require(updated_app["metadata"] == meta and config["ix_context"]["operation"] == "UPDATE"
                and values_digest(config) == after, "Saved settings differ. Keep the app stopped.")
        record["applied"] = True
        save(path, record)
    require(offline(record, "verify", previous) == preview, "Storage or account changed. Keep the app stopped.")
    stopped(client, name, meta, config, mounts)
    client.call("app.start", name, job=True)
    deadline = time.monotonic() + 120
    while True:
        started = client.call("app.get_instance", name)
        if started["state"] == "RUNNING":
            break
        require(started["state"] == "DEPLOYING" and time.monotonic() < deadline, "Check application startup.")
        time.sleep(2)
    try:
        live = running_image(started, config, mounts, record["expected"])
    except PortMismatch as mismatch:
        try:
            client.call("app.stop", name, job=True)
            # TrueNAS can emit STOPPED even on failure. Check the app again after job success.
            stopped(client, name, meta, config, mounts)
        except (Exception, KeyboardInterrupt):
            raise Refused(f"{mismatch} WARNING: The application may still be running. Check TrueNAS Apps.") from None
        raise
    require(started["metadata"] == meta and all(record[k] == v for k, v in live.items())
            and digest(client.call("app.config", name)) == digest(config))
    require(handoff["wizard"] == record["origin"] + "/ui/account/?open=upgrade")
    private_terminal()
    print("Open", handoff["wizard"], "and enter the private setup proof within ten minutes of issuance.")
    print("Setup proof:", handoff["proof"])
    print("Sign in, verify access, save the import and activate at the next controlled restart.")


def private_terminal():
    require(sys.stdin.isatty() and sys.stdout.isatty()
            and os.ttyname(0) == os.ttyname(1) and os.tcgetpgrp(1) == os.getpgrp(),
            "Use a private foreground terminal without redirection.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app_name")
    name = parser.parse_args().app_name
    private_terminal()
    require(re.fullmatch(r"[a-z](?:[-a-z0-9]{0,38}[a-z0-9])?", name) and os.geteuid() == 0,
            "Run as root with the exact installed app name.")
    import fcntl

    from truenas_api_client import Client

    private = Path("/root")
    require(private.resolve(strict=True) == private and private.stat().st_uid == 0
            and not private.stat().st_mode & 0o022)
    lock = os.open(private, os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with Client() as client:
            upgrade(client, name, private / f".vaultbridge-{name}.json")
    finally:
        os.close(lock)


if __name__ == "__main__":
    try:
        main()
    except Refused as error:
        sys.exit(str(error))
    except (Exception, KeyboardInterrupt):
        sys.exit("Upgrade interrupted. Check Apps, preserve backups and the private record. See README_TRUENAS.md.")
