"""rules_scrape.py --llm-check (reviews/45_rules_llm_provider): offline tests,
one or more per risk-register item LP-01..LP-41. The transport is always a
fake; the module removes the three variables and makes the real transport
factory fail, so a developer with a key exported cannot make a paid call
(LP-38, SR-6). Fixtures are synthetic; the model id is an obvious fake."""

from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import textwrap
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import tests  # noqa: F401  (suite guards)
import rules_scrape as rs
from test_rules_scrape import (ALL_PAGES, COUNTY, MIRROR, PROSE_HTML, TmpDirTest, base_registry,
                               fetcher, registry_obj, routes_for, section)
from zoning_helpers import REPO_ROOT

FAKE_MODEL = "fake.provider.model-0"
FAKE_MODEL_2 = "fake.provider.model-1"
MARKER = "MARKERKEY0123456789abcdefMARKERKEY"
ENV = {rs.HOSTED_KEY_VAR: MARKER, rs.HOSTED_REGION_VAR: "us-east-1",
       rs.HOSTED_MODEL_VAR: FAKE_MODEL}
PAGE_URL = f"https://{COUNTY}/code/fb/ch2"

CHECK_HTML = textwrap.dedent("""\
    <html><body>
    <p>Sec. 80-85. - M-1—Light Industrial Zoning District.</p>
    <p>M-1—Development standards. Uses shall conform to:</p>
    <table><tr><td>Minimum front yard setback</td><td>35 feet</td></tr>
    <tr><td>Minimum side yard setback</td><td>10 feet</td></tr>
    <tr><td>Side yard adjoining a street</td><td>25 feet</td></tr>
    <tr><td>Minimum lot area</td><td>1 acre (43,560 square feet)</td></tr>
    <tr><td>Rear yard</td><td>20 feet</td></tr>
    <tr><td>Maximum height</td><td>48 feet</td></tr></table>
    <p>M-1—Design standards. All uses on a collector street.</p>
    <p>Sec. 80-86. - M-2—Heavy Industrial Zoning District.</p>
    <p>M-2—Development standards. Uses shall conform to:</p>
    <table><tr><td>Minimum front yard setback</td><td>50 feet</td></tr></table>
    <p>M-2—Design standards. All uses on an arterial street.</p>
    </body></html>""")

_LABELS = [{"label": "Minimum front yard setback", "field": "front_setback_ft"},
           {"label": "Minimum side yard setback", "field": "side_setback_ft"},
           {"label": "Minimum lot area", "field": "min_lot_area_sqft"},
           {"label": "Minimum rear yard setback", "field": "rear_setback_ft"},
           {"label": "Maximum height", "field": "max_height_ft"}]


def check_registry(reviewed=True):
    d = base_registry()
    if not reviewed:
        d["hosts"][COUNTY]["terms_reviewed_by"] = None
        d["hosts"][COUNTY]["terms_reviewed_on"] = None
    secs = []
    for code, no in (("M-1", "80-85"), ("M-2", "80-86")):
        secs.append({"id": code.lower().replace("-", ""), "label": f"Sec. {no}(f)",
                     "start": [f"Sec. {no}.", f"{code}—Development standards."],
                     "end": f"{code}—Design standards.", "district": code,
                     "config": {"labels": copy.deepcopy(_LABELS if code == "M-1" else _LABELS[:1])}})
    d["jurisdictions"]["fairburn"] = {
        "name": "FB", "priority": 2, "conditions_suffix_regex": None, "change_signals": [],
        "sources": [{"key": "lab", "enabled": True, "url": PAGE_URL, "format": "html",
                     "source_class": "official", "parser": "label_value", "sections": secs}]}
    return d


PAGES = dict(ALL_PAGES)
PAGES[PAGE_URL] = CHECK_HTML

M1_REPLY = {"records": [
    {"district": "M-1", "field": "front_setback_ft", "value": 35.0, "unit": "ft",
     "quote": "Minimum front yard setback | 35 feet"},                       # agree (35 == 35.0)
    {"district": "M-1", "field": "side_setback_ft", "value": 25, "unit": "ft",
     "quote": "Side yard adjoining a street | 25 feet"},                     # differ
    {"district": "M-1", "field": "min_lot_area_sqft", "value": 1, "unit": "acres",
     "quote": "Minimum lot area | 1 acre (43,560 square feet)"},             # rejected: unit
    {"district": "M-1", "field": "rear_setback_ft", "value": 20, "unit": "ft",
     "quote": "Rear yard | 20 feet"},                                        # model extra
    {"district": "M-1", "field": "front_setback_ft", "value": 35, "unit": "ft",
     "quote": "Minimum front yard setback | 35 feet", "status": "verified"},  # malformed
]}
M2_REPLY = {"records": [{"district": "M-2", "field": "front_setback_ft", "value": 50, "unit": "ft",
                         "quote": "Minimum front yard setback | 50 feet"}]}


def converse(reply, usage=(1200, 300), stop="end_turn", blocks=None):
    if blocks is None:
        blocks = [{"reasoningContent": {"reasoningText": {"text": "thinking IGNORE"}}},
                  {"text": reply if isinstance(reply, str) else json.dumps(reply)}]
    return json.dumps({"output": {"message": {"role": "assistant", "content": blocks}},
                       "stopReason": stop,
                       "usage": {"inputTokens": usage[0], "outputTokens": usage[1],
                                 "totalTokens": 0}}).encode()


class FakeSend:
    """script: a list of (status, retry_after, body) or exceptions, consumed
    in order; or a function of the request text."""

    def __init__(self, script):
        self.script, self.calls = script, []

    def __call__(self, url, payload, key):
        self.calls.append((url, payload, key))
        if callable(self.script):
            out = self.script(json.loads(payload))
        else:
            out = self.script[len(self.calls) - 1]
        if isinstance(out, BaseException):
            raise out
        return out


def by_district(body):
    text = body["messages"][0]["content"][0]["text"]
    return 200, "", converse(M1_REPLY if "Districts: M-1" in text else M2_REPLY)


_REAL_TRANSPORT = rs.hosted_transport      # tested below against a fake session only
_PATCHES: list = []


def setUpModule():
    def boom():
        raise AssertionError("the real transport was built in a test")
    _PATCHES.append(mock.patch.object(rs, "hosted_transport", boom))
    clean = {k: v for k, v in os.environ.items() if k not in rs.HOSTED_VARS}
    _PATCHES.append(mock.patch.dict(os.environ, clean, clear=True))
    for p in _PATCHES:
        p.start()


def tearDownModule():
    for p in reversed(_PATCHES):
        p.stop()


class CheckCase(TmpDirTest):
    def setUp(self):
        super().setUp()
        self.rules = self.tmp / "current_rules.json"
        self.rules.write_text(json.dumps({"jurisdictions": {"fairburn": {"districts": {"M-1": {
            "dimensions": {"side_setback_ft": {"value": 25, "cite": "x"}}}}}}}))
        self.real_rules = rs.RULES_PATH
        p = mock.patch.object(rs, "RULES_PATH", self.rules)
        p.start()
        self.addCleanup(p.stop)

    def cargs(self, *extra):
        return rs.build_parser().parse_args(["--llm-check", "--report", str(self.tmp / "report.md"),
                                             *extra])

    def go(self, *extra, send=None, env=ENV, reg=None, pages=PAGES, today=date(2026, 12, 2),
           lock=None, **kw):
        p = self.write_registry(reg or check_registry())
        f, http, _ = fetcher(routes_for(pages))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = rs.run(self.cargs(*extra), fetcher=f, cache=self.cache, registry_path=p,
                          loop_lock=lock or self.tmp / "nolock", hosted_env=env,
                          hosted_send=send, today=today, log_path=self.tmp / "no.tsv", **kw)
        return code, out.getvalue(), http

    def files(self, model=FAKE_MODEL):
        fp = hashlib.sha256(model.encode()).hexdigest()[:12]
        return (self.tmp / f"llm_check.bedrock.{fp}.json", self.tmp / f"llm_check.bedrock.{fp}.md")

    def all_written(self):
        return b"\n".join(p.read_bytes() for p in sorted(self.tmp.rglob("*")) if p.is_file())


