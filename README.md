# newpy

Interactive CLI to scaffold a new Python project: virtual environment, tests, git and GitHub repo in one command.

Works on Windows, Linux and macOS. No dependencies, only the Python standard library.

## What it does

`newpy` asks a few questions, shows a summary, and creates nothing until you confirm:

- a project folder with `README.md`, `.gitignore`, `requirements.txt` and `main.py`
- a virtual environment (`.venv`), optional
- a `tests/` folder with an example test, optional
- a git repository with a first commit on `main`, optional
- a GitHub repository (private or public), linked and pushed, optional

Before creating anything, it checks that git is configured, that the GitHub CLI is logged in and that the repository name is still free.

## Requirements

- Python 3.10+
- [pipx](https://pipx.pypa.io) to install the command
- [git](https://git-scm.com/downloads) for the git step
- [GitHub CLI](https://cli.github.com), logged in with `gh auth login`, for the GitHub step
- On Ubuntu/Debian: `sudo apt install python3-venv`

## Installation

1. Install pipx (once), then restart your terminal:

   | System        | Commands                                                             |
   |---------------|----------------------------------------------------------------------|
   | Windows       | `python -m pip install --user pipx` then `python -m pipx ensurepath` |
   | macOS         | `brew install pipx` then `pipx ensurepath`                           |
   | Ubuntu/Debian | `sudo apt install pipx` then `pipx ensurepath`                       |

2. Clone the repository and install `newpy`:

   ```bash
   git clone https://github.com/GhilesDjennad/newpy.git
   cd newpy
   pipx install --editable .
   ```

   Thanks to `--editable`, any change to `newpy.py` (or a `git pull`) is used right away, without reinstalling.

## Usage

Run it from the folder where the new project should be created:

```bash
newpy            # asks for the project name
newpy my-app     # skips the name question
```

Example session:

```text
Project name: my-app
Short description (Enter to skip): A small demo app
Create a virtual environment (.venv)? [Y/n]
Create a tests/ folder? [Y/n]
Initialize git and make a first commit? [Y/n]
Create a GitHub repository and push? [Y/n]
Repository name [my-app]:
Make the repository public? [y/N]

------------------- Summary -------------------
Project     : my-app
Location    : D:\DEV\my-app
Description : A small demo app
.venv       : yes
tests/      : yes
git         : yes
GitHub      : GhilesDjennad/my-app (private)
-----------------------------------------------
Create the project? [Y/n]
[ok] Project files created
[..] Creating the virtual environment (this can take a few seconds)...
[ok] Virtual environment created
[ok] Git repository initialized with a first commit (branch main)
[..] Creating the GitHub repository and pushing...
[ok] Pushed to https://github.com/GhilesDjennad/my-app
```

Press Enter to accept the default (the capital letter, or the value in brackets). Ctrl+C during the questions stops everything cleanly.

Other options:

```bash
newpy --help
newpy --version
```

## Generated project

```text
my-app/
├── .venv/
├── .gitignore
├── README.md
├── requirements.txt
├── main.py
└── tests/
    └── test_example.py
```

## Troubleshooting

- **PowerShell refuses to run `Activate.ps1`**: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- **`ensurepip is not available` on Ubuntu**: run `sudo apt install python3-venv`.
- **`newpy` command not found**: run `pipx ensurepath`, then restart your terminal.

## Uninstall

```bash
pipx uninstall newpy
```

## License

MIT, see [LICENSE](LICENSE).