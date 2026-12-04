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
"""Keywords for controlling debugger."""

from RobotDebug import RobotDebug
from robot.api.deco import keyword
from robot.api import logger
from selenium.common.exceptions import JavascriptException
from QWeb.internal.config_defaults import CONFIG
from QWeb.internal.javascript import create_toast_notification as _toast

cur_timeout = 0
cur_mode = None
# Shell opened by the latest Debug On. RobotDebug has no end_debug(); the
# active command object can queue "exit", which the shell reads on its next loop.
_shell: RobotDebug | None = None


@keyword(tags=("Debug", "Error handling"))
def debug_on(mode: str = "draw") -> None:
    r"""Start debugger with drawing mode and set default timeout down to 2 sec.

    SearchMode, DefaultTimeout and Debug_Run are restored when the shell exits,
    including when it is closed with ``exit``.

    Examples
    --------
    .. code-block:: robotframework

       debugon    # Start debugger and set timeout to 2sec.
       debugon    debug   # Start debugger with SearchMode debug and set timeout to 2sec.

    Parameters
    ----------
    mode : str
       debug(default) = Highlight(blink) element without executing kw
       draw = Highlight element and execute kw

    Related keywords
    ----------------
    \`DebugOff\`
    """
    global _shell  # pylint: disable=global-statement
    global cur_mode  # pylint: disable=global-statement
    global cur_timeout  # pylint: disable=global-statement
    dbg = RobotDebug()
    _shell = dbg
    cur_mode = CONFIG.get_value("SearchMode")
    cur_timeout = CONFIG.get_value(  # type: ignore[assignment]
        "DefaultTimeout"
    )
    CONFIG.set_value("SearchMode", mode)
    CONFIG.set_value("DefaultTimeout", 2)
    CONFIG.set_value("Debug_Run", True)
    dbg.debug()
    # Shell has already returned. debug_off restores the saved settings.
    # A second exit queued onto the finished shell is discarded, because the
    # next Debug On creates a new command object.
    debug_off()


@keyword(tags=("Debug", "Error handling"))
def debug_off() -> None:
    r"""Exit debugger. Set timeout and SearchMode back to default.

    Closes the interactive shell directly. Sending Ctrl+D does not reach the
    shell in integrated terminals such as Cursor.

    Examples
    --------
    .. code-block:: robotframework

       debugoff

    Related keywords
    ----------------
    \`DebugOn\`
    """
    CONFIG.set_value("SearchMode", cur_mode)
    CONFIG.set_value("DefaultTimeout", cur_timeout)
    CONFIG.set_value("Debug_Run", False)
    if _shell is not None and _shell.debug_cmd is not None:
        # Queued "exit" is consumed on the next shell loop, after this keyword returns.
        _shell.debug_cmd.append_exit()


@keyword(tags=("Debug", "Notify"))
def toast_notify(message: str, level: str = "info", position: str = "center",
                 font_size: int = 18,
                 heading: str = "Test Automation Notification", timeout: int = 3):
    r"""Show toast notification in the browser.

    Displays a temporary notification in the browser window using shadow DOM.
    Useful for visual feedback during debugging and test execution.

    Here are the different types of notifications you can use:

    .. image:: https://github.com/qentinelqi/qweb/raw/master/images/toast_notify.png

    **Warning**
    -----------
    This keyword injects temporary elements into the target application's DOM.
    While the notification is encapsulated in Shadow DOM to minimize side effects,
    there is still a slight potential for interference with the tested application.
    Use primarily for debugging and non-production test runs. The added elements are
    removed automatically after the timeout period.

    Parameters
    ----------
    message : str
       Notification message to display.
    level : str, optional
       Type of notification. Options: "info" (default), "success", "warning", "error".
    position : str, optional
       Position of the toast. Options: "center" (default),
       "top-left", "top-right", "bottom-left", "bottom-right".
    font_size : int, optional
       Font size of the notification text. Default is 18.
    heading : str, optional
       Heading text of the notification. Default is "Test Automation Notification".
    timeout : int, optional
       Duration in seconds before the notification disappears. Default is 3 seconds.

    Examples
    --------
    .. code-block:: robotframework

       Toast Notify    message=Test step passed!    level=success
       Toast Notify    message=Warning occurred!    level=warning    position=top-right    timeout=5

    Related keywords
    ----------------
    `DebugOn`, `DebugOff`
    """
    lower_limit = 10
    upper_limit = 100
    try:
        # only allow font size between 10 and 100
        if not lower_limit <= font_size <= 100:
            logger.warn(
                 f"Font size {font_size} is out of bounds ({lower_limit}-{upper_limit})."
                 f"Using default font size 18."
            )
            font_size = 18

        _toast(message, level, position, font_size, heading, timeout)
        logger.info(f"Toast notification displayed: [{level.upper()}] {message}")

    except JavascriptException as e:
        logger.warn(f"Toast notification failed: {e}")