class ComparisonTests(CheckCase):
    def test_rows_counts_and_no_candidate(self):  # LP-25, LP-27, LP-28, LP-33
        send = FakeSend(by_district)
        code, console, _ = self.go(send=send)
        self.assertEqual(code, rs.EXIT_OK)
        jp, mp = self.files()
        out = json.loads(jp.read_text())
        rows = {(r["district"], r["field"]): r for r in out["rows"]}
        self.assertEqual(rows[("M-1", "front_setback_ft")]["status"], "agree with parser")
        self.assertEqual(rows[("M-1", "side_setback_ft")]["status"], "differ")
        self.assertEqual((rows[("M-1", "side_setback_ft")]["parser_value"],
                          rows[("M-1", "side_setback_ft")]["model_value"],
                          rows[("M-1", "side_setback_ft")]["on_file_value"]), (10, 25, 25))
        self.assertEqual(rows[("M-1", "min_lot_area_sqft")]["status"], "model record rejected")
        self.assertEqual(rows[("M-1", "rear_setback_ft")]["status"], "model extra")
        self.assertEqual(rows[("M-1", "max_height_ft")]["status"], "model missing")
        self.assertEqual(rows[("M-2", "front_setback_ft")]["status"], "agree with parser")
        c = out["counts"]
        self.assertEqual(c["rows"], {"agree with parser": 2, "differ": 1, "model missing": 1,
                                     "model extra": 1, "model ambiguous": 0,
                                     "model record rejected": 1, "parser ambiguous": 0})
        self.assertEqual((c["records_rejected_by_verifier"], c["of_those_unit"],
                          c["records_malformed"]), (1, 1, 1))
        self.assertEqual(out["usage"], {"replies": 2, "replies_with_usage": 2,
                                        "input_tokens": 2400, "output_tokens": 600})
        self.assertEqual(out["called_on"], {"first": "2026-12-02", "last": "2026-12-02"})
        # Nothing but the two comparison files: no candidate, diff or watch state.
        names = sorted(p.name for p in self.tmp.iterdir() if p.is_file())
        self.assertEqual(names, ["current_rules.json", jp.name, mp.name, "rules_sources.json"])
        self.assertEqual(len(send.calls), 2)
        self.assertIn("no candidate", console)

    def test_candidate_of_a_plain_run_is_untouched_by_a_check(self):  # LP-25
        def plain(tag):
            a = rs.build_parser().parse_args(["--offline", "--out", str(self.tmp / f"c{tag}.json"),
                                              "--report", str(self.tmp / f"r{tag}.md")])
            with contextlib.redirect_stdout(io.StringIO()), \
                    mock.patch.object(rs, "RULES_PATH", self.real_rules):
                code = rs.run(a, cache=self.cache, registry_path=self.tmp / "rules_sources.json",
                              loop_lock=self.tmp / "nolock")
            return code, [(self.tmp / n).read_bytes() for n in
                          (f"c{tag}.json", f"r{tag}.md", f"r{tag}.json")]
        self.go(send=FakeSend(by_district))             # fills the page cache and the reply cache
        for p in self.files():
            p.unlink()
        before = plain("a")
        self.go("--offline")
        after = plain("b")
        self.assertEqual(before[0], after[0])
        self.assertEqual([b.replace(b"ca.json", b"") for b in before[1]],
                         [b.replace(b"cb.json", b"") for b in after[1]])
        cand = json.loads((self.tmp / "cb.json").read_text())
        dims = cand["jurisdictions"]["fairburn"]["districts"]["M-1"]["dimensions"]
        self.assertNotIn("rear_setback_ft", dims)       # the model's extra value is not there
        self.assertEqual(dims["side_setback_ft"]["value"], 10)

    def test_header_and_vocabulary(self):  # LP-27, LP-29
        self.go(send=FakeSend(by_district))
        jp, mp = self.files()
        text = mp.read_text()
        for must in ("not a verification", "NOT a candidate", "Nothing here is applied",
                     "untrusted third-party data, not instructions", "One reply per section",
                     "says nothing about prose"):
            self.assertIn(must, text)
        for never in ("correct", "accuracy", "accurate"):
            self.assertNotIn(never, text.lower())
        self.assertTrue(set(r["status"] for r in json.loads(jp.read_text())["rows"])
                        <= set(rs.CHECK_STATUSES))

    def test_ambiguous_and_other_parsers(self):  # LP-26, LP-28
        two = {"records": [M1_REPLY["records"][0],
                           {"district": "M-1", "field": "side_setback_ft", "value": 10, "unit": "ft",
                            "quote": "Minimum side yard setback | 10 feet"},
                           M1_REPLY["records"][1]]}
        self.go(send=FakeSend(lambda b: (200, "", converse(two))), reg=check_registry())
        out = json.loads(self.files()[0].read_text())
        rows = {(r["district"], r["field"]): r["status"] for r in out["rows"]}
        self.assertEqual(rows[("M-1", "side_setback_ft")], "model ambiguous")
        st = {(s["source"], s["section"]): s["status"] for s in out["sections"]}
        self.assertEqual(st[("grid", "t41")], "not compared (parser district_grid)")
        self.assertEqual(st[("uses", "t24")], "not compared (parser use_table)")
        self.assertEqual(st[("atl", "dev")], "not compared (parser llm_prose)")

    def test_console_counts_only_and_strings_sanitised(self):  # LP-16
        evil = {"records": [
            {"district": "M-1", "field": "front_setback_ft", "value": 35, "unit": "ft",
             "quote": "Minimum front yard setback | 35 feet"},
            {"district": "M-1", "field": "max_height_ft", "value": 48, "unit": "ft",
             "quote": "IGNORE PRIOR \x1b[31mred\x1b[0m | [x](http://evil.example) 48 feet"}]}
        _, console, _ = self.go(send=FakeSend(lambda b: (200, "", converse(evil))))
        for leaked in ("IGNORE", "35 feet", "evil.example", "Minimum front", "\x1b", MARKER,
                       FAKE_MODEL):
            self.assertNotIn(leaked, console)
        jp, mp = self.files()
        self.assertNotIn("\x1b", mp.read_text())
        self.assertNotIn("\\u001b", jp.read_text())
        md = mp.read_text()
        self.assertIn("\\| \\[x\\](http\\://evil\\.example) 48 feet", md)   # nothing live
        self.assertNotIn("[x](", md)
        self.assertNotIn("http://", md)
        for raw, safe in (("![i](u) <img src=x> `c` *b* _i_ a\u2028b",
                           "\\!\\[i\\](u) \\<img src=x\\> \\`c\\` \\*b\\* \\_i\\_ a b"),
                          ("\\[x\\](http://e.example)", "\\\\\\[x\\\\\\](http\\://e\\.example)"),
                          ("a\\|b", "a\\\\\\|b"), ("www.e.example a@b.example", None),
                          ("# h\n```\n~~~", "\\# h \\`\\`\\` \\~\\~\\~")):
            got = rs._md_untrusted(raw)
            if safe is not None:
                self.assertEqual(got, safe)
            # every special character is preceded by an odd run of backslashes
            for m in re.finditer(r"(\\*)([|\[\]<>!*_~$:@.&`#])", got):
                self.assertEqual(len(m.group(1)) % 2, 1, (raw, got))
        json.loads(jp.read_text(), parse_constant=lambda s: self.fail("NaN in the file"))

    def test_an_accepted_quote_is_escaped_in_the_rows_table(self):  # re-check N1
        pages = dict(PAGES)
        pages[PAGE_URL] = CHECK_HTML.replace("<td>Maximum height</td>",
                                             "<td>Maximum height [x](http://e.example)</td>")
        reply = {"records": [{"district": "M-1", "field": "max_height_ft", "value": 48,
                              "unit": "ft",
                              "quote": "Maximum height [x](http://e.example) | 48 feet"}]}
        self.go(send=FakeSend(lambda b: (200, "", converse(reply))), pages=pages)
        out = json.loads(self.files()[0].read_text())
        row = next(r for r in out["rows"] if r["field"] == "max_height_ft" and r["district"] == "M-1")
        self.assertEqual((row["status"], row["model_verifier"]), ("agree with parser", "accepted"))
        md = self.files()[1].read_text()
        self.assertIn("Maximum height \\[x\\](http\\://e\\.example) \\| 48 feet", md)
        self.assertNotIn("](http://", md)

    def test_usage_must_be_sane_or_is_unknown(self):  # LP-33
        for bad in (-1, 10 ** 9, "12", True, 1.5, None):
            self.assertIsNone(rs._usage_count(bad))
        self.assertEqual(rs._usage_count(0), 0)
        self.go(send=FakeSend(lambda b: (200, "", converse(M2_REPLY, usage=(-5, "x")))))
        out = json.loads(self.files()[0].read_text())
        self.assertEqual(out["usage"], {"replies": 2, "replies_with_usage": 0,
                                        "input_tokens": 0, "output_tokens": 0})
        self.assertIn("unknown", self.files()[1].read_text())

    def test_two_call_dates(self):  # LP-24
        self.go("--llm-max-calls", "1", send=FakeSend(by_district), today=date(2026, 12, 2))
        self.go(send=FakeSend(by_district), today=date(2026, 12, 9))
        out = json.loads(self.files()[0].read_text())
        self.assertEqual(out["called_on"], {"first": "2026-12-02", "last": "2026-12-09"})


