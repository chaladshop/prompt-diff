#!/usr/bin/env python3
"""prompt-diff — Deterministic Prompt Regression Tester, Token-Cost Diff Benchmarker & stdio MCP Server."""
from __future__ import annotations

import argparse
import difflib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

VERSION = "0.1.0"

MODEL_RATES_PER_1M = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "claude-3.5-sonnet": {"input": 3.00, "output": 15.00},
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
    "deepseek-chat": {"input": 0.27, "output": 1.10},
}


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    words = len(re.findall(r"\S+", text))
    chars = len(text)
    return max(1, int(math.ceil(max(chars / 4.0, words * 1.3))))


def compare_prompts(
    baseline_text: str,
    candidate_text: str,
    model: str = "gpt-4o-mini",
    monthly_calls: int = 100_000,
    must_contain: list[str] | None = None,
    must_not_contain: list[str] | None = None,
    max_token_increase_pct: float | None = None,
) -> dict[str, Any]:
    base_tok = estimate_tokens(baseline_text)
    cand_tok = estimate_tokens(candidate_text)
    delta_tok = cand_tok - base_tok
    delta_pct = round((delta_tok / base_tok) * 100.0, 2) if base_tok else 0.0

    rate = MODEL_RATES_PER_1M.get(model, MODEL_RATES_PER_1M["gpt-4o-mini"])["input"]
    base_cost = round((base_tok * monthly_calls / 1_000_000) * rate, 4)
    cand_cost = round((cand_tok * monthly_calls / 1_000_000) * rate, 4)
    monthly_delta_usd = round(cand_cost - base_cost, 4)

    sim = round(difflib.SequenceMatcher(None, baseline_text, candidate_text).ratio(), 4)
    diff_lines = list(
        difflib.unified_diff(
            baseline_text.splitlines(),
            candidate_text.splitlines(),
            fromfile="baseline",
            tofile="candidate",
            lineterm="",
        )
    )

    failures = []
    for kw in (must_contain or []):
        if kw not in candidate_text:
            failures.append(f"missing required phrase: {kw}")
    for kw in (must_not_contain or []):
        if kw in candidate_text:
            failures.append(f"contains forbidden phrase: {kw}")
    if max_token_increase_pct is not None and delta_pct > max_token_increase_pct:
        failures.append(f"token bloat {delta_pct}% exceeds max {max_token_increase_pct}%")

    return {
        "pass": len(failures) == 0,
        "model": model,
        "monthly_calls": monthly_calls,
        "baseline_tokens": base_tok,
        "candidate_tokens": cand_tok,
        "delta_tokens": delta_tok,
        "delta_pct": delta_pct,
        "baseline_monthly_usd": base_cost,
        "candidate_monthly_usd": cand_cost,
        "monthly_cost_delta_usd": monthly_delta_usd,
        "similarity_ratio": sim,
        "failures": failures,
        "unified_diff": diff_lines[:120],
    }


def run_suite(suite_path: str) -> dict[str, Any]:
    spec = json.loads(Path(suite_path).read_text(encoding="utf-8"))
    results = []
    passed = 0
    for case in spec.get("cases") or []:
        r = compare_prompts(
            baseline_text=case.get("baseline", ""),
            candidate_text=case.get("candidate", ""),
            model=case.get("model", spec.get("model", "gpt-4o-mini")),
            monthly_calls=int(case.get("monthly_calls", spec.get("monthly_calls", 100_000))),
            must_contain=case.get("must_contain"),
            must_not_contain=case.get("must_not_contain"),
            max_token_increase_pct=case.get("max_token_increase_pct"),
        )
        r["name"] = case.get("name", "unnamed")
        if r["pass"]:
            passed += 1
        results.append(r)
    return {
        "pass": passed == len(results),
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
    }


def serve_mcp() -> None:
    tools = [
        {
            "name": "prompt_compare",
            "description": "Compare a baseline prompt against a candidate prompt for token delta, monthly USD spend impact, similarity, and guard assertions.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "baseline_text": {"type": "string"},
                    "candidate_text": {"type": "string"},
                    "model": {"type": "string", "default": "gpt-4o-mini"},
                    "monthly_calls": {"type": "integer", "default": 100000},
                    "must_contain": {"type": "array", "items": {"type": "string"}},
                    "must_not_contain": {"type": "array", "items": {"type": "string"}},
                    "max_token_increase_pct": {"type": "number"},
                },
                "required": ["baseline_text", "candidate_text"],
            },
        },
        {
            "name": "prompt_run_suite",
            "description": "Execute a JSON prompt regression suite file and return pass/fail CI metrics.",
            "inputSchema": {
                "type": "object",
                "properties": {"suite_path": {"type": "string"}},
                "required": ["suite_path"],
            },
        },
    ]
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except Exception:
            continue
        mid = msg.get("id")
        method = msg.get("method")
        params = msg.get("params") or {}
        if method == "initialize":
            res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "prompt-diff", "version": VERSION}}
        elif method == "tools/list":
            res = {"tools": tools}
        elif method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") or {}
            if name == "prompt_compare":
                out = compare_prompts(**args)
            elif name == "prompt_run_suite":
                out = run_suite(args["suite_path"])
            else:
                out = {"error": f"unknown tool: {name}"}
            res = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
        else:
            if mid is None:
                continue
            res = {}
        if mid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": res}) + "\n")
            sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="prompt-diff", description="Deterministic Prompt Regression & Token-Cost Diff CLI.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("compare", help="Compare two prompt files for token/cost/assertion regressions")
    p1.add_argument("baseline")
    p1.add_argument("candidate")
    p1.add_argument("--model", default="gpt-4o-mini")
    p1.add_argument("--monthly-calls", type=int, default=100_000)
    p1.add_argument("--must-contain", action="append", default=[])
    p1.add_argument("--must-not-contain", action="append", default=[])
    p1.add_argument("--max-token-increase-pct", type=float, default=None)

    p2 = sub.add_parser("suite", help="Run a JSON prompt regression suite for CI")
    p2.add_argument("suite_json")

    sub.add_parser("mcp", help="Run prompt-diff as a stdio MCP server")
    args = ap.parse_args(argv)

    if args.cmd == "mcp":
        serve_mcp()
        return 0
    if args.cmd == "compare":
        res = compare_prompts(
            Path(args.baseline).read_text(encoding="utf-8"),
            Path(args.candidate).read_text(encoding="utf-8"),
            model=args.model,
            monthly_calls=args.monthly_calls,
            must_contain=args.must_contain,
            must_not_contain=args.must_not_contain,
            max_token_increase_pct=args.max_token_increase_pct,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["pass"] else 1
    if args.cmd == "suite":
        res = run_suite(args.suite_json)
        print(json.dumps(res, indent=2))
        return 0 if res["pass"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
