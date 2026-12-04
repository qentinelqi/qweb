"""Run dev tasks locally"""
import sys
import subprocess
from platform import system
from duty import duty

python_exe = str(sys.executable)

@duty
def format(ctx, path="QWeb"):
    """
    Automatic formatting of files
    Arguments:
        ctx: The context instance (passed automatically)
        path: path of folder/file to check
    """
    ctx.run([python_exe, "-m", "ruff", "format", path], title="Autoformatting files: ruff", capture=False)

@duty
def typing(ctx, path="QWeb"):
    """
    Check code typing
    Arguments:
        ctx: The context instance (passed automatically)
        path: path of folder/file to check
    """
    ctx.run([python_exe, "-m", "mypy", "--show-error-codes", path], title="Checking code typing", capture=False)

@duty
def lint(ctx, path="QWeb"):
    """
    Check code quality
    Arguments:
        ctx: The context instance (passed automatically)
        path: path of folder/file to check
    """
    ctx.run([python_exe, "-m", "ruff", "check", path], title="Checking code quality: ruff", capture=False)
    ctx.run([python_exe, "-m", "flake8", path], title="Checking code quality: flake8", capture=False)
    ctx.run([python_exe, "-m", "pylint", path], title="Checking code quality: pylint", capture=False)


@duty
def unit_tests(ctx):
    """
    Runs unit tests
    Args:
        ctx: The context instance (passed automatically)
    """
    ctx.run([python_exe, "-m", "pytest", "-v", "--junit-xml", "unittests.xml","--cov", "QWeb"], title="Unit tests", capture=False)

@duty
def acceptance_tests(ctx,
                     browser="chrome",
                     exitonfailure="True",
                     parallel="True",
                     on_http_server="False",
                     suite=None,
                     listener=None):
    """
    Runs robot Acceptance tests
    Args:
        ctx: The context instance (passed automatically)
        browser: Browser name (use fullname instead of shorthand), [chrome, firefox, edge, safari]
                    Default: chrome
        exitonfailure: Stop tests upon first failing test. True/False
                    Default: True
        listener: Path to listener to use temporarily, for example notification purposes
                    Default: None
                          
    """
    listener_cmd = []
    if listener:
        listener_cmd = ["--listener", str(listener)]


    cmd_exit_on_failure = []
    if exitonfailure.lower() == "true":
        cmd_exit_on_failure = ["--exitonfailure"]
    os = system().upper()
    if os == "DARWIN":
        os = "MACOS"
        
    
    excludes = [
        f"PROBLEM_IN_{os}",
        f"PROBLEM_IN_{browser.upper()}",
        "FLASK",
        "RESOLUTION_DEPENDENCY",
        "smoke",
        "jailed",
        "WITH_DEBUGFILE"
    ]
    cmd_excludes = [item for sublist in [["-e", exclusion] for exclusion in excludes] for item in sublist]

    
    if os == "MACOS" or parallel.capitalize() == "False": 
        # on MACOS we always need to run tests in a single process
        # https://developer.apple.com/documentation/webkit/about_webdriver_for_safari#2957226
        cmd = [python_exe, "-m", "robot"]
    else:
        ctx.run([python_exe, "test/acceptance/pabot_suite_ordering.py"], nofail=True)
        cmd = [
            python_exe, "-m", "pabot.pabot",
            "--ordering", "test/acceptance/.pabot_order",
            "--name", "Acceptance"
        ]
        
    if suite is not None:
        cmd += ["-s", suite]

    cmd += [
        *listener_cmd,
        *cmd_exit_on_failure,
        "-v", f"BROWSER:{browser}",
        "-v", f"ON_HTTP_SERVER:{on_http_server}",
        *cmd_excludes,
        "test/acceptance"
    ]
    print(f"Running cmd:\n{' '.join(cmd)}\n")
    if on_http_server.capitalize() == "True":
        proc = subprocess.Popen([python_exe, '-m', 'http.server', '-b', '127.0.0.1', '-d', 'test/resources', '8000'], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        ctx.run(cmd, title="Acceptance tests", capture=False)
        proc.terminate()
    else:
        ctx.run(cmd, title="Acceptance tests", capture=False)


@duty
def kw_docs(ctx):
    """
    Generates updated keyword docs
    Args:
        ctx: The context instance (passed automatically)
    """
    ctx.run([python_exe, "-m", "robot.libdoc", "-F", "REST", "QWeb", "./docs/QWeb.html"], title="Generating keyword documentation (html)")
    # Ask python_exe, not this process. `duty` can be running under a pyenv
    # or venv interpreter that is not the one Libdoc is launched with.
    # Libdoc's Markdown format was added in Robot Framework 7.5.
    version = subprocess.check_output(
        [python_exe, "-c", "from robot.version import get_version; print(get_version(naked=True))"],
        text=True,
    ).strip()
    major, minor, *_ = (int(part) for part in version.split("."))
    if (major, minor) >= (7, 5):
        # .txt, not .md. Zensical renders every docs/*.md file as a page and
        # would replace the static QWeb.html. A .txt file is copied unchanged,
        # the same way llms.txt and llms-full.txt are published.
        ctx.run(
            [python_exe, "-m", "robot.libdoc", "-f", "MARKDOWN", "-F", "REST", "QWeb", "./docs/QWeb.md.txt"],
            title="Generating keyword documentation (markdown)",
        )
    else:
        print(f"Skipping Markdown keyword docs. Libdoc's Markdown format needs Robot Framework 7.5 or newer (installed: {version}).")


@duty
def create_dist(ctx):
    """
    Creates distribution packages (wheel + sdist) using PEP 517 build
    Args:
        ctx: The context instance (passed automatically)
    """
    ctx.run([python_exe, "-m", "build"], title="Creating packages to ./dist", capture=False)