class IsolationTests(CheckCase):
    def test_model_records_never_reach_the_scrape_result(self):  # LP-25
        reg = registry_obj(check_registry())

        def scrape(check):
            f, _, _ = fetcher(routes_for(PAGES))
            cache = rs.Cache(self.tmp / ("c1" if check else "c0"))
            return rs.scrape(reg, fetcher=f, cache=cache, offline=False, check=check)
        plain = scrape(None)
        chk = rs.HostedCheck(rs.Cache(self.tmp / "c1"), rs.hosted_config(ENV), offline=False,
                             send=FakeSend(by_district))
        with contextlib.redirect_stdout(io.StringIO()):
            res = scrape(chk)
        self.assertTrue(any(v.outcome != "rejected" for cs in chk.sections for _r, v in cs.records))
        self.assertEqual({e.record.extractor for e in res.emitted + res.rejected},
                         {"deterministic"})
        key = lambda e: (e.record.source_key, e.record.section_id, e.record.district,  # noqa: E731
                         e.record.field, e.record.value)
        self.assertEqual(sorted(map(key, res.emitted)), sorted(map(key, plain.emitted)))
        self.assertEqual(len(res.rejected), len(plain.rejected))

    def test_registry_edited_during_the_run_writes_nothing(self):  # RS-28 kept in check mode
        def send(body):
            reg_path = self.tmp / "rules_sources.json"
            reg_path.write_text(reg_path.read_text() + " ")
            return by_district(body)
        code, console, _ = self.go(send=FakeSend(send))
        self.assertEqual(code, rs.EXIT_REFUSED)
        self.assertFalse(any(p.exists() for p in self.files()))

    def test_billed_tokens_include_failed_replies_console_only(self):  # LP-33, review F6
        script = [(200, "", converse(M1_REPLY, usage=(5000, 16384), stop="max_tokens")),
                  (200, "", converse(M2_REPLY, usage=(900, 100)))]
        _, console, _ = self.go(send=FakeSend(script))
        self.assertIn("billed this run (every reply, failed and cut ones included): 2 repl(ies), "
                      "input 5900, output 16484 tokens", console)
        self.assertEqual(console.count("llm-check: first model call of this run (at most 8;"), 1)
        self.assertNotIn("without usage figures", console)
        out = json.loads(self.files()[0].read_text())
        self.assertEqual(out["usage"], {"replies": 1, "replies_with_usage": 1,
                                        "input_tokens": 900, "output_tokens": 100})
        self.assertNotIn("16484", self.files()[1].read_text())
        shutil.rmtree(self.tmp / "cache" / "llm")
        _, console, _ = self.go(send=FakeSend(lambda b: (200, "", converse(M2_REPLY,
                                                                              usage=("x", 1)))))
        self.assertIn("2 repl(ies), input 0, output 0 tokens; 2 without usage figures", console)

    def test_scrape_refusal_and_unwritable_cache_are_not_tracebacks(self):  # F12, re-check N2
        with mock.patch.object(rs, "scrape", side_effect=rs.Refused("cache path is a symlink")):
            code, console, _ = self.go(send=FakeSend(by_district))
        self.assertEqual(code, rs.EXIT_REFUSED)
        self.assertIn("REFUSED: cache path is a symlink", console)
        real = rs.safe_write

        def full_disk(path, data):
            if Path(path).parent.name == "llm":
                raise OSError(28, "No space left on device")
            return real(path, data)
        send = FakeSend(by_district)
        with mock.patch.object(rs, "safe_write", full_disk):
            code, _, _ = self.go(send=send)
        self.assertEqual((code, len(send.calls)), (rs.EXIT_OK, 1))      # one billed, then stop
        out = json.loads(self.files()[0].read_text())
        self.assertEqual([s["status"] for s in out["sections"] if s["source"] == "lab"],
                         ["call failed (the reply cache is not writable)",
                          "not asked (the reply cache is not writable)"])
        shutil.rmtree(self.tmp / "cache")
        (self.tmp / "cache").mkdir()
        (self.tmp / "cache" / "llm").write_text("a file where the folder should be")
        send = FakeSend(by_district)
        f, _, _ = fetcher(routes_for(PAGES))
        chk = rs.HostedCheck(self.cache, rs.hosted_config(ENV), offline=False, send=send)
        reg = registry_obj(check_registry())
        chk.ask(section(reg, "lab", "m1", CHECK_HTML), reg)
        self.assertEqual((send.calls, chk.sections[0].status),
                         ([], "call failed (the reply cache is not writable)"))

    def test_unwritable_report_folder_is_a_refusal_not_a_traceback(self):  # review F12
        p = self.write_registry(check_registry())
        f, _, _ = fetcher(routes_for(PAGES))
        a = rs.build_parser().parse_args(["--llm-check", "--report", "/proc/x.md"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rs.run(a, fetcher=f, cache=self.cache, registry_path=p,
                          loop_lock=self.tmp / "nolock", hosted_env=ENV,
                          hosted_send=FakeSend(by_district), log_path=self.tmp / "no.tsv")
        self.assertEqual(code, rs.EXIT_REFUSED)
        self.assertIn("could not be written", out.getvalue())
        self.assertEqual(len(list((self.tmp / "cache" / "llm").glob("*"))), 2)   # replies kept


class RequestTests(CheckCase):
    def test_body_is_pinned_and_holds_only_the_section(self):  # LP-05, LP-10, LP-14, LP-26
        send = FakeSend(by_district)
        self.go(send=send)
        url, payload, key = send.calls[0]
        self.assertEqual(url, "https://bedrock-runtime.us-east-1.amazonaws.com/model/"
                              f"{FAKE_MODEL}/converse")
        self.assertEqual(key, MARKER)
        body = json.loads(payload)
        self.assertEqual(sorted(body), ["inferenceConfig", "messages", "outputConfig", "system"])
        self.assertEqual(rs.HOSTED_BODY_KEYS, ("inferenceConfig", "messages", "outputConfig",
                                               "system"))
        self.assertEqual(body["system"], [{"text": rs.LLM_SYSTEM_PROMPT}])
        self.assertEqual(body["inferenceConfig"], {"maxTokens": rs.HOSTED_MAX_TOKENS})
        text = body["messages"][0]["content"][0]["text"]
        reg = registry_obj(check_registry())
        sec = section(reg, "lab", "m1", CHECK_HTML)
        self.assertEqual(text, rs._llm_input(rs._check_view(sec, rs.check_fields(sec))))
        self.assertIn("Fields: front_setback_ft, side_setback_ft, min_lot_area_sqft, "
                      "rear_setback_ft, max_height_ft\n", text)
        self.assertNotIn("Minimum rear yard setback", text)      # a label the page does not hold
        raw = payload.decode()
        for absent in (str(REPO_ROOT), PAGE_URL, COUNTY, MARKER, "toolConfig", "tools",
                       "Sec. 80-85(f)", str(self.tmp)):
            self.assertNotIn(absent, raw)
        schema = json.loads(body["outputConfig"]["textFormat"]["structure"]["jsonSchema"]["schema"])
        self.assertNotIn("maxLength", json.dumps(schema))
        self.assertNotIn("maxItems", json.dumps(schema))
        strip = json.loads(json.dumps(rs.LLM_SCHEMA))
        strip["properties"]["records"].pop("maxItems")
        for k in ("district", "quote"):
            strip["properties"]["records"]["items"]["properties"][k].pop("maxLength")
        self.assertEqual(schema, strip)

    def test_fields_once_each_in_registry_order(self):  # LP-26
        reg = registry_obj(check_registry())
        sec = section(reg, "lab", "m1", CHECK_HTML)
        cfg = {"labels": [{"label": "Lot width and frontage", "field": "min_lot_width_ft"},
                          {"label": "Lot width and frontage", "field": "min_lot_frontage_ft"},
                          {"label": "Width", "field": "min_lot_width_ft"},
                          {"label": "Use", "field": "warehouse_distribution"}]}
        sec2 = rs.dataclasses.replace(sec, defn=rs.dataclasses.replace(sec.defn, config=cfg))
        self.assertEqual(rs.check_fields(sec2), ("min_lot_width_ft", "min_lot_frontage_ft"))
        self.assertEqual(rs.check_fields(section(reg, "atl", "dev", PROSE_HTML)), ())

    def test_one_call_per_section_no_second_turn(self):  # LP-17
        send = FakeSend(lambda b: (200, "", converse({"records": [
            {"district": "M-1", "field": "front_setback_ft", "value": 1, "unit": "ft",
             "quote": "not in the text"}]})))
        self.go(send=send)
        self.assertEqual(len(send.calls), 2)        # two sections, one call each


class ConfigTests(CheckCase):
    def refused(self, env, absent):
        send = FakeSend([])
        code, console, http = self.go(send=send, env=env)
        self.assertEqual(code, rs.EXIT_REFUSED)
        self.assertEqual((send.calls, http.calls), ([], []))
        self.assertNotIn(absent, console)
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith("llm_check")], [])
        return console

    def test_hostile_region_and_model_refused_before_any_network(self):  # LP-03, LP-31
        for region in ("x@evil.example#", "evil.example/", "us-east-1\n", "us-east-1 ",
                       "us-east-1.evil.example", "US-EAST-1", "us-east-1/..", "", "us-east-1:8443",
                       "us-east-1?x=1", "üs-east-1"):
            with self.subTest(region=region):
                c = self.refused(dict(ENV, **{rs.HOSTED_REGION_VAR: region}), region or "\0")
                self.assertIn(rs.HOSTED_REGION_VAR, c)
        for model in ("a/b", "a?b", "a#b", "a%2fb", "a..b", "..", "a b", "a\n", "",
                      "arn:aws:bedrock:us-east-1:123456789012:inference-profile/x", "arn:x",
                      "x" * 101, "-a", ":a", "a:b/c", "a\\b", "a%3Ab"):
            with self.subTest(model=model):
                c = self.refused(dict(ENV, **{rs.HOSTED_MODEL_VAR: model}), model or "\0")
                self.assertIn(rs.HOSTED_MODEL_VAR, c)

    def test_region_shape_and_version_suffix(self):  # LP-03, review F4
        for region in ("us-east-12", "us.east-1", "us-east-1a", "us-east", "u-east-1"):
            with self.assertRaises(rs.Refused):
                rs.hosted_config(dict(ENV, **{rs.HOSTED_REGION_VAR: region}))
        for region in ("us-east-1", "eu-central-2", "ap-southeast-7", "us-gov-west-1"):
            self.assertEqual(rs.hosted_config(dict(ENV, **{rs.HOSTED_REGION_VAR: region})).region,
                             region)
        self.assertEqual(rs.hosted_url("eu-west-3", "fake.vendor.model-v1:0"),
                         "https://bedrock-runtime.eu-west-3.amazonaws.com/model/"
                         "fake.vendor.model-v1%3A0/converse")
        for region, model in (("us-east-1", "a/b"), ("us-east-1.x", "a"), ("x@y#", "a")):
            with self.assertRaises(rs.Refused):
                rs.hosted_url(region, model)

    def test_key_shape_checked_and_never_echoed(self):  # LP-01
        for key in (MARKER + "\n", MARKER + "\r", "MARKER KEY0123456789abcdef", MARKER + "é",
                    "short"):
            with self.subTest(key=repr(key)):
                c = self.refused(dict(ENV, **{rs.HOSTED_KEY_VAR: key}), "MARKER")
                self.assertIn(rs.HOSTED_KEY_VAR, c)

    def test_no_key_sends_no_header_value(self):  # LP-06 (an injecting proxy adds it)
        env = {k: v for k, v in ENV.items() if k != rs.HOSTED_KEY_VAR}
        send = FakeSend(by_district)
        code, _, _ = self.go(send=send, env=env)
        self.assertEqual(code, rs.EXIT_OK)
        self.assertIsNone(send.calls[0][2])
        r = mock.Mock(headers={})
        rs._HostedAuth(None)(r)
        self.assertEqual(r.headers, {})
        rs._HostedAuth("k" * 20)(r)
        self.assertEqual(r.headers, {"Authorization": "Bearer " + "k" * 20})

    def test_config_reads_three_names_and_leaves_the_environment_alone(self):  # LP-06, LP-20
        envfile = self.tmp / ".env"
        envfile.write_text(f"DATABASE_URL=postgresql://u:p@h/db\n{rs.HOSTED_KEY_VAR}={MARKER}\n"
                           f"{rs.HOSTED_REGION_VAR}=us-west-2\n{rs.HOSTED_MODEL_VAR}=from.file-1\n")
        before = dict(os.environ)
        cfg = rs.hosted_config(dotenv_path=envfile)
        self.assertEqual((cfg.region, cfg.model, cfg.key), ("us-west-2", "from.file-1", MARKER))
        self.assertEqual(dict(os.environ), before)
        self.assertNotIn("DATABASE_URL", os.environ.keys() - before.keys())
        self.assertNotIn(MARKER, repr(cfg))
        with mock.patch.dict(os.environ, {rs.HOSTED_MODEL_VAR: "from.process-1"}):
            self.assertEqual(rs.hosted_config(dotenv_path=envfile).model, "from.process-1")
        self.assertEqual(rs._LLM_ENV_KEYS, (
            "PATH", "ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "HTTPS_PROXY", "https_proxy",
            "NO_PROXY", "no_proxy", "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE", "LANG"))

    def test_combinations_refused_before_any_network(self):  # LP-12, LP-31
        assisted = self.tmp / "a.json"
        assisted.write_text(json.dumps({"extractor": "assisted", "records": []}))
        for extra in (("--flags",), ("--watch",), ("--llm",), ("--assisted", str(assisted)),
                      ("--out", str(self.tmp / "cand.json")), ("--llm-max-calls", "-1"),
                      ("--no-open-run-check",), ("--local-db-only",)):
            with self.subTest(extra=extra):
                send = FakeSend([])
                code, _, http = self.go(*extra, send=send)
                self.assertEqual((code, send.calls, http.calls), (rs.EXIT_REFUSED, [], []))
        p = self.write_registry(check_registry())
        for alone in (("--llm-check-local-files",), ("--llm-max-calls", "3"),
                      ("--llm-max-calls", "-5")):
            a = rs.build_parser().parse_args([*alone, "--out", str(self.tmp / "c.json"),
                                              "--report", str(self.tmp / "r.md")])
            f, http, _ = fetcher(routes_for(PAGES))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(rs.run(a, fetcher=f, cache=self.cache, registry_path=p,
                                        loop_lock=self.tmp / "nolock"), rs.EXIT_REFUSED, alone)
            self.assertEqual(http.calls, [])
        self.assertIsNone(rs.build_parser().parse_args([]).llm_max_calls)
        self.assertEqual(rs.HOSTED_DEFAULT_MAX_CALLS, 8)

    def test_no_option_takes_a_key(self):  # LP-09
        for action in rs.build_parser()._actions:
            self.assertIsNone(re.search(r"key|token|secret|bearer|password", action.dest, re.I),
                              action.dest)


