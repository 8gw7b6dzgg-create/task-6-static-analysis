"""Run the required checks in order and write their unmodified output."""

import argparse
import shlex
import subprocess
from pathlib import Path

CHECKS = (
    ("Black", ["black", "--check", "--diff", "-W", "1", "src", "tests", "scripts"]),
    ("Flake8", ["flake8", "--extend-ignore=CCR001", "src"]),
    (
        "Когнитивная сложность",
        ["flake8", "--select=CCR001", "--max-cognitive-complexity=7", "src"],
    ),
    ("Pyrefly", ["pyrefly", "check", "--config", "pyrefly.toml"]),
    ("Vulture", ["vulture", "src", "vulture_whitelist.py"]),
    ("Bandit", ["bandit", "-r", "src"]),
    ("Pytest", ["python", "-m", "pytest", "-q"]),
)
AUDITS = (
    ("Vulture для тестов", ["vulture", "src", "tests", "vulture_whitelist.py"], 3),
    ("Bandit для тестов", ["bandit", "-r", "tests"], 1),
)


def run_step(report, name, command, expected_findings=None):
    command_line = shlex.join(command)
    print(f"\n=== {name} ===\n{command_line}", flush=True)
    try:
        process = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        output, code = process.stdout, process.returncode
    except FileNotFoundError as error:
        output, code = str(error), 127
    print(output, end="" if output.endswith("\n") else "\n", flush=True)
    if expected_findings is not None:
        note = "Дополнительный анализ, замечания разбираются отдельно.\n\n"
    else:
        note = ""
    report.write(
        f"## {name}\n\nКоманда: `{command_line}`  \n"
        f"Код возврата: **{code}**\n\n{note}````text\n"
        f"{output.rstrip()}\n````\n\n"
    )
    report.flush()
    if expected_findings is not None and code == expected_findings:
        return 0
    return code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=Path("reports/factual.md"))
    args = parser.parse_args()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w", encoding="utf-8") as report:
        report.write("# Статический анализ и pytest\n\n")
        for name, command in CHECKS:
            code = run_step(report, name, command)
            if code:
                report.write("Последующие обязательные проверки не запускались.\n")
                return code
        for name, command, expected_findings in AUDITS:
            code = run_step(report, name, command, expected_findings)
            if code:
                return code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
