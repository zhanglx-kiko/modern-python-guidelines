"""Regression tests for the offline deterministic AI router."""

from __future__ import annotations

import importlib.util
import io
import sys
import types
import zipfile
from pathlib import Path

from tools._common import REPO_ROOT, run_utf8_subprocess
from tools.package_ai import render_kit


def _router_module() -> types.ModuleType:
    path = REPO_ROOT / "ai" / "route.py"
    spec = importlib.util.spec_from_file_location("offline_ai_route", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_natural_task_terms_route_to_specific_rules() -> None:
    route = _router_module()
    default_list = route.route_task(REPO_ROOT, "修复默认列表共享的问题", ("basket.py",))
    assert "PY-FUN-001" in default_list.rules
    retry = route.route_task(REPO_ROOT, "增加网络重试", ("client.py",))
    assert "PY-NET-001" in retry.rules


def test_profile_signals_are_bounded_and_include_chinese_tasks() -> None:
    route = _router_module()
    cli = route.route_task(REPO_ROOT, "做个命令行导入工具", ("importer.py",))
    assert "cli_batch" in cli.profiles
    unrelated = route.route_task(REPO_ROOT, "修改 main.py", ("main.py",))
    assert "ai_application" not in unrelated.profiles
    domain_model = route.route_task(REPO_ROOT, "调整领域模型", ("domain/model.py",))
    assert "ai_application" not in domain_model.profiles
    assert "web_service" not in domain_model.profiles
    api_route = route.route_task(REPO_ROOT, "修改 API 路由", ("routes.py",))
    assert "web_service" in api_route.profiles
    router_refactor = route.route_task(REPO_ROOT, "重构路由器接口", ("router.py",))
    assert "web_service" not in router_refactor.profiles
    database = route.route_task(REPO_ROOT, "修复数据库事务", ("db.py",))
    assert "library" not in database.profiles


def test_profile_selection_uses_project_signals_beyond_src_layout() -> None:
    route = _router_module()
    for task, path, expected in (
        ("重命名预览改成每行一对新旧文件名", "src/cli/batch_rename.py", "cli_batch"),
        ("Ship package data with our client library", "src/pkg.py", "library"),
        ("PATCH 接口使用 If-Match 做条件更新", "app/routes.py", "web_service"),
        ("让大语言模型提取工单的退货原因", "assistant/extract.py", "ai_application"),
    ):
        assert route.route_task(REPO_ROOT, task, (path,)).profiles == (expected,)


def test_routing_recognizes_topics_without_specific_variable_names() -> None:
    route = _router_module()
    for task, rule_id in (
        ("函数的参数写了 history=[]，第二次调用拿到旧值", "PY-FUN-001"),
        ("函数签名含 records: list[int] = []", "PY-FUN-001"),
        ("def process(cache = {}): ...", "PY-FUN-001"),
        ("商品打折后按整单四舍五入到分", "PY-NUM-001"),
        ("Convert a UTC datetime to local time", "PY-TIM-001"),
        ("Distinguish a missing key from an explicit None", "PY-OBJ-002"),
    ):
        result = route.route_task(REPO_ROOT, task)
        assert rule_id in result.rules, task
        assert not result.profiles


def test_ordinary_assignments_and_unrelated_terms_keep_only_baseline() -> None:
    route = _router_module()
    for task in (
        "局部变量 history=[]，随后循环填充",
        "def reset(): items=[]",
        "用 float 表示温度 2.675，修改 New York 站名",
        "重跑一次测试并检查 JSON response 日志格式",
        "Sort dictionary keys alphabetically",
        "更新退款页面文案和按钮名称",
    ):
        result = route.route_task(REPO_ROOT, task, ("src/common/helpers.py",))
        assert not result.profiles, task
        assert set(result.rules) == {"PY-SEC-001", "PY-TST-001", "PY-VAL-001"}, task


def test_baseline_is_present_and_priority_order_is_stable() -> None:
    route = _router_module()
    result = route.route_task(REPO_ROOT, "模型输出写入审批", ("agent.py",))
    assert {"PY-SEC-001", "PY-VAL-001", "PY-TST-001"} <= set(result.rules)
    priorities = {
        rule_id: next(
            item["priority"]
            for item in route.json.loads(
                (REPO_ROOT / "generated" / "agent-routing.json").read_text(
                    encoding="utf-8"
                )
            )["rules"]
            if item["id"] == rule_id
        )
        for rule_id in result.rules
    }
    assert list(result.rules) == sorted(
        result.rules, key=lambda rule_id: (priorities[rule_id], rule_id)
    )


def test_extracted_kit_is_routable_without_maintainer_tools(tmp_path: Path) -> None:
    route = _router_module()
    with zipfile.ZipFile(io.BytesIO(render_kit(REPO_ROOT))) as archive:
        archive.extractall(tmp_path)
    result = route.route_task(tmp_path, "修复默认列表共享的问题", ("basket.py",))
    assert "PY-FUN-001" in result.rules


def test_extracted_rule_is_bounded_to_clause_and_exceptions(tmp_path: Path) -> None:
    with zipfile.ZipFile(io.BytesIO(render_kit(REPO_ROOT))) as archive:
        archive.extractall(tmp_path)
    completed = run_utf8_subprocess(
        [sys.executable, "-B", "ai/rule.py", "--root", str(tmp_path), "PY-FUN-001"],
        cwd=tmp_path,
    )
    assert completed.returncode == 0
    assert "## 规则正文" in completed.stdout
    assert "## 适用边界与例外" in completed.stdout
    assert "## 设计理由" not in completed.stdout


def test_maintenance_wrapper_runs_as_direct_script() -> None:
    completed = run_utf8_subprocess(
        [
            sys.executable,
            "-B",
            str(REPO_ROOT / "tools/ai_route.py"),
            "修复默认列表共享的问题",
            "basket.py",
        ],
        cwd=REPO_ROOT,
    )
    assert completed.returncode == 0
    assert "PY-FUN-001" in completed.stdout


def test_profile_signals_cover_previously_missed_scenarios() -> None:
    route = _router_module()
    library = route.route_task(
        REPO_ROOT,
        "Our Python package is on PyPI. Extend the exported format_price function.",
        ("src/pricekit/formatting.py",),
    )
    assert "library" in library.profiles
    data = route.route_task(
        REPO_ROOT,
        "把销售明细按门店分组汇总，金额精确到分",
        ("pipelines/daily_sales.py",),
    )
    assert "data_processing" in data.profiles
    assert "PY-NUM-001" in data.rules
    ai = route.route_task(
        REPO_ROOT,
        "模型流式输出时用户取消生成，要释放连接",
        ("assistant/stream.py",),
    )
    assert "ai_application" in ai.profiles
    assert "PY-ASY-001" in ai.rules
    null_patch = route.route_task(
        REPO_ROOT,
        "PATCH 时区分字段省略与显式 null 清空",
        ("app/routes/profiles.py",),
    )
    assert "PY-OBJ-002" in null_patch.rules
    unrelated = route.route_task(REPO_ROOT, "调整按钮颜色", ("ui/theme.py",))
    assert unrelated.profiles == ()


def test_empty_task_and_unknown_rule_id_are_not_silently_routed() -> None:
    route = _router_module()
    for task in ("", "   ", "\n\t"):
        try:
            route.route_task(REPO_ROOT, task)
        except ValueError as exc:
            assert "empty" in str(exc)
        else:  # pragma: no cover - failure message only
            raise AssertionError(f"empty task routed silently: {task!r}")
    for task in ("按 PY-XXX-999 修", "see py-fun-999 for details"):
        try:
            route.route_task(REPO_ROOT, task)
        except ValueError as exc:
            assert "unknown rule ID" in str(exc)
        else:  # pragma: no cover - failure message only
            raise AssertionError(f"unknown rule ID routed silently: {task!r}")
    known = route.route_task(REPO_ROOT, "按 PY-FUN-001 修默认列表", ("basket.py",))
    assert "PY-FUN-001" in known.rules


def test_route_and_rule_cli_report_bad_input_on_stderr() -> None:
    for argv, needle in (
        (["ai/route.py", "--root", ".", ""], "empty"),
        (["ai/route.py", "--root", ".", "按 PY-XXX-999 修"], "PY-XXX-999"),
        (["ai/rule.py", "--root", ".", "PY-FUN-999"], "unknown rule ID"),
        (["ai/rule.py", "--root", ".", ""], "invalid rule ID"),
    ):
        completed = run_utf8_subprocess([sys.executable, "-B", *argv], cwd=REPO_ROOT)
        assert completed.returncode == 2, argv
        assert needle in completed.stderr, argv
        assert completed.stdout == "", argv