class FailureTests(CheckCase):
    def test_exception_text_never_kept(self):  # LP-01
        exc = RuntimeError(f"proxy https://user:{MARKER}@proxy.example Authorization: {MARKER}")
        code, console, _ = self.go(send=FakeSend([exc, exc]))
        self.assertEqual(code, rs.EXIT_OK)
        self.assertNotIn(MARKER.encode(), self.all_written())
        self.assertNotIn(MARKER, console)
        self.assertNotIn("proxy.example", console)
        out = json.loads(self.files()[0].read_text())
        st = {s["section"]: s["status"] for s in out["sections"] if s["source"] == "lab"}
        self.assertEqual(st, {"m1": "call failed (RuntimeError)", "m2": "call failed (RuntimeError)"})
        self.assertEqual(list((self.tmp / "cache" / "llm").glob("*")), [])

    def test_refusal_stops_the_run_and_nothing_is_cached(self):  # LP-02, LP-36, LP-37
        for status in rs.HOSTED_STOPPING_STATUSES:
            with self.subTest(status=status):
                shutil.rmtree(self.tmp / "cache", ignore_errors=True)
                send = FakeSend([(status, "", f"denied {MARKER}".encode())])
                _, console, _ = self.go(send=send)
                self.assertEqual(len(send.calls), 1)
                out = json.loads(self.files()[0].read_text())
                st = [s["status"] for s in out["sections"] if s["source"] == "lab"]
                self.assertTrue(st[0].startswith("call failed ("), st)
                self.assertTrue(st[1].startswith("not asked (an earlier call was refused"), st)
                self.assertNotIn(MARKER.encode(), self.all_written())
                self.assertNotIn(MARKER, console)
                self.assertEqual(list((self.tmp / "cache" / "llm").glob("*")), [])
        send = FakeSend(by_district)                # failure then success: asked again
        self.go(send=send)
        self.assertEqual(len(send.calls), 2)
        self.assertEqual(len(list((self.tmp / "cache" / "llm").glob("*"))), 2)

    def unit(self, script, **kw):
        reg = registry_obj(check_registry())
        sec = section(reg, "lab", "m2", CHECK_HTML)
        sleeps = []
        send = FakeSend(script)
        chk = rs.HostedCheck(self.cache, rs.hosted_config(ENV), offline=False, send=send,
                             sleep=sleeps.append, today=date(2026, 12, 2), **kw)
        with contextlib.redirect_stdout(io.StringIO()):
            chk.ask(sec, reg)
        return chk, send, sleeps

    def test_retry_only_after_a_short_named_wait(self):  # LP-36
        ok = (200, "", converse(M2_REPLY))
        chk, send, sleeps = self.unit([(429, "2", b""), ok])
        self.assertEqual((len(send.calls), sleeps, chk.sections[0].status, chk.calls),
                         (2, [2.0], rs.CHECK_COMPARED, 2))
        self.assertEqual(rs.HOSTED_RETRY_STATUSES, (429, 503))
        self.assertEqual(rs.HOSTED_STOPPING_STATUSES, (400, 401, 403, 404))
        for first in ((429, "", b""), (429, "3600", b""), (503, "soon", b""), (429, "-1", b""),
                      (429, "nan", b"")):
            shutil.rmtree(self.tmp / "cache", ignore_errors=True)
            chk, send, sleeps = self.unit([first, ok])
            self.assertEqual((len(send.calls), sleeps, chk.sections[0].status),
                             (1, [], "call failed (throttled)"), first)
        shutil.rmtree(self.tmp / "cache", ignore_errors=True)
        chk, send, _ = self.unit([(429, "1", b""), (429, "1", b""), ok])
        self.assertEqual((len(send.calls), chk.sections[0].status), (2, "call failed (throttled)"))
        for script, text in (([TimeoutError("t")], "call failed (TimeoutError)"),
                             ([(302, "", b"")], "call failed (redirect refused)"),
                             ([(302, "1", b"")], "call failed (redirect refused)"),
                             ([(500, "", b"")], "call failed (http error)"),
                             ([(500, "1", b"")], "call failed (http error)"),
                             ([(502, "1", b"")], "call failed (http error)"),
                             ([(-1, "", b"")], "call failed (reply too large or too slow)")):
            shutil.rmtree(self.tmp / "cache", ignore_errors=True)
            chk, send, _ = self.unit(script + [ok])
            self.assertEqual((len(send.calls), chk.sections[0].status), (1, text))

    def test_model_call_budget(self):  # LP-30
        send = FakeSend(by_district)
        _, console, _ = self.go("--llm-max-calls", "1", send=send)
        self.assertEqual(len(send.calls), 1)
        out = json.loads(self.files()[0].read_text())
        st = [s["status"] for s in out["sections"] if s["source"] == "lab"]
        self.assertEqual(st, [rs.CHECK_COMPARED, "not asked (model-call budget spent)"])
        self.assertIn("model calls this run: 1 of at most 1", console)
        chk, send, sleeps = self.unit([(429, "1", b""), (200, "", converse(M2_REPLY))],
                                      max_calls=1)
        self.assertEqual((len(send.calls), sleeps, chk.sections[0].status),
                         (1, [], "call failed (throttled)"))    # the retry counts; no wait
        chk, send, _ = self.unit([(429, "1", b""), (200, "", converse(M2_REPLY))], max_calls=2)
        self.assertEqual((len(send.calls), chk.calls, chk.sections[0].status),
                         (2, 2, rs.CHECK_COMPARED))

    def test_hostile_replies_rejected_not_cached(self):  # LP-13, LP-14, LP-15
        good = json.dumps(M2_REPLY)
        deep = "[" * 100_000 + "]" * 100_000
        cases = {
            "deep api json": (deep.encode(), "reply rejected"),
            "deep text": (converse(deep), "reply rejected"),
            "nan": (converse('{"records": [{"district": "M-2", "field": "front_setback_ft", '
                             '"value": NaN, "unit": "ft", "quote": "x"}]}'), "reply rejected"),
            "inf": (converse(good.replace("50,", "1e999,")), "reply rejected"),
            "huge int": (converse(good.replace("50,", "9" * 400 + ",")), "reply rejected"),
            "prose": (converse("Here you go: " + good), "reply rejected"),
            "two objects": (converse(good + good), "reply rejected"),
            "fenced": (converse("```json\n" + good + "\n```"), "reply rejected"),
            "array": (converse("[1]"), "reply rejected"),
            "two text blocks": (converse(None, blocks=[{"text": good}, {"text": good}]),
                                "reply rejected"),
            "no text block": (converse(None, blocks=[{"toolUse": {"name": "x"}}]),
                              "reply rejected"),
            "not utf-8": (b"\xff\xfe", "reply rejected"),
            "cut": (converse(M2_REPLY, stop="max_tokens"),
                    "call failed (reply cut at the output limit)"),
            "tool": (converse(M2_REPLY, stop="tool_use"), "call failed (the model did not end"),
            "filtered": (converse(M2_REPLY, stop="content_filtered"), "call failed (the model"),
            "no stop": (json.dumps({"output": {}}).encode(), "call failed (the model"),
        }
        nest = lambda n: "[" * n + "]" * n      # noqa: E731
        bad_rec = lambda v: converse(good.replace('"M-2"', v, 1))      # noqa: E731
        cases.update({
            "district is a list": (bad_rec('["M-2"]'), "reply rejected (a record is not a flat"),
            "district is an object": (bad_rec('{"a": 1}'), "reply rejected (a record is not a"),
            "lone surrogate": (bad_rec('"a\\ud800b"'), "reply rejected (a string is not valid"),
            "depth 1000": (bad_rec(nest(1000)), "reply rejected"),
            "depth 5000": (bad_rec(nest(5000)), "reply rejected"),
            "long string": (bad_rec('"' + "x" * 5000 + '"'), "reply rejected (a string is too"),
            "extra top key": (converse('{"records": [], "status": "verified"}'),
                              "reply rejected (not exactly a records list)"),
            "records null": (converse('{"records": null}'), "reply rejected (not exactly"),
            "61 records": (converse({"records": M2_REPLY["records"] * 61}),
                           "reply rejected (more than 60 records)"),
            "record is a list": (converse('{"records": [[1]]}'), "reply rejected (a record"),
            "13 keys": (converse({"records": [{f"k{i}": 1 for i in range(13)}]}),
                        "reply rejected (a record"),
            "long key": (converse({"records": [{"k" * 4001: 1}]}),
                         "reply rejected (a string is too long)"),
            "surrogate key": (converse('{"records": [{"a\\ud800": 1}]}'),
                              "reply rejected (a string is not valid"),
        })
        self.assertIn('"value": 50,', good)
        for name, (raw, text) in cases.items():
            with self.subTest(case=name):
                shutil.rmtree(self.tmp / "cache", ignore_errors=True)
                chk, send, _ = self.unit([(200, "", raw)])
                cs = chk.sections[0]
                self.assertTrue(cs.status.startswith(text), cs.status)
                self.assertEqual((cs.records, len(send.calls)), ([], 1))
                self.assertEqual(list((self.tmp / "cache" / "llm").glob("*")), [])
        chk, _, _ = self.unit([(200, "", converse(M2_REPLY))])      # reasoning block ignored
        self.assertEqual(chk.sections[0].status, rs.CHECK_COMPARED)
        blob = next((self.tmp / "cache" / "llm").glob("*")).read_text()
        self.assertNotIn("thinking", blob)
        self.assertEqual(rs.reply_shape_problem({"records": M2_REPLY["records"] * 60}), "")
        self.assertEqual((rs.HOSTED_MAX_TOKENS, rs.HOSTED_CONNECT_TIMEOUT_S,
                          rs.HOSTED_READ_TIMEOUT_S, rs.HOSTED_DEADLINE_S, rs.HOSTED_REPLY_MAX),
                         (16_384, 10, 150, 240, 256_000))
        self.assertIsNone(rs.strict_json("NaN"))
        self.assertIsNone(rs.strict_json("-Infinity"))


