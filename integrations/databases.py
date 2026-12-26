"""Start one local, disposable database at a time. No user-supplied DSNs."""

from __future__ import annotations

import os
import re
import secrets
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.pool import NullPool


@dataclass(frozen=True)
class Database:
    image: str
    port: int
    data: str
    driver: str
    prefix: str


MYSQL = Database("mysql:8.4.11", 3306, "/var/lib/mysql", "mysql+pymysql", "MYSQL")
POSTGRES = Database(
    "postgres:16-alpine",
    5432,
    "/var/lib/postgresql/data",
    "postgresql+psycopg",
    "POSTGRES",
)


def docker(*args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ["docker", *args],
        check=False,
        capture_output=True,
        encoding="utf-8",
        timeout=30,
        env=env,
    )
    if result.returncode:
        raise RuntimeError(f"Docker {args[0]} failed")
    return result.stdout.strip()


def local_context() -> str:
    """Pin even the cleanup calls to the same local engine."""
    if os.environ.get("DOCKER_HOST"):
        raise RuntimeError("Use a local Docker context without DOCKER_HOST")
    context = docker("context", "show")
    endpoint = docker(
        "context", "inspect", context, "--format", "{{.Endpoints.docker.Host}}"
    )
    if not endpoint.startswith(("unix:///", "npipe:////./pipe/")):
        raise RuntimeError("Expected a local Unix socket or named pipe")
    return context


@contextmanager
def fresh_database(database: Database) -> Iterator[Engine]:
    """Never read, mount, initialize, or reset an existing database."""
    context = local_context()
    owner = secrets.token_hex(12)
    name = f"handbook-{database.prefix.lower()}-{owner}"
    password = secrets.token_hex(24)
    user = "handbook"
    schema = "orders"
    variables = {
        f"{database.prefix}_USER": user,
        f"{database.prefix}_PASSWORD": password,
    }
    if database == MYSQL:
        variables["MYSQL_DATABASE"] = schema
        variables["MYSQL_ROOT_PASSWORD"] = secrets.token_hex(24)
    else:
        variables["POSTGRES_DB"] = schema
    prefix = ("--context", context)
    container = docker(
        *prefix,
        "create",
        "--pull=never",
        "--rm",
        "--name",
        name,
        "--label",
        f"handbook.owner={owner}",
        "--tmpfs",
        f"{database.data}:rw,size=512m",
        "--publish",
        f"127.0.0.1::{database.port}",
        *(arg for key in variables for arg in ("--env", key)),
        database.image,
        env={**os.environ, **variables},
    )
    if not re.fullmatch("[a-f0-9]{64}", container):
        raise RuntimeError("Docker did not return a container ID")
    print(f"Created {name} {container[:12]}", flush=True)
    try:
        docker(*prefix, "start", container)
        endpoint = docker(*prefix, "port", container, f"{database.port}/tcp")
        match = re.fullmatch(r"127\.0\.0\.1:(\d+)", endpoint)
        if not match:
            raise RuntimeError("Expected one loopback port")
        print(f"{database.image} loopback port {match[1]}", flush=True)
        engine = create_engine(
            URL.create(
                database.driver,
                username=user,
                password=password,
                host="127.0.0.1",
                port=int(match[1]),
                database=schema,
            ),
            poolclass=NullPool,
            hide_parameters=True,
            connect_args={"connect_timeout": 3},
        )
        try:
            deadline = time.monotonic() + 60
            while True:
                try:
                    with engine.connect() as connection:
                        version = connection.exec_driver_sql(
                            "SELECT version()"
                        ).scalar_one()
                        print(
                            f"{database.image} {version.split(',')[0]} "
                            f"isolation={connection.get_isolation_level()}",
                            flush=True,
                        )
                    break
                except DBAPIError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Database not ready") from None
                    time.sleep(0.5)
            yield engine
        finally:
            engine.dispose()
    finally:
        # Also covers a failed start. Only remove the full ID created above.
        def exists() -> bool:
            return (
                container
                in docker(
                    *prefix, "ps", "-aq", "--no-trunc", "--filter", f"id={container}"
                ).splitlines()
            )

        if exists():
            state = docker(
                *prefix,
                "inspect",
                "--format",
                '{{index .Config.Labels "handbook.owner"}} {{.State.Status}}',
                container,
            )
            if not state.startswith(owner + " "):
                raise RuntimeError("Unconfirmed container owner")
            if state.endswith(" running"):
                docker(*prefix, "stop", "--time", "15", container)
            elif state.endswith(" created"):
                docker(*prefix, "rm", container)
        if exists():
            raise RuntimeError("Temporary container retained")
        print(f"Removed {name}", flush=True)
