# -*- coding: utf-8 -*-
"""install_monitor.js, run under node against a stub window.

What is locked:

- an asynchronous XHR counts from send() until it ends;
- a synchronous XHR (open(..., false)) is not counted: it has ended by the
  time send() returns, and counting it after send() left `pending` at 1 for
  good, so every later wait ran to XHRTimeout;
- an XHR whose body says "connectionType":"long-polling" is not counted;
- a fetch counts until its promise settles;
- a second install changes nothing.
"""
import json
import shutil
import subprocess

import pytest

from QWeb.internal import javascript

NODE = shutil.which("node")

_STUB = r"""
class FakeXHR {
  constructor() { this._l = {}; this._rs = 0; }
  open(method, url, isAsync) { this._rs = 1; this._async = isAsync; }
  send(body) {
    if (this._async === false) { this.finish(); }   // a sync request ends inside send()
    else { this._rs = 2; }
  }
  addEventListener(t, fn) { (this._l[t] = this._l[t] || []).push(fn); }
  finish() {
    this._rs = 4;
    (this._l["readystatechange"] || []).forEach((f) => f.call(this));
    (this._l["loadend"] || []).forEach((f) => f.call(this));
  }
}
Object.defineProperty(FakeXHR.prototype, "readyState",
  { get() { return this._rs; }, configurable: true });
let resolveFetch = null;
const window = {
  XMLHttpRequest: FakeXHR,
  fetch: function () { return new Promise(function (r) { resolveFetch = r; }); },
};
globalThis.window = window;
globalThis.XMLHttpRequest = FakeXHR;
const install = new Function(INSTALL_SRC);
const mon = () => window.__xhrMon;
"""

_CASES = r"""
(async () => {
  const out = {};
  install.call(null);
  out.fresh = mon().pending;

  const a = new window.XMLHttpRequest();
  a.open("GET", "/a", true);
  a.send();
  out.asyncSent = mon().pending;
  a.finish();
  out.asyncDone = mon().pending;

  const s = new window.XMLHttpRequest();
  s.open("GET", "/s", false);
  s.send();
  out.syncDone = mon().pending;

  mon().pending = 0;                              // each case below counts from zero
  const r = new window.XMLHttpRequest();          // the same object, sync first and then async
  r.open("GET", "/r", false);
  r.send();
  r.open("GET", "/r", true);
  r.send();
  out.reopenedAsyncSent = mon().pending;
  r.finish();
  out.reopenedAsyncDone = mon().pending;

  mon().pending = 0;
  const l = new window.XMLHttpRequest();
  l.open("POST", "/poll", true);
  l.send('[{"channel":"/meta/connect","connectionType":"long-polling"}]');
  out.longPoll = mon().pending;

  const p = window.fetch("/f");
  out.fetchSent = mon().pending;
  resolveFetch({ ok: true });
  await p;
  await Promise.resolve();
  out.fetchDone = mon().pending;

  mon().pending = 3;
  install.call(null);
  out.reinstall = mon().pending;
  console.log(JSON.stringify(out));
})();
"""


@pytest.fixture(scope="module")
def states(tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    src = javascript.load_js("install_monitor.js")
    runner = tmp_path_factory.mktemp("install_monitor") / "run.js"
    runner.write_text(
        "const INSTALL_SRC = " + json.dumps(src) + ";\n" + _STUB + _CASES, encoding="utf-8"
    )
    proc = subprocess.run(
        [NODE, str(runner)], capture_output=True, text=True, check=False, timeout=60
    )
    assert proc.returncode == 0, f"node failed: {proc.stderr}"
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_a_fresh_install_has_nothing_pending(states):
    assert states["fresh"] == 0


def test_an_async_xhr_counts_until_it_ends(states):
    assert states["asyncSent"] == 1
    assert states["asyncDone"] == 0


def test_a_synchronous_xhr_is_not_counted(states):
    assert states["syncDone"] == 0


def test_an_xhr_object_reopened_as_async_counts_again(states):
    assert states["reopenedAsyncSent"] == 1
    assert states["reopenedAsyncDone"] == 0


def test_a_long_poll_is_not_counted(states):
    assert states["longPoll"] == 0


def test_a_fetch_counts_until_it_settles(states):
    assert states["fetchSent"] == 1
    assert states["fetchDone"] == 0


def test_a_second_install_changes_nothing(states):
    assert states["reinstall"] == 3