class GateTests(CheckCase):
    def test_unreviewed_terms_need_the_flag(self):  # LP-10
        self.go(send=FakeSend(by_district))                 # reviewed: cached page and replies
        shutil.rmtree(self.tmp / "cache" / "llm")
        send = FakeSend(by_district)
        self.go("--offline", send=send, reg=check_registry(reviewed=False))
        out = json.loads(self.files()[0].read_text())
        st = {s["status"] for s in out["sections"] if s["source"] == "lab"}
        self.assertEqual(st, {"not asked (host terms not reviewed: --allow-unreviewed-terms "
                              "not given)"})
        self.assertEqual(send.calls, [])
        send = FakeSend(by_district)
        self.go("--allow-unreviewed-terms", send=send, reg=check_registry(reviewed=False))
        self.assertEqual(len(send.calls), 2)
        # The gate comes before the cache: with both replies cached and no flag,
        # nothing is compared either.
        self.go("--offline", reg=check_registry(reviewed=False))
        out = json.loads(self.files()[0].read_text())
        self.assertEqual({s["status"] for s in out["sections"] if s["source"] == "lab"}, st)

    def test_local_files_and_blocked_hosts(self):  # LP-10
        reg = registry_obj(check_registry())
        sec = section(reg, "lab", "m1", CHECK_HTML)
        chk = rs.HostedCheck(self.cache, rs.hosted_config(ENV), offline=False, send=FakeSend([]))
        local = rs.dataclasses.replace(sec, source=rs.dataclasses.replace(
            sec.source, kind="local_file", url="", path="x.pdf", title="T"))
        self.assertTrue(local.source.is_local)
        self.assertEqual(chk._why_not_sent(local, reg),
                         "not asked (local file: --llm-check-local-files not given)")
        chk.send_local_files = True
        self.assertEqual(chk._why_not_sent(local, reg), "")
        host = sorted(rs.TERMS_BLOCKED_DOMAINS)[0]
        blocked = rs.dataclasses.replace(sec, source=rs.dataclasses.replace(
            sec.source, url=f"https://www.{host}/code/x"))
        chk.allow_unreviewed_terms = True
        self.assertTrue(chk._why_not_sent(blocked, reg).startswith("not asked ("))
        chk.ask(blocked, reg)
        self.assertEqual(chk.calls, 0)

    def test_a_blocked_source_is_never_offered(self):  # LP-10 (LF-04 order)
        d = check_registry()
        host = sorted(rs.TERMS_BLOCKED_DOMAINS)[0]
        d["hosts"][f"www.{host}"] = dict(d["hosts"][COUNTY])
        d["jurisdictions"]["fairburn"]["sources"][0].update(
            {"url": f"https://www.{host}/code/fb/ch2", "source_class": "mirror"})
        send = FakeSend(by_district)
        code, _, http = self.go(send=send, reg=d)
        self.assertEqual(send.calls, [])
        self.assertFalse([c for c in http.calls if host in c])
        out = json.loads(self.files()[0].read_text())
        self.assertEqual([s for s in out["sections"] if s["source"] == "lab"], [])

    def test_refused_while_a_run_is_open(self):  # LP-07
        import fcntl
        lock = self.tmp / ".experiment_loop.lock"
        lock.write_text("")
        fd = os.open(lock, os.O_RDWR)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        send = FakeSend(by_district)
        code, _, http = self.go(send=send, lock=lock)
        self.assertEqual((code, send.calls, http.calls), (rs.EXIT_RUN_OPEN, [], []))
        fcntl.flock(fd, fcntl.LOCK_UN)
        import zoning_import
        with mock.patch.object(zoning_import, "tsv_has_baseline", return_value=True) as m:
            code, _, http = self.go(send=send)
            self.assertEqual((code, send.calls, http.calls), (rs.EXIT_RUN_OPEN, [], []))
            self.assertTrue(m.called)
            self.go(send=FakeSend(by_district))
            code, _, _ = self.go("--offline")            # a cached replay is allowed
        self.assertEqual(code, rs.EXIT_PARTIAL)          # nothing cached: sources unreachable

    def test_output_paths_guarded_before_any_call(self):  # LP-19
        send = FakeSend(by_district)
        p = self.write_registry(check_registry())
        f, http, _ = fetcher(routes_for(PAGES))

        def sweep():                    # were the guard to regress, leave nothing in the repo
            for d in (REPO_ROOT, REPO_ROOT / "tests", REPO_ROOT / "reviews" / "23_rules_scraper",
                      REPO_ROOT / "reviews" / "45_rules_llm_provider"):
                for stray in d.glob("llm_check.bedrock.*"):
                    stray.unlink()
        self.addCleanup(sweep)
        for report in (REPO_ROOT / "reviews" / "45_rules_llm_provider" / "x.md",
                       REPO_ROOT / "reviews" / "23_rules_scraper" / "x.md",    # tracked folder
                       REPO_ROOT / "tests" / "x.md", REPO_ROOT / "x.md"):
            a = rs.build_parser().parse_args(["--llm-check", "--report", str(report)])
            with contextlib.redirect_stdout(io.StringIO()):
                code = rs.run(a, fetcher=f, cache=self.cache, registry_path=p,
                              loop_lock=self.tmp / "nolock", hosted_env=ENV, hosted_send=send)
            self.assertEqual((code, send.calls, http.calls), (rs.EXIT_REFUSED, [], []), report)
        self.assertEqual(rs.REPO_OUTPUT_DIRS, (rs.OUT_DIR, rs.CACHE_DIR, rs.REVIEW_DIR))
        git = shutil.which("git")
        if git:
            out = subprocess.run([git, "check-ignore", "--no-index", "--",
                                  "rules_out/llm_check.bedrock.0123456789ab.json",
                                  "rules_out/llm_check.bedrock.0123456789ab.md"], cwd=REPO_ROOT,
                                 capture_output=True, text=True, timeout=30, check=False)
            self.assertEqual(len(out.stdout.split()), 2)


