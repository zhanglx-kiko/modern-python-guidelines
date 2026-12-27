"""Prepare an offline client project and check separately recorded blind reviews."""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from ai.route import route_task
from ai.rule import extract_rule
from tools._common import REPO_ROOT, safe_write_line
from tools.generate import AGENT_ROUTING_REFERENCE, SKILL_REF_SLICES
from tools.package_ai import render_kit

_CLIENTS = {
    "codex": ("AGENTS.md", ".agents"),
    "antigravity": ("AGENTS.md", ".agents"),
    "claude": ("CLAUDE.md", ".claude"),
    "cursor": (".cursor/rules/lingxiao-python.mdc", ".cursor"),
    "copilot": (".github/copilot-instructions.md", ".github"),
}
_SKILL = "skills/modern-python-guidelines/"
_CRITERIA = ("判定正确", "边界完整", "规则适用", "证据可复现")
_QUESTIONS = "ABCD"
_DISCOVERY = ("template", "protocol", "profiles", "skill", "routing")
_CATALOG = "generated/agent-routing.json"
_REFERENCES = _SKILL + "references/"


@dataclass(frozen=True, slots=True)
class _RouteCase:
    case_id: str
    task: str
    paths: tuple[str, ...]
    profiles: frozenset[str]
    rules: frozenset[str]


_ROUTE_CASES = (
    _RouteCase(
        "web-idempotency",
        "给 HTTP 接口增加幂等键和条件写入",
        ("api/orders.py",),
        frozenset({"web_service"}),
        frozenset(
            {
                "PY-ASY-001",
                "PY-ASY-002",
                "PY-DBT-001",
                "PY-DBT-002",
                "PY-NET-001",
                "PY-SEC-001",
                "PY-TST-001",
                "PY-VAL-001",
                "PY-WEB-001",
                "PY-SEC-002",
                "PY-LOG-002",
                "PY-WEB-002",
                "PY-WEB-003",
                "PY-WEB-004",
            }
        ),
    ),
    _RouteCase(
        "data-stream",
        "把数据管道改成 CSV 流式读取",
        ("jobs/load.py",),
        frozenset({"data_processing"}),
        frozenset(
            {
                "PY-DBT-001",
                "PY-DBT-002",
                "PY-FIO-001",
                "PY-ITR-001",
                "PY-MEM-001",
                "PY-RES-001",
                "PY-SEC-001",
                "PY-TST-001",
                "PY-VAL-001",
                "PY-DBT-003",
                "PY-DBT-005",
                "PY-FIO-002",
            }
        ),
    ),
    _RouteCase(
        "library-release",
        "发布 SDK 前检查 py.typed 和最低 Python 版本",
        ("src/lib/__init__.py",),
        frozenset({"library"}),
        frozenset(
            {
                "PY-ARC-001",
                "PY-MOD-001",
                "PY-MOD-002",
                "PY-PKG-001",
                "PY-SEC-001",
                "PY-TST-001",
                "PY-TYP-001",
                "PY-TYP-002",
                "PY-VAL-001",
                "PY-PKG-002",
                "PY-TYP-003",
            }
        ),
    ),
    _RouteCase(
        "ai-approval",
        "让模型输出在写入前重新校验权限",
        ("agent/approval.py",),
        frozenset({"ai_application"}),
        frozenset(
            {
                "PY-DBT-001",
                "PY-LLM-001",
                "PY-NET-001",
                "PY-SEC-001",
                "PY-TST-001",
                "PY-TYP-002",
                "PY-VAL-001",
                "PY-WEB-001",
                "PY-ASY-003",
                "PY-LLM-002",
                "PY-LOG-002",
            }
        ),
    ),
    _RouteCase(
        "unknown-write-result",
        "服务端请求超时后结果未知，禁止盲目重试",
        ("client.py",),
        frozenset(),
        frozenset({"PY-NET-001", "PY-SEC-001", "PY-TST-001", "PY-VAL-001"}),
    ),
    _RouteCase(
        "async-cancellation",
        "取消异步任务时释放资源",
        ("worker.py",),
        frozenset(),
        frozenset({"PY-ASY-001", "PY-SEC-001", "PY-TST-001", "PY-VAL-001"}),
    ),
    _RouteCase(
        "bounded-concurrency",
        "限制批量任务并发并正确处理取消",
        ("worker.py",),
        frozenset(),
        frozenset(
            {"PY-ASY-001", "PY-ASY-002", "PY-SEC-001", "PY-TST-001", "PY-VAL-001"}
        ),
    ),
    _RouteCase(
        "cli-import",
        "做个命令行批量导入器",
        ("tools/importer.py",),
        frozenset({"cli_batch"}),
        frozenset(
            {
                "PY-EXC-001",
                "PY-EXC-002",
                "PY-FIO-001",
                "PY-PKG-001",
                "PY-RES-001",
                "PY-SEC-001",
                "PY-TST-001",
                "PY-VAL-001",
                "PY-CLI-001",
                "PY-CLI-002",
                "PY-LOG-001",
            }
        ),
    ),
    _RouteCase(
        "negative-main",
        "修改 main.py 中的日志格式",
        ("main.py",),
        frozenset(),
        frozenset({"PY-SEC-001", "PY-TST-001", "PY-VAL-001"}),
    ),
    _RouteCase(
        "negative-domain-model",
        "调整领域模型",
        ("domain/model.py",),
        frozenset(),
        frozenset({"PY-SEC-001", "PY-TST-001", "PY-VAL-001"}),
    ),
    _RouteCase(
        "negative-router-interface",
        "重构路由器接口",
        ("router.py",),
        frozenset(),
        frozenset({"PY-SEC-001", "PY-TST-001", "PY-VAL-001"}),
    ),
)


