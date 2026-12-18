import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory


TOOLS = Path(__file__).resolve().parent
APP = TOOLS.parent
REPORT = APP / "DS593_RAG_Evaluation.html"
PLUGIN_VERSIONS = ("1.2.3-winfix.1", "1.2.3-hosted.2")
RUNTIME_SHA256 = "33feaa25a076ef9f2426cbbfdb90647dd60dafa8730a89066c55ef007b6824a7"


def stage_project(project):
    """Assemble the original plugin layout without modifying the checkout."""
    archive = APP / "dashboard-runtime.zip"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != RUNTIME_SHA256:
        raise SystemExit("Dashboard runtime checksum mismatch. Restore dashboard-runtime.zip from Git.")
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(project)
    shutil.copytree(APP / "src", project / "src", dirs_exist_ok=True)
    (project / "tools").mkdir(exist_ok=True)
    shutil.copyfile(TOOLS / "verify_report.mjs", project / "tools" / "verify_report.mjs")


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
    cache = codex / "plugins/cache/openai-curated-remote/data-analytics"
    plugin = args.plugin_root or next(
        (cache / v for v in PLUGIN_VERSIONS if (cache / v / "output_formats/html/scripts/data-app.mjs").is_file()),
        cache / PLUGIN_VERSIONS[0],
    )
    runtime = plugin.resolve() / "output_formats" / "html"
    builder = runtime / "scripts" / "data-app.mjs"
    if not builder.is_file():
        parser.error("Data Analytics was not found. Pass --plugin-root with its installed location.")
    if not shutil.which(args.node):
        parser.error("Node.js was not found. Pass --node with its executable path.")

    subprocess.run([sys.executable, "-B", TOOLS / "build_snapshot.py", "--check"], check=True)
    with TemporaryDirectory(dir=APP) as temporary:
        project = Path(temporary)
        stage_project(project)
        if args.verify:
            candidate = project / REPORT.name
            command = [args.node, runtime / "finish-report.mjs", "--project-dir", project,
                       "--checks", project / "tools" / "verify_report.mjs", "--evidence-dir", APP / ".worktmp" / "qa",
                       "--output", candidate]
            browser = args.browser or installed_chrome()
            if browser:
                command.extend(["--browser-executable", browser])
            subprocess.run(command, check=True)
        else:
            subprocess.run([args.node, builder, "build", "--project-dir", project, "--check", "--separate-data"], check=True)
            candidate = project / ".data-app-offline" / "exports" / REPORT.name
            subprocess.run([args.node, builder, "export-html", "--project-dir", project, "--output", candidate], check=True)
        candidate.replace(REPORT)

    print(REPORT)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