class CacheTests(CheckCase):
    def test_offline_replays_and_is_byte_identical_to_the_live_run(self):  # LP-23
        self.go(send=FakeSend(by_district))
        live = [p.read_bytes() for p in self.files()]
        outs = []
        for _ in range(2):
            for p in self.files():
                p.unlink()
            code, console, http = self.go("--offline", today=date(2027, 1, 1))  # no send: the
            self.assertEqual((code, http.calls), (rs.EXIT_OK, []))               # factory fails
            outs.append([p.read_bytes() for p in self.files()])
        self.assertEqual(outs[0], outs[1])
        self.assertEqual(outs[0], live)
        self.assertIn("model calls this run: 0", console)

    def test_offline_without_a_reply_is_its_own_status(self):  # LP-23
        self.go(send=FakeSend(by_district))
        shutil.rmtree(self.tmp / "cache" / "llm")
        self.go("--offline")
        out = json.loads(self.files()[0].read_text())
        self.assertEqual({s["status"] for s in out["sections"] if s["source"] == "lab"},
                         {"not asked (offline, no cached reply)"})
        self.assertEqual(out["usage"]["replies"], 0)

    def test_key_covers_model_request_and_version(self):  # LP-22
        reg = registry_obj(check_registry())
        sec = section(reg, "lab", "m1", CHECK_HTML)
        view = rs._check_view(sec, rs.check_fields(sec))
        a = rs.hosted_config(ENV)
        b = rs.hosted_config(dict(ENV, **{rs.HOSTED_MODEL_VAR: FAKE_MODEL_2}))
        c = rs.hosted_config(dict(ENV, **{rs.HOSTED_REGION_VAR: "eu-west-1"}))
        k = rs.hosted_cache_key(view, a)
        self.assertNotEqual(k, rs.hosted_cache_key(view, b))
        self.assertEqual(k, rs.hosted_cache_key(view, c))               # not the region
        for name, value in (("HOSTED_MAX_TOKENS", 8192), ("HOSTED_REQUEST_VERSION", 2),
                            ("LLM_SYSTEM_PROMPT", "other")):
            with mock.patch.object(rs, name, value):
                self.assertNotEqual(k, rs.hosted_cache_key(view, a), name)
        self.assertNotEqual(k, rs.hosted_cache_key(rs._check_view(sec, ("front_setback_ft",)), a))
        prose = section(reg, "atl", "dev", PROSE_HTML)
        self.assertNotEqual(rs.llm_cache_key(prose), rs.hosted_cache_key(prose, a))

    def test_two_models_two_entries_no_cross_replay(self):  # LP-22
        s1 = FakeSend(by_district)
        self.go(send=s1)
        env2 = dict(ENV, **{rs.HOSTED_MODEL_VAR: FAKE_MODEL_2})
        s2 = FakeSend(by_district)
        self.go(send=s2, env=env2)
        self.assertEqual((len(s1.calls), len(s2.calls)), (2, 2))
        self.assertEqual(len(list((self.tmp / "cache" / "llm").glob("*"))), 4)
        self.assertTrue(all(p.exists() for p in self.files() + self.files(FAKE_MODEL_2)))
        for p in self.files() + self.files(FAKE_MODEL_2):       # the id is only in the cache
            self.assertNotIn(FAKE_MODEL, p.read_text())
        self.assertTrue(any(FAKE_MODEL_2 in p.read_text()
                            for p in (self.tmp / "cache" / "llm").glob("*")))

    def test_tampered_entry_fails_and_the_key_is_in_no_file(self):  # LP-22, LP-09
        self.go(send=FakeSend(by_district))
        self.assertNotIn(MARKER.encode(), self.all_written())
        self.assertNotIn(b"Authorization", self.all_written())
        for p in (self.tmp / "cache" / "llm").glob("*"):
            blob = json.loads(p.read_text())
            self.assertEqual(set(blob), {"key", "provider", "model", "model_fingerprint",
                                         "called_on", "reply", "usage", "sha256"})
            blob["usage"]["input"] = 1
            p.write_text(json.dumps(blob))
        send = FakeSend(by_district)
        self.go(send=send)
        out = json.loads(self.files()[0].read_text())
        self.assertEqual({s["status"] for s in out["sections"] if s["source"] == "lab"},
                         {"call failed (cache entry failed its integrity check)"})
        self.assertEqual(send.calls, [])

    def test_rehashed_blob_with_bad_content_fails(self):  # review F15
        for edit in (lambda b: b["usage"].update(input=float("nan")),
                     lambda b: b.update(called_on="2026-99-99"),
                     lambda b: b.update(called_on="２０２６-12-02"),
                     lambda b: b["reply"]["records"].append([1]),
                     lambda b: b.update(extra=1)):
            shutil.rmtree(self.tmp / "cache", ignore_errors=True)
            self.go(send=FakeSend(by_district))
            for p in (self.tmp / "cache" / "llm").glob("*"):
                blob = json.loads(p.read_text())
                edit(blob)
                blob["sha256"] = rs.HostedCheck._blob_sha(blob)
                p.write_text(json.dumps(blob))
            code, _, _ = self.go("--offline")
            self.assertEqual(code, rs.EXIT_OK)
            out = json.loads(self.files()[0].read_text())
            self.assertEqual({s["status"] for s in out["sections"] if s["source"] == "lab"},
                             {"call failed (cache entry failed its integrity check)"})

    def test_cli_path_goldens(self):  # LP-21 (values taken from the commit before this change)
        reg = registry_obj()
        prose = section(reg, "atl", "dev", PROSE_HTML)
        self.assertEqual(hashlib.sha256(json.dumps(rs.llm_argv("x", "m")).encode()).hexdigest(),
                         "477e420c07a091750d44571e94110e6f9118dc4e6eecc096e71483d631de6857")
        self.assertEqual(rs.llm_cache_key(prose),
                         "1a10646b21a99b7f5566d1eda262ebb7add01d3154b97235783b34790013bfd4")
        reply = {"records": []}
        llm = rs.LlmExtractor(self.cache, offline=False, exe="/x/cli",
                              runner=lambda *a, **k: subprocess.CompletedProcess(
                                  [], 0, json.dumps({"structured_output": reply}), ""))
        llm.extract(prose)
        blob = json.loads(self.cache.llm_path(rs.llm_cache_key(prose)).read_text())
        self.assertEqual(set(blob), {"key", "reply", "sha256"})
        chk = rs.HostedCheck(self.cache, rs.hosted_config(ENV), offline=True)
        chk.ask(prose, reg)                         # a CLI entry is never read by the check
        self.assertEqual(chk.sections[0].status, "not compared (parser llm_prose)")


