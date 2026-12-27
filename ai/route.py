"""Route an AI task to the smallest applicable rule set from the offline kit.

The script reads ``profiles.toml`` and the generated routing manifest that are
shipped together in the AI kit. It has no dependency on the maintainer tools.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_RULE_ID_RE = re.compile(r"PY-[A-Z]+-[0-9]{3}")
_ASCII_WORD_RE = re.compile(r"[A-Za-z0-9_]")
# Infer a default only in a signature or parameter description. A bare
# assignment in the body of a function is not evidence of shared state.
_MUTABLE_DEFAULT = re.compile(
    r"(?:参数|签名|默认|\b(?:parameter|argument|signature)s?\b|\bdef\s+\w+\s*\()"
    r"[^。\n；;!?！？)]{0,80}[\w\]]\s*=\s*(?:\[\s*\]|\{\s*\}|set\(\))",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class RouteResult:
    profiles: tuple[str, ...]
    rules: tuple[str, ...]
    profile_matches: tuple[tuple[str, str], ...]
    rule_matches: tuple[tuple[str, str], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "profiles": list(self.profiles),
            "rules": list(self.rules),
            "profile_matches": [
                {"profile": profile, "signal": signal}
                for profile, signal in self.profile_matches
            ],
            "rule_matches": [
                {"rule": rule, "term": term} for rule, term in self.rule_matches
            ],
        }


def _contains(term: str, text: str) -> bool:
    term = term.casefold().strip()
    text = text.casefold()
    if not term:
        return False
    if any(not _ASCII_WORD_RE.fullmatch(char) for char in term):
        # CJK phrases and code-like terms (for example ``items=[]``) are
        # intentional literal signals. ASCII words keep token boundaries.
        if any("\u4e00" <= char <= "\u9fff" for char in term) or any(
            not char.isalnum() and not char.isspace() for char in term
        ):
            return term in text
    pattern = rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _matches(term: str, haystacks: tuple[str, ...]) -> bool:
    return any(_contains(term, item) for item in haystacks)


def _kit_path(root: Path, name: str) -> Path:
    """Resolve a project-root file or the same file in an extracted kit."""
    direct = root / name
    if direct.is_file():
        return direct
    bundled = (
        root / "generated" / name
        if name in {"rules.json", "agent-routing.json"}
        else root / "ai" / name
    )
    if bundled.is_file():
        return bundled
    raise FileNotFoundError(direct)


def _load_catalog(root: Path) -> dict[str, dict[str, Any]]:
    path = _kit_path(root, "agent-routing.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or data.get("schema_version") != 1
        or not isinstance(data.get("rules"), list)
    ):
        raise ValueError("generated/agent-routing.json schema is unsupported")
    catalog: dict[str, dict[str, Any]] = {}
    for item in data["rules"]:
        if not isinstance(item, dict):
            raise ValueError("generated/agent-routing.json contains an invalid rule")
        rule_id = item.get("id")
        agent = {
            "priority": item.get("priority"),
            "trigger_terms": item.get("trigger_terms"),
        }
        if (
            not isinstance(rule_id, str)
            or _RULE_ID_RE.fullmatch(rule_id) is None
            or not isinstance(agent, dict)
            or type(agent.get("priority")) is not int
            or agent.get("priority") not in {1, 2, 3}
            or not isinstance(agent.get("trigger_terms"), list)
            or not all(
                isinstance(term, str) and term.strip()
                for term in agent["trigger_terms"]
            )
        ):
            raise ValueError(
                "generated/agent-routing.json contains an invalid agent route"
            )
        if rule_id in catalog:
            raise ValueError(f"duplicate rule ID: {rule_id}")
        catalog[rule_id] = {"id": rule_id, "agent": agent}
    if not catalog:
        raise ValueError("generated/agent-routing.json contains no rules")
    return catalog


def _load_profiles(root: Path) -> tuple[list[str], dict[str, dict[str, Any]]]:
    data = tomllib.loads(_kit_path(root, "profiles.toml").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("profiles.toml schema_version must be 1")
    baseline = data.get("baseline_rules")
    profiles = data.get("profiles")
    if (
        not isinstance(baseline, list)
        or not baseline
        or not all(
            isinstance(item, str) and _RULE_ID_RE.fullmatch(item) for item in baseline
        )
    ):
        raise ValueError("profiles.toml baseline_rules is invalid")
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError("profiles.toml profiles is invalid")
    for name, profile in profiles.items():
        if not isinstance(name, str) or not isinstance(profile, dict):
            raise ValueError("profiles.toml profile is invalid")
        title = profile.get("title_zh")
        signals = profile.get("signals")
        focus = profile.get("focus_rules")
        verification = profile.get("verification")
        stop_conditions = profile.get("stop_conditions")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"profiles.toml profile {name} title_zh is invalid")
        if (
            not isinstance(signals, list)
            or not signals
            or not all(isinstance(item, str) and item.strip() for item in signals)
        ):
            raise ValueError(f"profiles.toml profile {name} signals is invalid")
        if (
            not isinstance(focus, list)
            or not focus
            or not all(
                isinstance(item, str) and _RULE_ID_RE.fullmatch(item) for item in focus
            )
        ):
            raise ValueError(f"profiles.toml profile {name} focus_rules is invalid")
        for field, value in (
            ("verification", verification),
            ("stop_conditions", stop_conditions),
        ):
            if (
                not isinstance(value, list)
                or not value
                or not all(isinstance(item, str) and item.strip() for item in value)
            ):
                raise ValueError(f"profiles.toml profile {name} {field} is invalid")
    return list(baseline), profiles


def route_task(root: Path, task: str, paths: tuple[str, ...] = ()) -> RouteResult:
    """Route by bounded signal matching and stable priority ordering."""
    if not isinstance(task, str) or not all(isinstance(path, str) for path in paths):
        raise ValueError("task and paths must be strings")
    if not task.strip():
        raise ValueError("task description is empty; nothing to route")
    catalog = _load_catalog(root)
    # An explicit rule ID that is not in the catalog is almost certainly a
    # typo. Say so instead of silently returning only the baseline rules.
    unknown = sorted(
        {
            match.upper()
            for match in _RULE_ID_RE.findall(task.upper())
            if match.upper() not in catalog
        }
    )
    if unknown:
        raise ValueError(f"unknown rule ID(s) in task: {', '.join(unknown)}")
    baseline, profiles = _load_profiles(root)
    declared = set(baseline)
    for profile in profiles.values():
        declared.update(profile["focus_rules"])
    missing = sorted(rule_id for rule_id in declared if rule_id not in catalog)
    if missing:
        raise ValueError(f"profiles.toml references unknown rules: {missing}")
    haystacks = (task, *paths)
    if _MUTABLE_DEFAULT.search(task):
        haystacks = (*haystacks, "可变默认值")
    selected_profiles: list[str] = []
    profile_matches: list[tuple[str, str]] = []
    selected_ids: list[str] = list(baseline)
    for name, profile in profiles.items():
        signals = tuple(profile["signals"])
        match = next(
            (signal for signal in signals if _matches(signal, haystacks)), None
        )
        if match is None:
            continue
        selected_profiles.append(name)
        profile_matches.append((name, match))
        selected_ids.extend(profile["focus_rules"])

    rule_matches: list[tuple[str, str]] = []
    for rule_id, rule in catalog.items():
        match = next(
            (
                term
                for term in rule["agent"]["trigger_terms"]
                if _matches(term, haystacks)
            ),
            None,
        )
        if match is not None:
            selected_ids.append(rule_id)
            rule_matches.append((rule_id, match))

    unique = {rule_id for rule_id in selected_ids if rule_id in catalog}
    ordered = sorted(
        unique,
        key=lambda rule_id: (catalog[rule_id]["agent"]["priority"], rule_id),
    )
    return RouteResult(
        profiles=tuple(selected_profiles),
        rules=tuple(ordered),
        profile_matches=tuple(profile_matches),
        rule_matches=tuple(rule_matches),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        result = route_task(args.root.resolve(), args.task, tuple(args.paths))
    except ValueError as exc:
        # Our own messages name the problem (empty task, unknown rule ID,
        # broken catalog) without echoing paths or task text.
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except (
        OSError,
        TypeError,
        json.JSONDecodeError,
        tomllib.TOMLDecodeError,
    ):
        print("ERROR: invalid routing inputs or AI kit catalog", file=sys.stderr)
        return 2
    output = json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n"
    sys.stdout.buffer.write(output.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
