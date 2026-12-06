import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


TOOLS = Path(__file__).resolve().parent
APP = TOOLS.parent
REPORT = APP / "DS593_RAG_Evaluation.html"
PLUGIN_VERSION = "1.2.3-winfix.1"


def installed_chrome():
    program_files = os.environ.get("ProgramFiles")
    if program_files:
        browser = Path(program_files) / "Google" / "Chrome" / "Application" / "chrome.exe"
        if browser.is_file():
            return browser
    return None


def main():
    parser = argparse.ArgumentParser(description="Rebuild the DS593 offline evaluation dashboard.")
    parser.add_argument("--plugin-root", type=Path, help="Installed Data Analytics plugin directory.")
    parser.add_argument("--node", default="node", help="Node.js executable. Use Codex's bundled Node.js for --verify.")
    parser.add_argument("--verify", action="store_true", help="Also verify the charts and download in Chrome.")
    parser.add_argument("--browser", type=Path, help="Chromium executable for browser verification.")
    args = parser.parse_args()

    codex = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    plugin = args.plugin_root or codex / "plugins/cache/openai-curated-remote/data-analytics" / PLUGIN_VERSION
    runtime = plugin.resolve() / "output_formats" / "html"
    builder = runtime / "scripts" / "data-app.mjs"
    if not builder.is_file():
        parser.error(f"Data Analytics {PLUGIN_VERSION} was not found. Pass --plugin-root with its installed location.")
    if not shutil.which(args.node):
        parser.error("Node.js was not found. Pass --node with its executable path.")

    subprocess.run([sys.executable, "-B", TOOLS / "build_snapshot.py", "--check"], check=True)
    if args.verify:
        command = [args.node, runtime / "finish-report.mjs", "--project-dir", APP,
                   "--checks", TOOLS / "verify_report.mjs", "--evidence-dir", APP / ".worktmp" / "qa",
                   "--output", REPORT]
        browser = args.browser or installed_chrome()
        if browser:
            command.extend(["--browser-executable", browser])
        subprocess.run(command, check=True)
    else:
        subprocess.run([args.node, builder, "build", "--project-dir", APP, "--check", "--separate-data"], check=True)
        offline = APP / ".data-app-offline" / "exports" / REPORT.name
        subprocess.run([args.node, builder, "export-html", "--project-dir", APP, "--output", offline], check=True)
        with TemporaryDirectory(dir=APP) as temporary:
            candidate = Path(temporary) / REPORT.name
            shutil.copyfile(offline, candidate)
            candidate.replace(REPORT)

    print(REPORT)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