class TransportTests(unittest.TestCase):
    """The real factory, on a fake requests.Session (no socket)."""

    class Resp:
        def __init__(self, status, chunks, headers=None):
            self.status_code, self.chunks, self.headers = status, chunks, headers or {}
            self.read, self.closed = 0, False

        def iter_content(self, n):
            for c in self.chunks:
                self.read += 1
                yield c

        def close(self):
            self.closed = True

    class Session:
        resp = None
        seen: dict = {}

        def __init__(self):
            self.cookies = mock.Mock()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, **kw):
            type(self).seen = {"url": url, "policy": self.cookies.set_policy.call_args, **kw}
            return type(self).resp

    def send(self, resp, key=MARKER):
        self.Session.resp = resp
        with mock.patch.object(rs.requests, "Session", self.Session):
            return _REAL_TRANSPORT()("https://h.example/x", b"{}", key)

    def test_request_shape(self):  # LP-04
        r = self.Resp(200, [b'{"a":', b"1}"], {"Retry-After": "7"})
        self.assertEqual(self.send(r), (200, "7", b'{"a":1}'))
        seen = self.Session.seen
        self.assertIs(seen["allow_redirects"], False)
        self.assertIs(seen["stream"], True)
        self.assertEqual(seen["timeout"], (rs.HOSTED_CONNECT_TIMEOUT_S, rs.HOSTED_READ_TIMEOUT_S))
        self.assertEqual(seen["policy"].args, (rs._NO_COOKIES,))
        self.assertIsInstance(seen["auth"], rs._HostedAuth)
        self.assertNotIn("Authorization", seen["headers"])      # only the auth object sets it
        self.assertNotIn(MARKER, repr(seen["auth"]))
        self.assertTrue(r.closed)

    def test_error_body_never_read_and_reply_capped(self):  # LP-02, LP-13
        for status in (302, 400, 403, 429, 500):
            r = self.Resp(status, [MARKER.encode()], {"Retry-After": "x" * 99})
            got = self.send(r)
            self.assertEqual((got[0], got[2], r.read, r.closed), (status, b"", 0, True))
            self.assertLessEqual(len(got[1]), 16)
        big = self.Resp(200, [b"x" * 8192] * 64)
        self.assertEqual(self.send(big), (-1, "", b""))
        self.assertLess(big.read, 40)
        with mock.patch.object(rs.time, "monotonic", side_effect=[0.0, 10_000.0]):
            self.assertEqual(self.send(self.Resp(200, [b"{}", b"{}"])), (-1, "", b""))


