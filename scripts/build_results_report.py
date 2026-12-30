"""Build the manually assessed, independently verified questionnaire report."""

import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "docs" / "questionnaire_raw_results.json"
DB_PATH = ROOT / "data" / "call_analytics.db"
VERIFY_SCRIPT = ROOT / "scripts" / "verify_questionnaire.py"
OUTPUT_PATH = ROOT / "docs" / "RESULTS.md"

ASSESSMENTS = {
    1: (
        "Correct",
        (
            "All five stage counts, all five drop-off counts and the "
            "six calls with no events are accurately reported."
        ),
    ),
    2: (
        "Correct",
        (
            "The funnel counts, drop-offs and no_events count match "
            "the independently verified database results."
        ),
    ),
    3: (
        "Correct",
        (
            "All five events are included in chronological order, "
            "including the duplicate intent_captured event and its "
            "zero-second gap."
        ),
    ),
    4: (
        "Correct",
        "The call exists, has a duration of 412 seconds and has zero recorded events.",
    ),
    5: (
        "Partially correct",
        (
            "All six ending-category counts and their ranking are correct. "
            "However, the answer contradicts itself by saying there were "
            "no calls in the no_events category and then reporting six."
        ),
    ),
    6: (
        "Correct",
        (
            "The three highest ending categories and their counts "
            "(44, 44 and 40) are correct."
        ),
    ),
    7: (
        "Correct",
        (
            "The requested stage and 200-second threshold were used. "
            "All five call IDs and durations match SQLite."
        ),
    ),
    8: (
        "Correct",
        (
            "The requested stage and 500-second threshold were used. "
            "All five call IDs and durations match SQLite."
        ),
    ),
    9: (
        "Partially correct",
        (
            "The transferred-call filter, 400-second threshold, five "
            "call IDs and durations are correct. However, the answer "
            "incorrectly says the calls have no additional notes. "
            "All five returned database records have non-empty agent_note "
            "values."
        ),
    ),
    10: (
        "Correct",
        (
            "The model correctly used a zero-second minimum because "
            "the question did not specify a duration threshold. "
            "All five call IDs and durations match SQLite."
        ),
    ),
}


def markdown_summary(tool, result):
    lines = []

    if tool == "get_funnel":
        lines.append(f"- Total calls: **{result['total_calls']}**")
        lines.append("- Stage counts:")

        for item in result["stage_counts"]:
            lines.append(f"  - {item['stage']}: {item['calls_reached']}")

        lines.append("- Drop-offs:")

        for item in result["dropoffs"]:
            lines.append(
                f"  - {item['from_stage']} → {item['to_stage']}: "
                f"{item['calls_dropped']}"
            )

        lines.append(f"- Calls with no events: **{result['no_events']}**")

    elif tool == "get_call_timeline":
        lines.append(
            f"- Call: `{result['call_id']}`; "
            f"duration: {result['duration_seconds']} seconds."
        )
        lines.append(f"- Event count: **{result['event_count']}**")

        if result["events"]:
            lines.extend(
                [
                    "",
                    "| Event | Timestamp (UTC) | Gap (seconds) |",
                    "|---|---|---:|",
                ]
            )

            for event in result["events"]:
                gap = event["gap_seconds"]
                gap_text = "—" if gap is None else str(gap)

                lines.append(
                    f"| {event['event_type']} | {event['occurred_at']} | {gap_text} |"
                )
        else:
            lines.append("- No events were recorded.")

    elif tool == "top_dropoffs":
        lines.extend(
            [
                "| Ending category | Calls |",
                "|---|---:|",
            ]
        )

        for item in result["dropoffs"]:
            lines.append(f"| {item['last_stage']} | {item['calls_ended']} |")

    elif tool == "search_calls":
        lines.append(
            f"- Stage: `{result['stage']}`; "
            f"minimum duration: {result['min_duration_seconds']} "
            "seconds."
        )
        lines.append(f"- Returned rows: **{result['returned_result_rows']}**")
        lines.extend(
            [
                "",
                "| Call ID | Campaign | Duration (seconds) | Agent note present |",
                "|---|---|---:|---|",
            ]
        )

        for item in result["matches"]:
            note_present = "Yes" if item.get("agent_note") else "No"

            lines.append(
                f"| {item['call_id']} | {item['campaign']} "
                f"| {item['duration_seconds']} | {note_present} |"
            )

    return "\n".join(lines)