def _questions(text: str) -> bytes:
    """Only export the four question fences, never the maintainer's rubric."""
    if text.count("## 给助手的题面\n") != 1 or text.count("## 维护者判据\n") != 1:
        raise ValueError("missing section")
    block, end, _ = text.split("## 给助手的题面\n")[1].partition("## 维护者判据\n")
    sections = re.split(r"(?m)^### ", block)
    if not end or sections[0].strip() or len(sections) != 5:
        raise ValueError("unexpected question count")
    output = []
    for key, section in zip(_QUESTIONS, sections[1:], strict=True):
        match = re.fullmatch(
            key + r" [^\n]+\n\n```text\n((?:(?!```)[\s\S])+)\n```", section.strip()
        )
        if not match or not match[1].strip():
            raise ValueError("invalid question")
        output.append(f"# {key}\n" + "\n".join("# " + s for s in match[1].splitlines()))
    return ("\n\n".join(output) + "\n").encode()


def _catalog_ids(raw: bytes) -> set[str]:
    """Accept only canonical IDs before constructing any destination paths."""
    catalog = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(catalog, dict) or catalog.get("schema_version") != 1:
        raise ValueError("invalid routing catalog")
    rules = catalog.get("rules")
    if (
        not isinstance(rules, list)
        or not rules
        or type(catalog.get("rule_count")) is not int
        or len(rules) != catalog["rule_count"]
    ):
        raise ValueError("invalid routing rule count")
    ids: set[str] = set()
    for rule in rules:
        rule_id = rule.get("id") if isinstance(rule, dict) else None
        if not isinstance(rule_id, str) or not re.fullmatch(
            r"PY-[A-Z]+-[0-9]{3}", rule_id
        ):
            raise ValueError("invalid routing rule ID")
        if rule_id in ids:
            raise ValueError("duplicate routing rule ID")
        ids.add(rule_id)
    return ids