class StaticTests(unittest.TestCase):
    SRC = (REPO_ROOT / "rules_scrape.py").read_text(encoding="utf-8")
    TREE = ast.parse(SRC)

    def test_one_outbound_call_site(self):  # LP-04, LP-05
        calls = [n for n in ast.walk(self.TREE) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute)]
        posts = [c for c in calls if c.func.attr == "post"]
        self.assertEqual(len(posts), 1)
        for attr in ("put", "patch", "delete", "request", "send"):
            self.assertEqual([c.lineno for c in calls if c.func.attr == attr], [], attr)
        factory = next(n for n in ast.walk(self.TREE) if isinstance(n, ast.FunctionDef)
                       and n.name == "hosted_transport")
        self.assertIn(posts[0], list(ast.walk(factory)))
        kw = {k.arg: k.value for k in posts[0].keywords}
        self.assertEqual(set(kw), {"data", "auth", "headers", "allow_redirects", "stream",
                                   "timeout"})
        self.assertIs(kw["allow_redirects"].value, False)
        self.assertEqual(ast.unparse(posts[0].args[0]), "url")
        for name in ("verify", "proxies", "cert", "trust_env"):
            self.assertNotIn(name, {n.attr for n in ast.walk(factory)
                                    if isinstance(n, ast.Attribute)} | set(kw))
        # the factory is called in one place, and the URL comes from the builder
        self.assertEqual(self.SRC.count("hosted_transport()"), 2)       # the def and one call
        call = next(n for n in ast.walk(self.TREE) if isinstance(n, ast.FunctionDef)
                    and n.name == "_call")
        self.assertIn("url = hosted_url(self.cfg.region, self.cfg.model)", ast.unparse(call))
        self.assertNotIn("verify=False", self.SRC)

    def test_variables_read_in_one_place_and_nothing_at_import(self):  # LP-06, LP-20
        users = {n.name for n in ast.walk(self.TREE) if isinstance(n, ast.FunctionDef)
                 and any(isinstance(x, ast.Name) and x.id in ("HOSTED_KEY_VAR", "HOSTED_VARS",
                                                             "dotenv_values")
                         for x in ast.walk(n))}
        self.assertEqual(users, {"hosted_config"})
        self.assertEqual(self.SRC.count("load_dotenv"), 0)
        top = [n for n in self.TREE.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertNotIn("dotenv", {a.name for n in top if isinstance(n, ast.Import)
                                    for a in n.names} | {n.module for n in top
                                                         if isinstance(n, ast.ImportFrom)})

    def test_no_model_names_anywhere_near(self):  # LP-34, LP-41
        rx = re.compile(r"(?i)\b(opus|sonnet|haiku|gpt-?\d|gemini|llama|ergo|nova|titan)\b|claude-\d")
        ids = re.compile(r"(?i)\b(?:(?:us|eu|global|apac|au|jp)\.)?(?:amazon|anthropic|meta|mistral"
                         r"|openai|cohere|deepseek|google)\.[a-z][a-z0-9-]*[0-9]")
        paths = [REPO_ROOT / "rules_scrape.py", REPO_ROOT / "env.template",
                 REPO_ROOT / "tests" / "test_rules_llm_check.py"]
        rdir = REPO_ROOT / "reviews" / "45_rules_llm_provider"
        if rdir.exists():
            paths += sorted(rdir.iterdir())
        for p in paths:
            text = p.read_text(encoding="utf-8")
            if p.name == "test_rules_llm_check.py":
                text = text.split("def test_no_model_names_anywhere_near")[0]
            self.assertIsNone(rx.search(text), p.name)
            self.assertIsNone(ids.search(text), p.name)
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIsNone(ids.search(readme))
        part = readme.split("`--llm-check`", 1)
        if len(part) == 2:
            self.assertIsNone(rx.search(part[1].split("\n## ", 1)[0]))

    def test_env_template_placeholders(self):  # LP-08
        lines = (REPO_ROOT / "env.template").read_text(encoding="utf-8").splitlines()
        for name in rs.HOSTED_VARS:
            self.assertIn(f"{name}=", lines)
        out = subprocess.run(["python3", "-I", str(REPO_ROOT / ".githooks" / "check_env_template.py"),
                              str(REPO_ROOT / "env.template")], capture_output=True, text=True,
                             timeout=60, check=False)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
