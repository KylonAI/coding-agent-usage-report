"""Pricing tests for scripts/scan_usage.py. Standard library only.

Run from the repository root:

    python3 -I -m unittest discover -s tests -v

Expected prices come from https://platform.claude.com/docs/en/about-claude/pricing
(checked 2026-12-30), USD per million tokens. All usage below is synthetic, and the
end-to-end test reads a temporary home folder, never the real one.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location("scan_usage", ROOT / "scripts" / "scan_usage.py")
scan_usage = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(scan_usage)

M = 1_000_000

# (input, output, cache read, 5-minute cache write, 1-hour cache write), one row per
# model on the official pricing page. Haiku 5.5 is the rate for prompts up to 100,000 tokens.
OFFICIAL = {
    "claude-fable-5-2": (8.00, 40.00, 0.20, 10.00, 16.00),
    "claude-mythos-5-2": (8.00, 40.00, 0.20, 10.00, 16.00),
    "claude-fable-5-1": (10.00, 50.00, 0.25, 12.50, 20.00),
    "claude-mythos-5-1": (10.00, 50.00, 0.25, 12.50, 20.00),
    "claude-fable-5": (10.00, 50.00, 1.00, 12.50, 20.00),
    "claude-mythos-5": (10.00, 50.00, 1.00, 12.50, 20.00),
    "claude-opus-5-6": (4.00, 20.00, 0.20, 5.00, 8.00),
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00, 8.00),
    "claude-opus-5": (5.00, 25.00, 0.50, 6.25, 10.00),
    "claude-opus-4-8": (5.00, 25.00, 0.50, 6.25, 10.00),
    "claude-opus-4-7": (5.00, 25.00, 0.50, 6.25, 10.00),
    "claude-opus-4-6": (5.00, 25.00, 0.50, 6.25, 10.00),
    "claude-opus-4-5": (5.00, 25.00, 0.50, 6.25, 10.00),
    "claude-opus-4-1": (15.00, 75.00, 1.50, 18.75, 30.00),
    "claude-opus-4": (15.00, 75.00, 1.50, 18.75, 30.00),
    "claude-sonnet-5-6": (2.00, 10.00, 0.10, 2.50, 4.00),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50, 4.00),
    "claude-sonnet-5": (2.00, 10.00, 0.20, 2.50, 4.00),
    "claude-sonnet-4-6": (3.00, 15.00, 0.30, 3.75, 6.00),
    "claude-sonnet-4-5": (3.00, 15.00, 0.30, 3.75, 6.00),
    "claude-sonnet-4": (3.00, 15.00, 0.30, 3.75, 6.00),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125, 0.20),
    "claude-haiku-4-5": (1.00, 5.00, 0.10, 1.25, 2.00),
}


def four_rates(model):
    """Input, output, cache-read and 5-minute write rates, one category at a time,
    through the six positional arguments every reader already uses."""
    est = scan_usage.estimate_gtv_usd
    return (
        est(model, M, 0, 0, 0, 0),
        est(model, 0, M, 0, 0, 0),
        est(model, 0, 0, M, 0, 0),
        est(model, 0, 0, 0, M, 0),
    )


class OfficialTableTest(unittest.TestCase):
    def test_every_row_input_output_cache_read_5m_write(self):
        for model, rates in OFFICIAL.items():
            with self.subTest(model=model):
                got = four_rates(model)
                for name, g, want in zip(("input", "output", "cache read", "5m write"), got, rates[:4]):
                    self.assertAlmostEqual(g, want, places=9, msg=f"{model} {name}")

    def test_every_row_is_a_list_price(self):
        for model in OFFICIAL:
            with self.subTest(model=model):
                self.assertTrue(scan_usage.price_for(model)[1], f"{model} should be a list price")

    def test_every_row_1h_write(self):
        for model, rates in OFFICIAL.items():
            with self.subTest(model=model):
                got = scan_usage.estimate_gtv_usd(model, 0, 0, 0, M, 0, cache_write_1h=M)
                self.assertAlmostEqual(got, rates[4], places=9)


class IdFormsTest(unittest.TestCase):
    # id as a reader may see it (raw or after sanitize_model_label) -> official row
    FORMS = {
        "claude-opus-4-1-20250805": "claude-opus-4-1",
        "claude-opus-4-20250514": "claude-opus-4",
        "claude-sonnet-4-5-20250929": "claude-sonnet-4-5",
        "claude-haiku-4-5-20251001": "claude-haiku-4-5",
        "anthropic.claude-opus-4-1-20250805-v1:0": "claude-opus-4-1",
        "us.anthropic.claude-sonnet-4-5-20250929-v1:0": "claude-sonnet-4-5",
        "claude-opus-4-1@20250805": "claude-opus-4-1",
        "claude-opus-4-120250805": "claude-opus-4-1",  # the Vertex id after sanitize_model_label
        "anthropic/claude-opus-4.1": "claude-opus-4-1",
        "claude-opus-4.1": "claude-opus-4-1",
        "claude-opus-41": "claude-opus-4-1",  # GitHub Copilot
        "claude-haiku-5.5": "claude-haiku-5-5",
        "claude-opus-5.5": "claude-opus-5-5",
        "claude-fable-5.2": "claude-fable-5-2",
        "claude-sonnet-5.6": "claude-sonnet-5-6",
        "claude-opus-4-6[1m]": "claude-opus-4-6",
        "claude-opus-4-61m": "claude-opus-4-6",  # the [1m] id after sanitize_model_label
        "CLAUDE-OPUS-5-6": "claude-opus-5-6",
    }

    def test_forms_get_their_own_row(self):
        for form, row in self.FORMS.items():
            with self.subTest(form=form):
                self.assertEqual(four_rates(form), four_rates(row))
                self.assertTrue(scan_usage.price_for(form)[1])

    def test_sanitized_labels_keep_their_price(self):
        for form, row in self.FORMS.items():
            label = scan_usage.sanitize_model_label(form)
            with self.subTest(form=form, label=label):
                self.assertEqual(four_rates(label), four_rates(row))


class EstimatedVersionsTest(unittest.TestCase):
    # a Claude version that is not on the page yet -> nearest listed version of its family,
    # ties to the newer one, always marked as an estimate
    CASES = {
        "claude-opus-5-7": "claude-opus-5-6",
        "claude-opus-6": "claude-opus-5-6",
        "claude-sonnet-5-7": "claude-sonnet-5-6",
        "claude-fable-5-3": "claude-fable-5-2",
        "claude-mythos-5-3": "claude-mythos-5-2",
        "claude-haiku-6": "claude-haiku-5-5",
        "claude-3-7-sonnet-20250219": "claude-sonnet-4",
        "claude-3-opus-20240229": "claude-opus-4",
        "claude-sonnet": "claude-sonnet-5-6",  # no version: newest of the family
        "claude-opus-5-5-fast": "claude-opus-5-5",  # fast mode is not priced, so not a list price
    }

    def test_nearest_version_marked_as_estimate(self):
        for model, row in self.CASES.items():
            with self.subTest(model=model):
                self.assertEqual(four_rates(model), four_rates(row))
                self.assertFalse(scan_usage.price_for(model)[1], f"{model} should be an estimate")


class CacheWriteSplitTest(unittest.TestCase):
    def test_split_between_5m_and_1h(self):
        # Opus 5.6: 600k at 5.00 (5m) + 400k at 8.00 (1h) = 3.00 + 3.20
        got = scan_usage.estimate_gtv_usd("claude-opus-5-6", 0, 0, 0, M, 0, cache_write_1h=400_000)
        self.assertAlmostEqual(got, 6.20, places=9)

    def test_1h_larger_than_total_is_capped(self):
        got = scan_usage.estimate_gtv_usd("claude-opus-5-6", 0, 0, 0, M, 0, cache_write_1h=5 * M)
        self.assertAlmostEqual(got, 8.00, places=9)

    def test_no_split_keeps_5m_rate(self):
        self.assertAlmostEqual(scan_usage.estimate_gtv_usd("claude-opus-5-6", 0, 0, 0, M, 0), 5.00, places=9)


class TierTest(unittest.TestCase):
    CASES = {
        "gemini-2.5-pro": "frontier",
        "gemini-3-pro-preview": "frontier",
        "gemini-ultra": "frontier",
        "gemini-2.5-flash": "light",
        "gemini-2.0-flash-lite": "light",
        "gemini-exp-1206": "standard",
        "deepseek-prover-v2": "standard",
        "minimax-m2": "light",
        "gpt-5-mini": "light",
        "o4-mini": "light",
        "o3-pro": "frontier",
        "gpt-5-pro": "frontier",
        "gpt-6": "frontier",
        "claude-haiku-5-5": "light",
        "claude-sonnet-5-6": "standard",
        "claude-opus-5-6": "frontier",
        "claude-fable-5-2": "frontier",
    }

    def test_tiers(self):
        for model, tier in self.CASES.items():
            with self.subTest(model=model):
                self.assertEqual(scan_usage.classify_model_tier(model), tier)


class ClaudeCodeReaderTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="pricing-test-home-"))
        self.assertNotEqual(self.home.resolve(), Path.home().resolve())

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def test_reader_prices_each_response_with_its_cache_split(self):
        now = dt.datetime.now(dt.timezone.utc)
        ts = (now - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        proj = self.home / ".claude" / "projects" / "p1"
        proj.mkdir(parents=True)

        def line(uid, mid, model, usage):
            return json.dumps({
                "type": "assistant", "uuid": uid, "timestamp": ts, "sessionId": "s1",
                "message": {"id": mid, "model": model, "content": [{"type": "text", "text": "x"}], "usage": usage},
            })

        rows = [
            # Opus 5.6: 1,000 in, 2,000 out, 100,000 cache reads, 10,000 writes (4,000 of them 1h)
            line("u1", "m1", "claude-opus-5-6", {
                "input_tokens": 1000, "output_tokens": 2000, "cache_read_input_tokens": 100000,
                "cache_creation_input_tokens": 10000,
                "cache_creation": {"ephemeral_5m_input_tokens": 6000, "ephemeral_1h_input_tokens": 4000},
            }),
            # Opus 4.1 through Bedrock, no split
            line("u2", "m2", "anthropic.claude-opus-4-1-20250805-v1:0", {
                "input_tokens": 1000, "output_tokens": 1000, "cache_read_input_tokens": 0,
                "cache_creation_input_tokens": 0,
            }),
        ]
        (proj / "s1.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")

        st = scan_usage.scan_claude_code(self.home, now, now - dt.timedelta(days=30), now - dt.timedelta(days=90))
        # m1: 1000*4 + 2000*20 + 100000*0.20 + 6000*5 + 4000*8 = 4000 + 40000 + 20000 + 30000 + 32000 = 126000 -> 0.126
        # m2: 1000*15 + 1000*75 = 90000 -> 0.090
        self.assertAlmostEqual(st.gtv_30d_usd, 0.216, places=9)
        self.assertEqual(st.turns_30d, 2)
        self.assertEqual(st.tokens_30d["cache_write"], 10000)


if __name__ == "__main__":
    unittest.main()
