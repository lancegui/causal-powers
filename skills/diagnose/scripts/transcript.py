import json

# What each record in a Claude Code session transcript means (one JSON record per line). Every
# meaning below was read off saved field runs and interactive sessions written by Claude Code
# 2.1.346 and 2.1.347; none is assumed from another client. One record can exceed a megabyte,
# so nothing here prints a whole record.
#
# human prompt         type user, no toolUseResult, isMeta and isCompactSummary not true, and
#                      promptSource typed, queued, suggestion_accepted or sdk
# not a human prompt   promptSource system (origin.kind task-notification, peer, auto-continuation);
#                      isMeta true (a skill body, "Stop hook feedback:"); isCompactSummary true;
#                      a string starting <command-name> or <local-command-stdout>
# tool call            type assistant, a message.content block of type tool_use (id, name, input)
# tool result          type user with toolUseResult; a content block of type tool_result, tool_use_id
# hook refusal         a tool result whose permissionDecision is decision reject, source hook; its
#                      text is "PreToolUse:<tool> hook error: " followed by the hook's reason
# hook text delivered  type attachment, attachment.type hook_additional_context: hookEvent, hookName,
#                      content (one string per hook), toolUseID (the tool call, for PreToolUse)
# hook ran with output attachment.type hook_success: command, exitCode, stdout. A hook that printed
#                      nothing leaves no record: "ran and stayed silent" and "not installed" look alike
# stop hold            type system, subtype stop_hook_summary, with the reason in hookErrors; then a
#                      user record, isMeta true, starting "Stop hook feedback:"
# compaction           type system, subtype compact_boundary; compactMetadata.trigger and .preTokens
# subagent             <session>/subagents/agent-<id>.jsonl beside agent-<id>.meta.json (agentType,
#                      toolUseId). In that file "user" is the dispatching agent, not the human
# background agent     its tool result has toolUseResult.isAsync true; the report arrives later as a
#                      user record, origin.kind task-notification, naming <tool-use-id> and <status>,
#                      or, when the model was mid-turn, as attachment.type queued_command with the
#                      same text in prompt and the agent's usage.totalTokens
# agent hand-back      attachment.type queued_command, commandMode prompt, origin.kind peer: model
#                      output, not the human
# usage                message.usage on assistant records. One API message is split over several
#                      records that repeat the same usage: count once per message.id
# request copies       type api-request-blob repeats an earlier message, tool blocks included, at a later
#                      line: only assistant and user records are the conversation
# plugin copy loaded   the path plugins/cache/causal-powers/causal-powers/<label>/ in skill and hook
#                      text. The label is a directory name, not proof of what the copy contained

HUMAN_SOURCES = {"typed", "queued", "suggestion_accepted", "sdk"}


def load(paths):
    # (path, line number, record) for every line that parses, in file order
    out = []
    for p in paths:
        for n, line in enumerate(open(p, errors="ignore"), 1):
            try:
                out.append((str(p), n, json.loads(line)))
            except json.JSONDecodeError:
                pass
    return out


def blocks(j):
    msg = j.get("message") or {}
    content = msg.get("content") if isinstance(msg, dict) else None
    return [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []


def prompt_text(j):
    # the human's words, or "" when the record is anything else
    if j.get("type") != "user" or j.get("toolUseResult") is not None or j.get("isMeta") or j.get("isCompactSummary"):
        return ""
    content = (j.get("message") or {}).get("content")
    text = content if isinstance(content, str) else "\n".join(c.get("text", "") for c in blocks(j) if c.get("type") == "text")
    if j.get("promptSource") in HUMAN_SOURCES:
        return text
    # a client that does not tag the source: plain text that is not a command or its output
    if j.get("promptSource") is None and j.get("origin") is None and not any(c.get("type") == "tool_result" for c in blocks(j)):
        return "" if text.lstrip().startswith("<") else text
    return ""


def tool_uses(evs):
    # one dict per tool call, in the order first seen, joined to its result
    uses, results = {}, {}
    for p, n, j in evs:
        if j.get("type") not in ("assistant", "user"):
            continue
        side = bool(j.get("parent_tool_use_id")) or bool(j.get("isSidechain")) or "subagents" in p
        for c in blocks(j):
            if c.get("type") == "tool_use":
                uses[c["id"]] = {"id": c["id"], "name": c["name"], "input": c.get("input") or {}, "side": side,
                                 "path": p, "line": n, "time": j.get("timestamp", ""), "cwd": j.get("cwd", "")}
            if c.get("type") == "tool_result":
                r = c.get("content")
                d = j.get("permissionDecision") or {}
                t = j.get("toolUseResult")
                # a background agent's result is only its launch; the report comes as a task notification
                results[c["tool_use_id"]] = {"result": r if isinstance(r, str) else json.dumps(r), "result_line": n,
                                             "is_error": bool(c.get("is_error")),
                                             "launched_in_background": isinstance(t, dict) and bool(t.get("isAsync")),
                                             "refused_by_hook": d.get("decision") == "reject" and d.get("source") == "hook"}
    none = {"result": "", "result_line": None, "is_error": False, "launched_in_background": False, "refused_by_hook": False}
    return [{**u, **results.get(k, none)} for k, u in uses.items()]


def tool_calls(evs):
    # (tool name, input, result text, came from a subagent)
    return [(u["name"], u["input"], u["result"], u["side"]) for u in tool_uses(evs)]


def said(evs):
    out = []
    for _, _, j in evs:
        if j.get("type") == "assistant":
            out += [c["text"] for c in blocks(j) if c.get("type") == "text"]
    return out
