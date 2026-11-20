#!/usr/bin/env python3
"""newpy - Interactive CLI to scaffold a new Python project.

Creates a project folder with a README, a .gitignore, a requirements.txt and a
main.py, and optionally a virtual environment, a tests/ folder, a git
repository and a GitHub repository (through the GitHub CLI).
"""

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import venv
from dataclasses import dataclass
from pathlib import Path

__version__ = "0.1.0"

# Letters, digits, '-' and '_', starting with a letter or a digit
NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
INVALID_NAME_MESSAGE = (
    "Invalid name: use letters, digits, '-' or '_', starting with a letter or digit."
)

GITIGNORE = """\
# Virtual environment
.venv/

# Python cache
__pycache__/
*.py[cod]

# Tests
.pytest_cache/

# Environment variables
.env

# Editors and OS files
.vscode/
.idea/
.DS_Store
"""

MAIN_TEMPLATE = """\
def main() -> None:
    print("Hello from {name}!")


if __name__ == "__main__":
    main()
"""

TEST_EXAMPLE = """\
def test_example():
    assert 1 + 1 == 2
"""


@dataclass
class Config:
    """All the user's answers, collected before anything is created."""

    name: str
    description: str
    create_venv: bool
    create_tests: bool
    init_git: bool
    create_github_repo: bool
    repo_name: str
    is_public: bool
    github_user: str = ""  # filled in by check_github()


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------


def ask_text(question: str, default: str = "") -> str:
    """Ask for a text answer. Return the default if the user just presses Enter."""
    suffix = f" [{default}]" if default else ""
    answer = input(f"{question}{suffix}: ").strip()
    return answer or default


def ask_yes_no(question: str, default: bool = True) -> bool:
    """Ask a yes/no question until a valid answer is given."""
    hint = "[Y/n]" if default else "[y/N]"
    while True:
        answer = input(f"{question} {hint} ").strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please answer 'y' or 'n'.")


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------


def is_valid_name(name: str) -> bool:
    """Return True if the name is safe for a folder and a GitHub repository."""
    return bool(NAME_PATTERN.match(name))


def ask_project_name(name: str = "") -> str:
    """Ask for a project name until it is valid and its folder does not exist yet.

    If a name was given on the command line, it is checked first.
    """
    while True:
        if not name:
            name = ask_text("Project name")
        if not is_valid_name(name):
            print(INVALID_NAME_MESSAGE)
        elif Path(name).exists():
            print(f"A file or folder named '{name}' already exists here.")
        else:
            return name
        name = ""  # invalid name: ask again


def ask_repo_name(default: str = "") -> str:
    """Ask for a repository name until it is valid."""
    while True:
        repo_name = ask_text("Repository name", default=default)
        if is_valid_name(repo_name):
            return repo_name
        print(INVALID_NAME_MESSAGE)


def collect_config(name_arg: str) -> Config:
    """Ask all the questions and return the answers. Nothing is created here."""
    name = ask_project_name(name_arg)
    description = ask_text("Short description (Enter to skip)")
    create_venv = ask_yes_no("Create a virtual environment (.venv)?")
    create_tests = ask_yes_no("Create a tests/ folder?")
    init_git = ask_yes_no("Initialize git and make a first commit?")

    # GitHub questions only make sense if git is used
    create_github_repo = False
    repo_name = name
    is_public = False
    if init_git:
        create_github_repo = ask_yes_no("Create a GitHub repository and push?")
        if create_github_repo:
            repo_name = ask_repo_name(default=name)
            is_public = ask_yes_no("Make the repository public?", default=False)

    return Config(
        name=name,
        description=description,
        create_venv=create_venv,
        create_tests=create_tests,
        init_git=init_git,
        create_github_repo=create_github_repo,
        repo_name=repo_name,
        is_public=is_public,
    )


# ---------------------------------------------------------------------------
# Checks (before anything is created)
# ---------------------------------------------------------------------------