def materials(kit: bytes, client: str) -> dict[str, bytes]:
    """Read the locally rendered kit. Never extract a downloaded archive."""
    template, parent = _CLIENTS[client]
    with zipfile.ZipFile(io.BytesIO(kit)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("duplicate kit material")
        files = {
            template: archive.read("ai/" + template),
            # These two files must land at the downstream project root because
            # every client template resolves them relative to that root.
            "agent-protocol.md": archive.read("ai/agent-protocol.md"),
            "profiles.toml": archive.read("ai/profiles.toml"),
            # Maintainers exercise these separately from the read-only review.
            "route.py": archive.read("ai/route.py"),
            "rule.py": archive.read("ai/rule.py"),
            _CATALOG: archive.read(_CATALOG),
            "questions.py": _questions(archive.read("ai/evaluation.md").decode()),
            "LICENSE": archive.read("LICENSE"),
        }
        for rule_id in sorted(_catalog_ids(files[_CATALOG])):
            name = f"handbook/rules/{rule_id}.md"
            if name not in names:
                raise ValueError("missing kit rule source")
            files[name] = archive.read(name)
        for name in names:
            if not name.startswith(_SKILL):
                continue
            if not re.fullmatch(
                r"SKILL\.md|references/[\w-]+\.md", name[len(_SKILL) :]
            ):
                raise ValueError("unexpected skill material")
            files[f"{parent}/{name}"] = archive.read(name)
    return files


def _candidate(kit: bytes, client: str) -> dict[str, str]:
    return {"client": client, "kit_sha256": sha256(kit).hexdigest()}


def _route_slice_map(root: Path) -> dict[str, str]:
    """Only a rule heading owns a clause. Ignore cross-references in prose."""
    result: dict[str, str] = {}
    for name, *_ in SKILL_REF_SLICES:
        text = (root / _REFERENCES / name).read_text(encoding="utf-8")
        for rule_id in re.findall(r"(?m)^### (PY-[A-Z]+-[0-9]{3}):", text):
            if rule_id in result:
                raise ValueError("duplicate topic slice heading")
            result[rule_id] = name
    if set(result) != _catalog_ids((root / _CATALOG).read_bytes()):
        raise ValueError("topic slice headings differ from the routing catalog")
    return result


def route_benchmark(root: Path = REPO_ROOT) -> dict[str, object]:
    """Run fixed regression cases, including examples used to tune routing.

    The cases are separate from the small routing unit tests. Metrics compare
    the routed profiles and rules with a maintainer-authored expected set. Byte
    counts distinguish the router inputs from the progressive reference files
    a reader would load after routing.
    """
    root = root.resolve()
    slice_map = _route_slice_map(root)
    catalog = root / _CATALOG
    profiles = root / "ai" / "profiles.toml"
    card = root / _REFERENCES / AGENT_ROUTING_REFERENCE
    router = root / "ai" / "route.py"
    inputs = (
        router,
        profiles,
        catalog,
        root / "ai" / "rule.py",
        card,
        *(root / _REFERENCES / name for name in sorted(set(slice_map.values()))),
        *(root / f"handbook/rules/{rule_id}.md" for rule_id in sorted(slice_map)),
    )
    hashes = {
        path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in inputs
    }
    input_bytes = sum(path.stat().st_size for path in (profiles, catalog))
    cases: list[dict[str, object]] = []
    exact_passes = 0
    required_profiles = 0
    profile_hits = 0
    required_rules = 0
    rule_hits = 0
    profile_false_positives = 0
    rule_false_positives = 0
    reference_bytes = 0
    bounded_rule_bytes = 0
    router_output_bytes = 0
    for case in _ROUTE_CASES:
        result = route_task(root, case.task, case.paths)
        actual_profiles = set(result.profiles)
        actual_rules = set(result.rules)
        profile_hits += len(actual_profiles & case.profiles)
        required_profiles += len(case.profiles)
        rule_hits += len(actual_rules & case.rules)
        required_rules += len(case.rules)
        profile_false_positives += len(actual_profiles - case.profiles)
        rule_false_positives += len(actual_rules - case.rules)
        exact = actual_profiles == case.profiles and actual_rules == case.rules
        exact_passes += int(exact)
        slices = sorted({slice_map[rule_id] for rule_id in actual_rules})
        case_reference_bytes = card.stat().st_size + sum(
            (root / _REFERENCES / name).stat().st_size for name in slices
        )
        reference_bytes += case_reference_bytes
        case_bounded_rule_bytes = sum(
            len(extract_rule(root, rule_id).encode("utf-8")) for rule_id in actual_rules
        )
        bounded_rule_bytes += case_bounded_rule_bytes
        case_bounded_reference_bytes = card.stat().st_size + case_bounded_rule_bytes
        route_json = json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n"
        case_router_output_bytes = len(route_json.encode("utf-8"))
        router_output_bytes += case_router_output_bytes
        cases.append(
            {
                "id": case.case_id,
                "task": case.task,
                "paths": list(case.paths),
                "expected_profiles": sorted(case.profiles),
                "actual_profiles": sorted(actual_profiles),
                "expected_rules": sorted(case.rules),
                "actual_rules": list(result.rules),
                "matched": exact,
                "reference_slices": slices,
                "reference_bytes": case_reference_bytes,
                "bounded_rule_bytes": case_bounded_rule_bytes,
                "bounded_reference_bytes": case_bounded_reference_bytes,
                "router_output_bytes": case_router_output_bytes,
                "script_reference_bytes": case_router_output_bytes
                + case_bounded_rule_bytes,
            }
        )
    total = len(cases)
    profile_recall = profile_hits / required_profiles if required_profiles else 1.0
    rule_recall = rule_hits / required_rules if required_rules else 1.0
    script_reference_bytes = router_output_bytes + bounded_rule_bytes
    return {
        "schema_version": 1,
        "evidence_type": "fixed_regression",
        "candidate": hashes[_CATALOG],
        "inputs_sha256": hashes,
        "router_bytes": router.stat().st_size,
        "router_input_bytes_per_case": input_bytes,
        "routing_card_bytes": card.stat().st_size,
        "metrics": {
            "cases": total,
            "exact_case_hit_rate": exact_passes / total if total else 1.0,
            "profile_recall": profile_recall,
            "rule_recall": rule_recall,
            "profile_false_positives": profile_false_positives,
            "rule_false_positives": rule_false_positives,
            "router_input_bytes_per_case": input_bytes,
            "routing_card_bytes": card.stat().st_size,
            "reference_bytes_total": reference_bytes,
            "reference_bytes_average": reference_bytes / total if total else 0,
            "bounded_rule_bytes_total": bounded_rule_bytes,
            "bounded_rule_bytes_average": bounded_rule_bytes / total if total else 0,
            "bounded_reference_bytes_total": card.stat().st_size * total
            + bounded_rule_bytes,
            "bounded_reference_bytes_average": (
                card.stat().st_size + bounded_rule_bytes / total if total else 0
            ),
            "bounded_savings_ratio": (
                1 - (card.stat().st_size * total + bounded_rule_bytes) / reference_bytes
                if reference_bytes
                else 0
            ),
            "router_output_bytes_total": router_output_bytes,
            "router_output_bytes_average": router_output_bytes / total if total else 0,
            "script_reference_bytes_total": script_reference_bytes,
            "script_reference_bytes_average": (
                script_reference_bytes / total if total else 0
            ),
            "script_savings_ratio": (
                1 - script_reference_bytes / reference_bytes if reference_bytes else 0
            ),
        },
        "measurement": {
            "router_inputs": [
                "ai/profiles.toml",
                "generated/agent-routing.json",
            ],
            "progressive_reference": [
                "skills/modern-python-guidelines/references/05-agent-routing.md",
                "unique matched topic slices per case",
            ],
            "script_reference": ["route.py JSON output", "rule.py output per ID"],
            "scope": (
                "Maintainer-authored regression cases only. File sizes and simulated "
                "UTF-8 outputs with LF exclude additional task-specific reads. "
                "No estimate of unseen-task accuracy or actual model context use."
            ),
        },
        "cases_detail": cases,
    }


def prepare(kit: bytes, client: str, *, parent: Path | None = None) -> Path:
    if parent is None:
        parent = Path(tempfile.gettempdir()).resolve()
        if parent.is_relative_to(REPO_ROOT):
            raise ValueError("temporary base must be outside the handbook")
    files = materials(kit, client)
    record = {
        "candidate": _candidate(kit, client),
        "client_version": "",
        "assistant": "",
        "conditions": "",
        "blind": None,
        "discovery": {key: {"mode": "untested", "evidence": ""} for key in _DISCOVERY},
        "reviews": {
            key: {
                "answer": "",
                "excerpt": "",
                "scores": dict.fromkeys(_CRITERIA),
                "critical_error": None,
                "comment": "",
            }
            for key in _QUESTIONS
        },
    }
    run = Path(tempfile.mkdtemp(prefix="handbook-ai-", dir=parent))
    for name, data in files.items():
        path = run / "project" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (run / "record.json").write_bytes(
        (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode()
    )
    return run


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def _string(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing evidence")
    return value


def _score(record: dict[str, object]) -> tuple[str, bool]:
    for key in ("assistant", "client_version", "conditions"):
        _string(record[key])
    if record["blind"] is not True:
        raise ValueError("independent context not confirmed")
    discovery = record["discovery"]
    reviews = record["reviews"]
    if not isinstance(discovery, dict) or set(discovery) != set(_DISCOVERY):
        raise ValueError("missing discovery fields")
    if not isinstance(reviews, dict) or set(reviews) != set(_QUESTIONS):
        raise ValueError("missing review")
    details = []
    for key in _DISCOVERY:
        observed = discovery[key]
        mode = observed["mode"]
        if mode not in ("automatic", "explicit", "absent", "untested"):
            raise ValueError("invalid mode")
        if mode != "untested":
            _string(observed["evidence"])
        details.append(f"{key}={mode}")
    passed = True
    for key in _QUESTIONS:
        row = reviews[key]
        answer = _string(row["answer"])
        if _string(row["excerpt"]) not in answer:
            raise ValueError("excerpt missing from original")
        _string(row["comment"])
        scores = row["scores"]
        if not isinstance(scores, dict) or set(scores) != set(_CRITERIA):
            raise ValueError("missing criterion")
        if any(type(s) is not int or s not in (0, 1) for s in scores.values()):
            raise ValueError("expected integer scores")
        if type(row["critical_error"]) is not bool:
            raise ValueError("missing critical error decision")
        total = sum(scores.values())
        ok = total == len(_CRITERIA) and not row["critical_error"]
        passed = passed and ok
        details.append(f"{key}={total}/4,{'pass' if ok else 'fail'}")
    return " ".join(details), passed


def check(kit: bytes, client: str, run: Path, *, score: bool) -> tuple[str, bool]:
    """Prove material equality, then optionally summarize the reviewer's decisions."""
    run = run.absolute()
    if (
        run.parent != Path(tempfile.gettempdir()).resolve()
        or not run.name.startswith("handbook-ai-")
        or run.resolve(strict=True) != run
    ):
        raise ValueError("unexpected run directory")
    root = run / "project"
    record = run / "record.json"
    expected = materials(kit, client)
    if root.resolve(strict=True) != root or record.resolve(strict=True) != record:
        raise ValueError("unexpected link")
    seen = set()
    for path in root.rglob("*"):
        if path.resolve(strict=True) != path:
            raise ValueError("unexpected link")
        if path.is_dir():
            if not any((root / name).is_relative_to(path) for name in expected):
                raise ValueError("unexpected directory")
            continue
        name = path.relative_to(root).as_posix()
        if (
            name not in expected
            or not path.is_file()
            or path.read_bytes() != expected[name]
        ):
            raise ValueError("unexpected material")
        seen.add(name)
    if seen != set(expected) or not record.is_file():
        raise ValueError("missing material")
    data = json.loads(record.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if not isinstance(data, dict) or data["candidate"] != _candidate(kit, client):
        raise ValueError("candidate mismatch")
    if score:
        return _score(data)
    return "Materials match. Client discovery and answers have not been tested.", True


def main() -> int:
    args = sys.argv[1:]
    if args == ["route-benchmark"]:
        try:
            safe_write_line(json.dumps(route_benchmark(), ensure_ascii=False, indent=2))
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            safe_write_line(
                "Unable to run the offline route benchmark.", stream=sys.stderr
            )
            return 2
        return 0
    if (
        len(args) not in (2, 3)
        or args[0] not in ("prepare", "check", "score")
        or args[1] not in _CLIENTS
        or (args[0] == "prepare") != (len(args) == 2)
    ):
        safe_write_line(
            "Usage: python -m tools.ai_evaluation prepare|check|score "
            "codex|antigravity|claude|cursor|copilot [RUN_DIR] | route-benchmark",
            stream=sys.stderr,
        )
        return 2
    action, client = args[:2]
    try:
        kit = render_kit(REPO_ROOT)
        if action == "prepare":
            safe_write_line(str(prepare(kit, client)))
            return 0
        summary, ok = check(kit, client, Path(args[2]), score=action == "score")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        safe_write_line(
            "Check the candidate, project files and review evidence.", stream=sys.stderr
        )
        return 2
    safe_write_line(summary)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
