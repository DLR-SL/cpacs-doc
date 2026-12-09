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


def open_at(browser, page, node):
    # A new fragment alone does not reload the page, and the viewer reads it on load.
    browser.open("about:blank")
    browser.open(page + "#node-" + node)


@pytest.fixture(scope="module")
def diff_page(tmp_path_factory):
    out = tmp_path_factory.mktemp("diff")
    run.diff(FIXTURES / "old.xsd", FIXTURES / "new.xsd", out)
    return (out / "diff.html").as_uri()


def test_an_anonymous_type_is_labelled_with_its_base(browser, diff_page):
    """As in the documentation: `caseType/side` only repeats where the type was
    declared; the box and the details say what may be written there."""
    open_at(browser, diff_page, "cpacs--caseA--side")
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
    open_at(browser, diff_page, "cpacs--caseA--side")
    browser.wait_for(f"return ({DETAIL}).indexOf('Allowed values') >= 0;", "the values")
    rows = browser.evaluate(
        "return Array.from(document.querySelectorAll('#detail .enum'))"
        ".map(function (r) { return r.textContent; });"
    )
    assert rows == ["inner", "outer", "+ both"]
    # the box is marked as changed, not left plain
    assert "changed" in browser.evaluate(f"return {DETAIL};")


def test_an_unchanged_subtree_opens_all_the_way_down(browser, diff_page):
    """Unchanged subtrees are not in the data; they grow from the type skeleton."""
    open_at(browser, diff_page, "cpacs--stable--inner--value")
    browser.wait_for(f"return ({DETAIL}).indexOf('/cpacs/stable/inner/value') >= 0;", "the node")
    names = browser.evaluate(
        "return Array.from(document.querySelectorAll('svg .item'))"
        ".map(function (g) { return g.__n && g.__n.path; });"
    )
    assert "/cpacs/stable/inner/value" in names and "/cpacs/stable/inner/text" in names
    assert "Value" in browser.evaluate(f"return {DETAIL};")
    open_at(browser, diff_page, "cpacs--stable--inner")
    browser.wait_for(f"return ({DETAIL}).indexOf('2 nodes, unchanged') >= 0;", "the size below")


def test_an_unchanged_node_has_a_button_that_opens_it(browser, diff_page):
    open_at(browser, diff_page, "cpacs--stable")
    browser.wait_for(f"return ({DETAIL}).indexOf('/cpacs/stable') >= 0;", "the node")
    paths = "Array.from(document.querySelectorAll('svg .item')).map(function (g) { return g.__n && g.__n.path; })"
    assert "/cpacs/stable/inner" not in browser.evaluate(f"return {paths};")
    clicked = browser.evaluate(
        "var g = Array.from(document.querySelectorAll('svg .item'))"
        ".filter(function (g) { return g.__n && g.__n.path === '/cpacs/stable'; })[0];"
        "var b = g && g.querySelector('.exp');"
        "if (b) b.dispatchEvent(new MouseEvent('click', { bubbles: true }));"
        "return !!b;"
    )
    assert clicked
    browser.wait_for(f"return {paths}.indexOf('/cpacs/stable/inner') >= 0;", "the children")