def run(command: list[str], cwd: Path | None = None, check: bool = False) -> subprocess.CompletedProcess[str]:
    """Run a command quietly and return its result (output is captured)."""
    return subprocess.run(
        command,
        cwd=cwd,
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def check_git(config: Config) -> None:
    """Make sure git is installed and configured, otherwise offer to skip git."""
    if not config.init_git:
        return

    problem = ""
    if shutil.which("git") is None:
        problem = "git is not installed: https://git-scm.com/downloads"
    elif not run(["git", "config", "user.name"]).stdout.strip() or not run(
        ["git", "config", "user.email"]
    ).stdout.strip():
        problem = (
            "git does not know who you are. Run:\n"
            '    git config --global user.name "Your Name"\n'
            '    git config --global user.email "you@example.com"'
        )

    if problem:
        print(f"\n[!] {problem}")
        if not ask_yes_no("Continue without git (and without GitHub)?", default=False):
            sys.exit("Aborted. Nothing was created.")
        config.init_git = False
        config.create_github_repo = False


def check_github(config: Config) -> None:
    """Make sure gh is installed and logged in, and that the repository name is free."""
    if not config.create_github_repo:
        return

    problem = ""
    if shutil.which("gh") is None:
        problem = "The GitHub CLI (gh) is not installed: https://cli.github.com"
    elif run(["gh", "auth", "status"]).returncode != 0:
        problem = "The GitHub CLI is not logged in. Run: gh auth login"

    if problem:
        print(f"\n[!] {problem}")
        if not ask_yes_no("Continue without GitHub?", default=False):
            sys.exit("Aborted. Nothing was created.")
        config.create_github_repo = False
        return

    config.github_user = run(["gh", "api", "user", "--jq", ".login"]).stdout.strip()
    while run(["gh", "repo", "view", f"{config.github_user}/{config.repo_name}"]).returncode == 0:
        print(f"[!] The repository {config.github_user}/{config.repo_name} already exists.")
        config.repo_name = ask_repo_name()


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------


def yes_no(value: bool) -> str:
    """Turn a boolean into 'yes' or 'no' for display."""
    return "yes" if value else "no"


def print_summary(config: Config) -> None:
    """Show every answer so the user can confirm before anything is created."""
    if config.create_github_repo:
        visibility = "public" if config.is_public else "private"
        github = f"{config.github_user}/{config.repo_name} ({visibility})"
    else:
        github = "no"

    print("\n------------------- Summary -------------------")
    print(f"Project     : {config.name}")
    print(f"Location    : {Path(config.name).resolve()}")
    print(f"Description : {config.description or '-'}")
    print(f".venv       : {yes_no(config.create_venv)}")
    print(f"tests/      : {yes_no(config.create_tests)}")
    print(f"git         : {yes_no(config.init_git)}")
    print(f"GitHub      : {github}")
    print("-----------------------------------------------")


# ---------------------------------------------------------------------------
# Creation
# ---------------------------------------------------------------------------


def write_file(path: Path, content: str) -> None:
    """Write a text file in UTF-8 (the default encoding differs on Windows)."""
    path.write_text(content, encoding="utf-8")


def build_readme(config: Config) -> str:
    """Build the README of the new project."""
    lines = [f"# {config.name}", ""]
    if config.description:
        lines += [config.description, ""]
    lines += [
        "## Setup",
        "",
        "```bash",
        "python -m venv .venv",
        r"# Windows:      .venv\Scripts\activate",
        "# Linux/macOS:  source .venv/bin/activate",
        "pip install -r requirements.txt",
        "```",
        "",
        "## Usage",
        "",
        "```bash",
        "python main.py",
        "```",
    ]
    if config.create_tests:
        lines += ["", "## Tests", "", "```bash", "python -m pytest", "```"]
    return "\n".join(lines) + "\n"


def create_files(config: Config, project: Path) -> None:
    """Create the project folder and its files."""
    project.mkdir()
    write_file(project / "README.md", build_readme(config))
    write_file(project / ".gitignore", GITIGNORE)
    write_file(project / "requirements.txt", "pytest\n" if config.create_tests else "")
    write_file(project / "main.py", MAIN_TEMPLATE.format(name=config.name))
    if config.create_tests:
        (project / "tests").mkdir()
        write_file(project / "tests" / "test_example.py", TEST_EXAMPLE)
    print("[ok] Project files created")


def create_virtualenv(project: Path) -> None:
    """Create the .venv folder with pip installed in it."""
    print("[..] Creating the virtual environment (this can take a few seconds)...")
    try:
        venv.create(project / ".venv", with_pip=True)
    except (subprocess.CalledProcessError, OSError) as error:
        print(f"[!] Could not create the virtual environment: {error}")
        print("    On Ubuntu/Debian, install the missing package: sudo apt install python3-venv")
        return
    print("[ok] Virtual environment created")


def init_git_repo(project: Path) -> bool:
    """Create the git repository and the first commit. Return True on success."""
    try:
        run(["git", "init", "-b", "main"], cwd=project, check=True)
        run(["git", "add", "."], cwd=project, check=True)
        run(["git", "commit", "-m", "Initial commit"], cwd=project, check=True)
    except subprocess.CalledProcessError as error:
        print(f"[!] git failed: {error.stderr.strip()}")
        return False
    print("[ok] Git repository initialized with a first commit (branch main)")
    return True


def create_github_repo(config: Config, project: Path) -> None:
    """Create the GitHub repository, link it as 'origin' and push."""
    visibility = "--public" if config.is_public else "--private"
    command = [
        "gh", "repo", "create", config.repo_name, visibility,
        "--source", ".", "--remote", "origin", "--push",
    ]
    if config.description:
        command += ["--description", config.description]

    print("[..] Creating the GitHub repository and pushing...")
    try:
        run(command, cwd=project, check=True)
    except subprocess.CalledProcessError as error:
        print(f"[!] GitHub step failed: {error.stderr.strip()}")
        print("    Your local project is intact. To retry, run this inside the project folder:")
        print(f"    {shlex.join(command)}")
        return
    print(f"[ok] Pushed to https://github.com/{config.github_user}/{config.repo_name}")


def print_next_steps(config: Config) -> None:
    """Tell the user how to start working on the new project."""
    print("\nDone! Next steps:\n")
    print(f"    cd {config.name}")
    if config.create_venv:
        if os.name == "nt":  # Windows
            print(r"    .venv\Scripts\Activate.ps1      (PowerShell)")
            print(r"    .venv\Scripts\activate.bat      (cmd)")
        else:
            print("    source .venv/bin/activate")
        if config.create_tests:
            print("    pip install -r requirements.txt")
    # Outside a venv, Linux and macOS usually only have 'python3'
    python = "python" if config.create_venv or os.name == "nt" else "python3"
    print(f"    {python} main.py\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    """Read the optional project name from the command line."""
    parser = argparse.ArgumentParser(
        prog="newpy",
        description="Scaffold a new Python project interactively.",
    )
    parser.add_argument("name", nargs="?", default="", help="project name (asked if omitted)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args()


def ask_everything(name_arg: str) -> Config:
    """Questions, checks and confirmation. Nothing is created in this phase."""
    config = collect_config(name_arg)
    check_git(config)
    check_github(config)
    print_summary(config)
    if not ask_yes_no("Create the project?"):
        sys.exit("Aborted. Nothing was created.")
    return config


def build_project(config: Config) -> None:
    """Create everything, in order: files, venv, git, GitHub."""
    project = Path(config.name).resolve()
    create_files(config, project)
    if config.create_venv:
        create_virtualenv(project)
    if config.init_git:
        git_ok = init_git_repo(project)
        if git_ok and config.create_github_repo:
            create_github_repo(config, project)
    print_next_steps(config)


def main() -> None:
    args = parse_args()

    try:
        config = ask_everything(args.name)
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nAborted. Nothing was created.")

    try:
        build_project(config)
    except KeyboardInterrupt:
        sys.exit(f"\nInterrupted: the project '{config.name}' may be incomplete.")


if __name__ == "__main__":
    main()