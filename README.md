# prompt-diff

**Deterministic Prompt Regression Tester, Token-Cost Diff Benchmarker & stdio MCP Server**

Catch prompt regressions and token-bloat bills before shipping. Diff baseline vs candidate prompts, calculate monthly USD impact across GPT-4o/Claude/Gemini/DeepSeek, enforce must-contain/forbid assertions, and fail CI deterministically.

## Install Agent Skill (Claude Code / Cursor / Hermes / OpenClaw)
```bash
npx skills add chaladshop/prompt-diff --skill prompt-diff
```

## Quick Start (Zero External Python Dependencies)
```bash
python3 prompt_diff.py compare v1.txt v2.txt --model gpt-4o-mini --monthly-calls 500000 --max-token-increase-pct 15
python3 prompt_diff.py suite regression_suite.json
```

## Run as stdio MCP Server
```bash
python3 prompt_diff.py mcp
```

## Pro Pack & Suite
- 🚀 Launch Special: use code **`LAUNCH20`** at Stripe Checkout for **20% OFF**!
- **prompt-diff Pro CI Pack ($19 one-time):** https://buy.stripe.com/dRm4gy56Z0Hu5Ym7KocjS06
- **All-Access Suite Bundle ($39 — all 6 Pro Packs):** https://buy.stripe.com/4gM7sK0QJ4XKbiG2q4cjS02
- **Chaladshop AI Tools Hub:** https://www.chaladshop.store

<!-- CHALADSHOP-10-SUITE -->
---

## Part of the Chaladshop 10-Tool Local-First AI Agent Suite

Explore all **10 MIT open-core CLI tools & stdio MCP servers** (including the new **[`agent-vault-kit`](https://github.com/chaladshop/agent-vault-kit)** zero-trust 2FA/cookie vault kit):
- **Full Directory & Live CLI Specimen:** [https://www.chaladshop.store](https://www.chaladshop.store)
- **All 10 Pro Packs Bundle ($39 one-time — $200 value, use `LAUNCH20` for 20% off → $31.20):** [Unlock All-Access Suite](https://buy.stripe.com/4gM7sK0QJ4XKbiG2q4cjS02)
- **Free 10-Tool AI Agent Cheat Sheet:** [Get Free Kit](https://www.chaladshop.store/#free-kit)
