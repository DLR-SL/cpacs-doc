"""The diff viewer (`cpacs-doc diff`), opened from a disk as it is shared."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import cdp

from cpacs_doc.diff import run

FIXTURES = Path(__file__).parent / "fixtures" / "diff"

BROWSER = cdp.find_browser()
if BROWSER is None and os.environ.get("CPACS_DOC_REQUIRE_BROWSER"):
    raise RuntimeError(
        "CPACS_DOC_REQUIRE_BROWSER is set and no Chrome or Edge was found"
    )

pytestmark = pytest.mark.skipif(
    BROWSER is None, reason="no Chrome or Edge on this machine"
)

DETAIL = "(document.getElementById('detail') || {}).textContent || ''"


@pytest.fixture(scope="module")
def diff_page(tmp_path_factory):
    out = tmp_path_factory.mktemp("diff")
    run.diff(FIXTURES / "old.xsd", FIXTURES / "new.xsd", out)
    return (out / "diff.html").as_uri()


def test_an_anonymous_type_is_labelled_with_its_base(browser, diff_page):
    """As in the documentation: `caseType/side` only repeats where the type was
    declared; the box and the details say what may be written there."""
    browser.open(diff_page + "#node-cpacs--caseA--side")
    browser.wait_for(f"return ({DETAIL}).indexOf('Inside the type') >= 0;", "the details")
    detail = browser.evaluate(f"return {DETAIL};")
    assert "xsd:string" in detail and "inline type" in detail
    assert "caseType/side" not in detail
    types = browser.evaluate(
        "return Array.from(document.querySelectorAll('svg text.type'))"
        ".map(function (t) { return t.textContent; });"
    )
    assert "xsd:string" in types
    assert not any("/" in t for t in types)


def test_allowed_values_show_what_came_and_went(browser, diff_page):
    browser.open(diff_page + "#node-cpacs--caseA--side")
    browser.wait_for(f"return ({DETAIL}).indexOf('Allowed values') >= 0;", "the values")
    rows = browser.evaluate(
        "return Array.from(document.querySelectorAll('#detail .enum'))"
        ".map(function (r) { return r.textContent; });"
    )
    assert rows == ["inner", "outer", "+ both"]
    # the box is marked as changed, not left plain
    assert "changed" in browser.evaluate(f"return {DETAIL};")