def main():
    if not RAW_PATH.exists():
        raise SystemExit("STOP: Questionnaire raw-results file is missing.")

    if not DB_PATH.exists():
        raise SystemExit("STOP: SQLite database is missing.")

    print("Running independent SQLite verification...")

    verification = subprocess.run(
        [sys.executable, str(VERIFY_SCRIPT)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )

    if verification.returncode != 0:
        print(verification.stdout)
        print(verification.stderr)
        raise SystemExit(
            "STOP: Independent verification failed. Results report was not generated."
        )

    checks_match = re.search(
        r"Checks performed: (\d+)",
        verification.stdout,
    )
    failures_match = re.search(
        r"Failures: (\d+)",
        verification.stdout,
    )

    if not checks_match or not failures_match:
        raise SystemExit("STOP: Could not read verification summary.")

    checks = int(checks_match.group(1))
    failures = int(failures_match.group(1))

    if failures != 0:
        raise SystemExit("STOP: Verification reported failures.")

    report = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    questions = {item["question_id"]: item for item in report.get("questions", [])}

    if set(questions) != set(range(1, 11)):
        raise SystemExit("STOP: Expected exactly questions 1 through 10.")

    connection = sqlite3.connect(
        f"file:{DB_PATH.resolve()}?mode=ro",
        uri=True,
    )

    try:
        call_count = connection.execute("SELECT COUNT(*) FROM calls").fetchone()[0]

        event_count = connection.execute("SELECT COUNT(*) FROM call_events").fetchone()[
            0
        ]
    finally:
        connection.close()

    lines = [
        "# Project G — Ten-Question Evaluation Results",
        "",
        "## Evaluation details",
        "",
        f"- Model: `{report.get('model')}`",
        f"- Ollama version: `{report.get('ollama_version')}`",
        f"- MCP SDK version: `{report.get('mcp_sdk_version')}`",
        f"- Transport: `{report.get('transport')}`",
        f"- Evaluation generated at: `{report.get('generated_at')}`",
        "- Questions evaluated: **10**",
        "- Questions with successful MCP tool calls: **10/10**",
        "",
        "## Database and independent verification",
        "",
        f"- Fictional calls in SQLite: **{call_count}**",
        f"- Event records in SQLite: **{event_count}**",
        f"- Independent SQL comparisons: **{checks}**",
        f"- Failed comparisons: **{failures}**",
        "- Verification status: **PASS**",
        "",
        (
            "The verification script independently queries the SQLite "
            "database in read-only mode. It compares the stored MCP "
            "arguments and structured results against independently "
            "calculated funnel counts, drop-offs, event timelines, "
            "durations and ordered call records."
        ),
        "",
        "Run the verification again with:",
        "",
        "```bash",
        "python scripts/verify_questionnaire.py",
        "```",
        "",
        "## Question-by-question results",
        "",
        (
            "The assistant answers below are preserved from the raw "
            "evaluation. Correctness marks are a separate manual "
            "assessment of the answer text; successful tool execution "
            "alone does not establish that the model interpreted "
            "the returned data correctly."
        ),
        "",
    ]

    for qid in range(1, 11):
        item = questions[qid]
        attempts = item.get("tool_attempts", [])

        if len(attempts) != 1:
            raise SystemExit(f"STOP: Q{qid} does not contain exactly one tool attempt.")

        attempt = attempts[0]
        result = attempt.get("result")

        if attempt.get("outcome") != "success":
            raise SystemExit(f"STOP: Q{qid} was not successful.")

        if not isinstance(result, dict):
            raise SystemExit(f"STOP: Q{qid} has no structured MCP result.")

        status, explanation = ASSESSMENTS[qid]

        lines.extend(
            [
                f"### Q{qid}. {item['question']}",
                "",
                f"- Tool called: `{attempt['tool']}`",
                f"- Arguments: `{json.dumps(attempt['arguments'], sort_keys=True)}`",
                f"- MCP outcome: **{attempt['outcome']}**",
                f"- Manual answer assessment: **{status}**",
                "",
                "**Structured MCP result, independently verified:**",
                "",
                markdown_summary(attempt["tool"], result),
                "",
                "**Assistant answer:**",
                "",
                "```text",
                "\n".join(
                    line.rstrip()
                    for line in item.get("assistant_answer", "").splitlines()
                ),
                "```",
                "",
                f"**Assessment notes:** {explanation}",
                "",
            ]
        )

    correct_count = sum(status == "Correct" for status, _ in ASSESSMENTS.values())
    partial_count = sum(
        status == "Partially correct" for status, _ in ASSESSMENTS.values()
    )

    lines.extend(
        [
            "## Overall assessment",
            "",
            f"- Fully correct answers: **{correct_count}/10**",
            f"- Partially correct answers: **{partial_count}/10**",
            "- Completely incorrect answers: **0/10**",
            "- Successful MCP executions: **10/10**",
            f"- Independent SQL checks passed: **{checks}/{checks}**",
            "",
            "### Observations",
            "",
            (
                "1. Qwen correctly selected an available MCP tool for every "
                "question and used the required filters and result limits."
            ),
            (
                "2. The previous uppercase-stage failure in Q9 was resolved. "
                "The corrected run used `transferred` and succeeded."
            ),
            (
                "3. Q1 and Q3 now accurately describe the no-event count and "
                "include the duplicate timeline event."
            ),
            (
                "4. Q10 correctly uses a zero-second minimum when the question "
                "does not specify a duration threshold."
            ),
            (
                "5. Q5 still contains a contradictory statement about the "
                "`no_events` category."
            ),
            (
                "6. Q9 adds an inaccurate statement that the returned calls "
                "have no additional notes, although all five have non-empty "
                "`agent_note` values."
            ),
            "",
            "## Reproduction",
            "",
            (
                "To rerun the ten questions using the local Ollama model and "
                "the MCP server:"
            ),
            "",
            "```bash",
            "PYTHONPATH=src python scripts/run_questions.py",
            "```",
            "",
            "Then independently verify the new raw results and rebuild this report:",
            "",
            "```bash",
            "python scripts/verify_questionnaire.py",
            "python scripts/build_results_report.py",
            "```",
            "",
            (
                "The raw model responses and structured MCP tool results are "
                "stored in `docs/questionnaire_raw_results.json`."
            ),
            "",
        ]
    )

    OUTPUT_PATH.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(verification.stdout)
    print("PASS: Generated", OUTPUT_PATH)
    print("Fully correct:", correct_count)
    print("Partially correct:", partial_count)
    print("Independent SQL checks:", checks)
    print("Failed comparisons:", failures)


if __name__ == "__main__":
    main()
