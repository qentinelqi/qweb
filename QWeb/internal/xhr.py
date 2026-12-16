# -*- coding: utf-8 -*-
# --------------------------
# Copyright © 2014 -            Qentinel Group.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ---------------------------
import time
from robot.api import logger
from selenium.common.exceptions import (
    JavascriptException,
    NoAlertPresentException,
    WebDriverException,
)
from typing import Optional
from QWeb.internal import browser, javascript, util
from QWeb.internal.exceptions import QWebDriverError
from QWeb.keywords import config


# Install monitor (fetch/XMLHttpRequest + MutationObserver). Idempotent.
JS_INSTALL_MONITOR = javascript.load_js("install_monitor.js")

# Lightweight status
JS_STATUS_LITE = javascript.load_js("wait_status_lite.js")

# Separate spinner probe (selectors configurable)
JS_IS_SPINNER_BUSY = javascript.load_js("spinner_busy.js")

# Record a real click for the next pre-wait.
JS_MARK_CLICK = javascript.load_js("mark_click.js")


def _alert_open() -> bool:
    """Is a native alert, confirm or prompt showing?

    Asked before the mark is written: the driver's default handling of an open
    dialog dismisses it when a script runs, so a click that opened an alert
    would lose it before the alert keyword looks. Reading the text of the
    alert does not touch it.
    """
    try:
        browser.get_current_browser().switch_to.alert.text  # pylint: disable=expression-not-assigned
        return True
    except NoAlertPresentException:
        return False
    except WebDriverException:
        return False


def mark_click() -> None:
    """Remember that a real click just happened.

    The next keyword's pre-wait keeps polling until RenderWait has passed
    since this mark, so a request that starts shortly after the click is
    seen. A click that starts nothing costs that one quiet period.
    """
    if _alert_open():
        return
    try:
        # The next pre-wait reads the top document when DefaultDocument is on.
        on_top = True
        try:
            on_top = bool(config.get_config("DefaultDocument"))
        except ValueError:
            on_top = True
        javascript.execute_javascript(JS_MARK_CLICK, on_top)
    except (JavascriptException, WebDriverException) as e:
        logger.debug(f"mark_click failed: {e}")


def _watch_age_ms(st: dict) -> Optional[float]:
    age = st.get("watchAgeMs")
    if isinstance(age, (int, float)) and not isinstance(age, bool):
        return float(age)
    return None


def _awaiting_click_request(st: dict, quiet_ms: int, followed: bool) -> bool:
    """True while a marked click has not been followed by a request yet."""
    if followed:
        return False
    age = _watch_age_ms(st)
    return age is not None and 0 <= age < quiet_ms


def setup_xhr_monitor() -> bool:
    try:
        return javascript.execute_javascript(JS_INSTALL_MONITOR)
    except JavascriptException as e:
        logger.debug(f"setup_xhr_monitor failed: {e}")
        raise QWebDriverError(e)  # pylint: disable=W0707


def get_light_status(quiet_ms: int = 400) -> Optional[dict]:
    """Full status dict. None on failure."""
    try:
        st = javascript.execute_javascript(JS_STATUS_LITE, quiet_ms)
        if isinstance(st, dict):
            return st
        logger.debug(f"get_light_status: unexpected return {type(st)}")
        return None
    except JavascriptException as e:
        logger.debug(f"get_light_status failed: {e}")
        return None


def is_spinner_busy(selectors: Optional[list[str]] = None) -> Optional[bool]:
    """Return True/False if spinner appears visible; None on probe failure."""
    try:
        busy = javascript.execute_javascript(JS_IS_SPINNER_BUSY, selectors)
        # Selenium returns a JS boolean → Python bool; still validate
        if isinstance(busy, bool):
            return busy
        logger.debug(f"is_spinner_busy: unexpected return {type(busy)}")
        return None
    except JavascriptException as e:
        logger.debug(f"is_spinner_busy failed: {e}")
        return None


def _parse_spinner_selectors() -> Optional[list[str]]:
    # Parse spinner CSS selectors from config
    try:
        raw = config.get_config("SpinnerCSS")
    except ValueError:
        return None

    # Normalize common "empty" markers to None
    if isinstance(raw, str):
        # Interpret only non empty, comma-separated CSS selectors
        if raw.strip().lower() not in ("", "none", "null", "false", "off"):
            return [s.strip() for s in raw.split(",") if s.strip()]
    return None


