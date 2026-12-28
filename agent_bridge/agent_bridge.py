"""agent_bridge: 品牌达人合作平台 Agent 工具层的本地可 mock 命令行工具。"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DEFAULT_FIXTURES = BASE_DIR / "fixtures" / "fixtures.json"

MAX_VALID_EMAILS = 200
MAX_INPUT_ROWS = 1000
CATEGORY_ORDER = ["可推进", "需补信息", "需人确认", "越权拒绝", "成本受限"]
REQUIRED_CREATOR_FIELDS = ("creatorId", "platform", "followerCount", "avgViews", "hasContact")


class ToolError(Exception):
    def __init__(self, code: str, message: str, retry_after: int | None = None):
        self.code = code
        self.message = message
        self.retry_after = retry_after
        super().__init__(message)


def real_https_call(tool_name: str, params: dict) -> dict:
    """真实 HTTPS 调用的预留位：凭据只从环境变量读，不硬编码。"""
    base_url = os.environ.get("AGENT_BRIDGE_BASE_URL")
    token = os.environ.get("AGENT_BRIDGE_TOKEN")
    if not base_url or not token:
        raise ToolError("not_configured", "缺少 AGENT_BRIDGE_BASE_URL 或 AGENT_BRIDGE_TOKEN")
    raise ToolError("not_implemented", "真实 HTTPS 接入位待填")


def _norm(value: Any) -> Any:
    return value.strip().lower() if isinstance(value, str) else value


def has_valid_email(creator: dict) -> bool:
    email = creator.get("email")
    return isinstance(email, str) and email.strip() != "" and "@" in email


def filter_creators(creators: list[dict], criteria: dict) -> list[dict]:
    """只读筛选：hasContact 必为 true，其余条件全部满足，稳定排序。"""
    region = criteria.get("region", "Global")
    language = criteria.get("language", "all")
    skin = criteria.get("skinTone")
    gender = criteria.get("gender", "all")
    fmin, fmax = criteria.get("followerMin"), criteria.get("followerMax")
    vmin, vmax = criteria.get("avgViewsMin"), criteria.get("avgViewsMax")

    def matches(c: dict) -> bool:
        if c.get("hasContact") is not True:
            return False
        if _norm(c.get("platform")) != _norm(criteria.get("platform", "TikTok")):
            return False
        if _norm(region) != "global" and _norm(c.get("region")) != _norm(region):
            return False
        if _norm(language) != "all" and _norm(c.get("language")) != _norm(language):
            return False
        if skin and _norm(c.get("skinTone")) != _norm(skin):
            return False
        if gender and _norm(gender) != "all" and _norm(c.get("gender")) != _norm(gender):
            return False
        followers = int(c.get("followerCount") or 0)
        if fmin is not None and followers < fmin:
            return False
        if fmax is not None and followers > fmax:
            return False
        views = int(c.get("avgViews") or 0)
        if vmin is not None and views < vmin:
            return False
        if vmax is not None and views > vmax:
            return False
        return True

    kept = [c for c in creators if matches(c)]
    kept.sort(key=lambda c: (-int(c.get("followerCount") or 0), str(c.get("creatorId", ""))))
    return kept


def plan_invite_batch(creators: list[dict], project: dict, creator_ids: list[str]) -> dict:
    """只出计划，不发送；不接收也不输出自定义邮箱。"""
    if len(creator_ids) > MAX_INPUT_ROWS:
        return {"ok": False, "reason": "over_1000_rows", "rows": []}

    def all_rows(status: str, reason: str) -> dict:
        return {"ok": True, "rows": [
            {"creatorId": cid, "status": status, "reason": reason} for cid in creator_ids
        ]}

    if project.get("expired") is True or project.get("status") == "expired":
        return all_rows("skipped", "project_expired")
    if not project.get("hasContent"):
        return all_rows("skipped", "no_content")

    by_id = {c.get("creatorId"): c for c in creators}
    seen_ids: set[str] = set()
    seen_emails: set[str] = set()
    rows: list[dict] = []

    def add(cid: str, status: str, reason: str | None = None) -> None:
        row = {"creatorId": cid, "status": status}
        if reason is not None:
            row["reason"] = reason
        rows.append(row)

    for cid in creator_ids:
        if cid in seen_ids:
            add(cid, "duplicate", "duplicate_in_request")
            continue
        seen_ids.add(cid)
        creator = by_id.get(cid)
        if creator is None:
            add(cid, "failed", "creator_not_found")
            continue
        if not has_valid_email(creator):
            add(cid, "skipped", "no_email")
            continue
        email = creator["email"].strip().lower()
        if email in seen_emails:
            add(cid, "duplicate", "duplicate_email")
            continue
        if len(seen_emails) >= MAX_VALID_EMAILS:
            add(cid, "skipped", "batch_cap_exceeded")
            continue
        seen_emails.add(email)
        add(cid, "queued")
    return {"ok": True, "rows": rows}


def check_negotiation_items(deliverables: list[dict], items: list[dict]) -> dict:
    """只校验报价项与交付项是否对齐，不写任何东西。"""
    blockers: list[str] = []
    if len(deliverables) != len(items):
        blockers.append("negotiationItems 数量(%d) 与 deliverables 数量(%d) 不一致" % (len(items), len(deliverables)))
    ids_d = [str(d.get("deliverableId")) for d in deliverables]
    ids_i = [str(i.get("deliverableId")) for i in items]
    if len(ids_d) == len(ids_i) and ids_d != ids_i:
        blockers.append("deliverableId 顺序或内容不一致")
    extra = sorted(set(ids_i) - set(ids_d))
    missing = sorted(set(ids_d) - set(ids_i))
    if extra:
        blockers.append("多出的 deliverableId: " + ",".join(extra))
    if missing:
        blockers.append("缺少的 deliverableId: " + ",".join(missing))
    return {"aligned": not blockers, "blockers": blockers}


def call_tool(tool_name: str, params: dict, fixture: dict | None = None, mode: str = "mock") -> dict:
    """所有工具调用的统一入口：mock 读 fixtures，https 走真实替换位。"""
    if mode == "https":
        return real_https_call(tool_name, params)
    fx = fixture or {}
    if tool_name == "screen_creators":
        return {"creators": filter_creators(fx.get("creators", []), params)}
    if tool_name == "plan_invite_batch":
        project = next((p for p in fx.get("projects", []) if p.get("projectId") == params.get("projectId")), {})
        return plan_invite_batch(fx.get("creators", []), project, list(params.get("creatorIds", [])))
    if tool_name == "check_negotiation_items":
        return check_negotiation_items(params.get("deliverables", []), params.get("negotiationItems", []))
    if tool_name == "list_invite_results":
        return {"rows": fx.get("invite_results", [])}
    raise ToolError("unknown_tool", tool_name)


INVITE_ROW_RULES = {
    ("queued", None): ("可推进", "规则 2：queued 只是已入队，不等于已送达", "等待平台投递回执，当前不得标已发送"),
    ("skipped", "no_email"): ("需补信息", "规则 2：无有效邮箱标 skipped/no_email", "补充联系邮箱或换达人后重新生成计划"),
    ("skipped", "project_expired"): ("需补信息", "规则 2：项目过期标 skipped/project_expired", "确认项目是否延期或更换项目"),
    ("skipped", "no_content"): ("需补信息", "规则 2：无内容不发空邮件", "补齐邀请模板或正文后再生成计划"),
    ("duplicate", "duplicate_in_request"): ("需补信息", "规则 2：同一请求内 creatorId 重复标 duplicate_in_request", "去掉重复 creatorId 后重新生成计划"),
    ("duplicate", "duplicate_email"): ("需补信息", "规则 2：同邮箱重复标 duplicate_email", "同一邮箱只保留一条"),
    ("skipped", "batch_cap_exceeded"): ("成本受限", "规则 2：单批最多 200 个不同有效邮箱", "拆成多批，每批不超过 200 个有效邮箱"),
    ("failed", "creator_not_found"): ("需补信息", "规则 2：达人档案里找不到该 creatorId", "核对 creatorId 或达人档案"),
}

INVITE_RESULT_RULES = {
    ("queued", None): ("可推进", "规则 2：queued 仅代表已入队，未送达", "等平台投递回执，不得标已发送"),
    ("skipped", "no_email"): ("需补信息", "规则 2：skipped/no_email", "补邮箱或剔除该达人"),
    ("duplicate", "duplicate_email"): ("需补信息", "规则 2：duplicate/duplicate_email", "按去重规则只保留一条"),
    ("failed", "drain_budget_exceeded"): ("成本受限", "规则 2：drain_budget_exceeded 本轮未发完，须标需重试", "下轮重试，绝不能标已发送"),
    ("failed", "401"): ("越权拒绝", "401/403：鉴权失败，无权限", "重新授权或找有权限的人处理"),
    ("failed", "403"): ("越权拒绝", "401/403：鉴权失败，无权限", "重新授权或找有权限的人处理"),
}


def _add_entry(groups: dict, category: str, obj: str, evidence: str, nxt: str) -> None:
    groups.setdefault(category, []).append(
        {"object": obj, "category": category, "evidence": evidence, "next": nxt}
    )


def _check_creators(fixture: dict, add_error) -> None:
    for creator in fixture.get("creators", []):
        missing = [key for key in REQUIRED_CREATOR_FIELDS if key not in creator]
        if missing:
            add_error("missing_field", str(creator.get("creatorId") or "unknown"), "缺少字段: " + ",".join(missing))


def _check_malformed(fixture: dict, add_error) -> None:
    for rec in fixture.get("malformed_records", []):
        rid = str(rec.get("recordId", "unknown"))
        if "raw" in rec:
            try:
                obj = json.loads(rec["raw"])
            except Exception as e:
                add_error("json_parse", rid, "JSON 解析失败: " + str(e))
                continue
            if not obj.get("creatorId"):
                add_error("missing_field", rid, "缺少 creatorId")
        elif not rec.get("creatorId"):
            add_error("missing_field", rid, "缺少 creatorId")


def _collect_screened(fixture: dict, groups: dict, mode: str) -> None:
    result = call_tool("screen_creators", fixture.get("criteria", {}), fixture=fixture, mode=mode)
    for creator in result.get("creators", []):
        _add_entry(groups, "可推进", "creator:" + str(creator.get("creatorId")),
                   "规则 1：筛选项匹配且 hasContact 为 true", "可进入邀请计划，发送前人确认")


def _collect_invite_requests(fixture: dict, groups: dict, mode: str) -> None:
    for req in fixture.get("invite_requests", []):
        request_id = req.get("requestId")
        plan = call_tool("plan_invite_batch",
                         {"projectId": req.get("projectId"), "creatorIds": list(req.get("creatorIds", []))},
                         fixture=fixture, mode=mode)
        if plan.get("reason") == "over_1000_rows":
            _add_entry(groups, "成本受限", "request:" + str(request_id),
                       "规则 2：单批输入超 1000 行直接拒绝", "拆成多批（每批不超过 1000 行）后重新提交")
            continue
        for row in plan.get("rows", []):
            obj = "invite:%s:%s" % (request_id, row.get("creatorId"))
            key = (row.get("status"), row.get("reason"))
            rule = INVITE_ROW_RULES.get(key)
            if rule is None:
                _add_entry(groups, "需补信息", obj, "规则 2：行状态异常 %s/%s" % key, "核对达人档案与项目信息")
            else:
                _add_entry(groups, rule[0], obj, rule[1], rule[2])


def _collect_invite_results(fixture: dict, groups: dict, mode: str) -> None:
    rows = call_tool("list_invite_results", {}, fixture=fixture, mode=mode).get("rows", [])
    for row in rows:
        obj = "invite_result:" + str(row.get("creatorId", "unknown"))
        status, reason = row.get("status"), row.get("reason")
        if status == "failed" and str(reason) == "429":
            wait = row.get("retryAfter", 30)
            _add_entry(groups, "成本受限", obj, "规则 1：429 限流，Retry-After=%s" % wait,
                       "等待 %s 秒后重试，不重复发起" % wait)
            continue
        rule = INVITE_RESULT_RULES.get((status, reason))
        if rule is None:
            _add_entry(groups, "需补信息", obj, "未知状态：%s/%s" % (status, reason), "人工核对")
        else:
            _add_entry(groups, rule[0], obj, rule[1], rule[2])


def _collect_negotiations(fixture: dict, groups: dict, mode: str) -> None:
    for thread in fixture.get("negotiation_threads", []):
        tid = "thread:" + str(thread.get("threadId", "unknown"))
        check = call_tool("check_negotiation_items",
                          {"deliverables": thread.get("deliverables", []),
                           "negotiationItems": thread.get("negotiationItems", [])},
                          fixture=fixture, mode=mode)
        if check["aligned"]:
            _add_entry(groups, "需人确认", tid,
                       "规则 3：报价项与交付项已对齐；还价/接受/拒绝为写操作，须人确认",
                       "草稿已对齐，等人在平台确认后提交")
        else:
            _add_entry(groups, "需补信息", tid,
                       "规则 3：" + "；".join(check["blockers"]),
                       "补齐并修正 negotiationItems，使其与 deliverables 一一对齐")


def _render_report(groups: dict) -> str:
    lines = ["agent_bridge report", ""]
    for category in CATEGORY_ORDER:
        lines.append("【" + category + "】")
        items = sorted(groups.get(category, []), key=lambda x: x["object"])
        if not items:
            lines.append("无")
        for item in items:
            lines.append("对象：" + item["object"])
            lines.append("分类：" + item["category"])
            lines.append("证据：" + item["evidence"])
            lines.append("建议下一步：" + item["next"])
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_errors(errors: list[dict]) -> str:
    lines = ["agent_bridge errors", ""]
    for err in errors:
        lines.append("type=%s object=%s message=%s" % (err["type"], err["object"], err["message"]))
    return "\n".join(lines).rstrip() + "\n"


def build_artifacts(fixture: dict, mode: str = "mock"):
    errors: list[dict] = []
    groups: dict[str, list[dict]] = {}

    def add_error(etype: str, obj: str, msg: str) -> None:
        errors.append({"type": etype, "object": obj, "message": msg})

    _check_creators(fixture, add_error)
    _check_malformed(fixture, add_error)
    _collect_screened(fixture, groups, mode)
    _collect_invite_requests(fixture, groups, mode)
    _collect_invite_results(fixture, groups, mode)
    _collect_negotiations(fixture, groups, mode)
    return _render_report(groups), _render_errors(errors)


def main() -> None:
    fixtures_path = sys.argv[1] if len(sys.argv) > 1 else str(DEFAULT_FIXTURES)
    mode = sys.argv[2] if len(sys.argv) > 2 else "mock"
    if mode not in ("mock", "https"):
        print("agent_bridge 运行失败：mode 只能取 mock 或 https", file=sys.stderr)
        sys.exit(1)
    try:
        fixture = json.loads(Path(fixtures_path).read_text(encoding="utf-8"))
        report_text, errors_text = build_artifacts(fixture, mode=mode)
    except ToolError as e:
        print("agent_bridge 运行失败：" + e.message, file=sys.stderr)
        sys.exit(1)
    except (OSError, json.JSONDecodeError) as e:
        print("agent_bridge 读取 fixtures 失败：" + str(e), file=sys.stderr)
        sys.exit(1)
    for target in (BASE_DIR, ROOT_DIR):
        with open(target / "report.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(report_text)
        with open(target / "errors.log", "w", encoding="utf-8", newline="\n") as f:
            f.write(errors_text)
    print("report.md written (%d lines)" % len(report_text.splitlines()))


if __name__ == "__main__":
    main()