def wait_xhr(timeout: float = 15.0,
             poll_interval: float = 0.1,
             skip_network: bool = False) -> None:
    """
    Order: readyState -> network idle -> spinner gone -> DOM quiet (bounded).
    If skip_network is True, network idle check is skipped (for XHRTimeout='none').
    - `quiet_ms`: quiet window needed to call DOM "settled". This will come from
       config value `RenderWait`.
    - `dom_quiet_cap_ms`: capped maximum time to wait for DOM quiet. This is to avoid
       excessive waiting in case of slow or unresponsive pages. This will be the smaller
       value of `DOM_QUIET_MAX` (1500 ms by default) and whatever is given as `quiet_ms`
       multiplied by `DOM_CAP_MULTIPLIER` (default=1.5).
    """
    DOM_QUIET_MAX_MS = 1500     # Max time to wait for DOM quiet
    DOM_CAP_MULTIPLIER = 1.5    # Cap multiplier for DOM quiet time
    spinner_css = _parse_spinner_selectors()
    quiet_ms = util.parse_ms(config.get_config("RenderWait"))
    # wait at max configured quite_ms + multiplier or max amount (to avoid getting stuck)
    dom_quiet_cap_ms = min(quiet_ms * DOM_CAP_MULTIPLIER, DOM_QUIET_MAX_MS)
    setup_xhr_monitor()
    start = time.time()
    # A request already in flight after a marked click counts as that click's
    # request. Later background requests are not pulled in once this is set.
    click_followed = False

    while time.time() - start < timeout:
        st = get_light_status(quiet_ms=quiet_ms)   # ready/networkIdle/domQuiet (no spinner)

        if st is None:
            logger.debug("wait_xhr: status probe failed (treating as not ready)")
            time.sleep(poll_interval)
            continue

        if not st.get("ready"):
            logger.debug("wait_xhr: waiting for document.readyState=complete")
            time.sleep(poll_interval)
            continue

        if not skip_network and not st.get("networkIdle"):
            if _awaiting_click_request(st, quiet_ms, False):
                click_followed = True
            logger.debug(
                f"wait_xhr: waiting for network idle "
                f"(pending={st.get('pending')} jqActive={st.get('jqActive')})"
            )
            time.sleep(poll_interval)
            continue

        if not skip_network and _awaiting_click_request(st, quiet_ms, click_followed):
            logger.debug(
                f"wait_xhr: click watch, no request yet "
                f"(age={_watch_age_ms(st)}ms, window={quiet_ms}ms)"
            )
            time.sleep(poll_interval)
            continue

        # Spinner BEFORE DOM quiet (optional)
        if spinner_css:
            busy = is_spinner_busy(spinner_css)
            if busy is None:
                logger.debug("wait_xhr: spinner probe failed (ignoring); "
                             "proceeding to bounded DOM quiet")
            elif busy:
                logger.debug("wait_xhr: spinner visible")
                time.sleep(poll_interval)
                continue

        # BOUNDED DOM quiet (last, and capped)
        if st.get("domQuiet"):
            return

        logger.debug(f"wait_xhr: waiting for DOM quiet ({quiet_ms}ms window; "
                     f"capped {dom_quiet_cap_ms}ms)")
        dom_phase_start = time.time()
        while (time.time() - dom_phase_start) * 1000.0 < dom_quiet_cap_ms:
            st2 = get_light_status(quiet_ms=quiet_ms)
            if st2 and st2.get("domQuiet"):
                return
            time.sleep(poll_interval)

        # Cap reached; accept minor DOM churn and proceed
        logger.debug("wait_xhr: DOM quiet cap reached, proceeding")
        return

    logger.debug(f"Page was not ready after {timeout} seconds. Trying to continue..")


def setup_jquery_monitor() -> bool:
    """Inject jQuery if needed and check if page is ready.

    Setup_xhr_monitor injects jQuery to page if there isn't one
    already.

    """
    try:
        js = """
        function inject(){
            if (typeof(jQuery) === "undefined"){
               var head = document.querySelector('head');
               var script = document.createElement('script');
               script.type = "text/javascript";
               script.src = "https://ajax.googleapis.com/ajax/libs/jquery/3.3.1/jquery.min.js"
               head.appendChild(script);
               if (typeof(jQuery) === "undefined"){
                    return false;
               }
            }
            return true;
        }
        return inject()"""

        return javascript.execute_javascript(js)

    except (WebDriverException, JavascriptException) as e:
        raise QWebDriverError(e)  # pylint: disable=W0707


def get_ready_state() -> bool:
    ready_state = javascript.execute_javascript('return document.readyState === "complete"')
    logger.debug("Readystate = {}".format(ready_state))
    return ready_state


def get_jquery_ready() -> bool:
    jqueries_ready = javascript.execute_javascript("return window.jQuery.active === 0;")
    return jqueries_ready


def wait_xhr_legacy(timeout: float = 0.0) -> None:
    """Uses jQuery.active to check if page is ready

    if jQuery is not available, calls setup_xhr_monitor
    which injects it to the page.
    jQuery.active returns 0 when page and js are ready and
    AJAX is done.

    """
    start = time.time()
    while time.time() < timeout + start:
        logger.debug("Timeout for xhr:s = {}".format(timeout))
        ready_state = get_ready_state()
        logger.debug("ready_state {}".format(ready_state))
        if ready_state:
            jquery = setup_jquery_monitor()
            if jquery:
                jquery_ready = get_jquery_ready()
                if jquery_ready:
                    return
                logger.debug("There are still pending AJAX requests..")
            else:
                logger.debug("Unable to inject jQuery..")
                return
        else:
            logger.debug("Page is not loaded yet..")

    logger.debug("Page was not ready after {} seconds." "Trying to continue..".format(timeout))
