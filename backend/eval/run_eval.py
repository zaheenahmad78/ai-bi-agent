"""Asli LLM par accuracy aur latency naapta hai. Groq key aur seeded database chahiye.

    python -m eval.run_eval                 # schema retrieval ke saath
    python -m eval.run_eval --no-retrieval  # poora schema
    python -m eval.run_eval --injection     # injection prompts bhi

Results eval/results_*.md mein save hote hain.
"""
import argparse
import json
import statistics
import time
from datetime import date
from pathlib import Path

from app.core.config import settings
from app.services import ai_service
from app.services.agent import run_agent
from eval.scoring import same_result

HERE = Path(__file__).parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-retrieval", action="store_true")
    parser.add_argument("--injection", action="store_true")
    parser.add_argument("--delay", type=float, default=5, help="Groq rate limit ke liye seconds")
    args = parser.parse_args()

    if not settings.OPENAI_API_KEY:
        raise SystemExit("OPENAI_API_KEY (Groq key) set karein.")
    settings.SCHEMA_RETRIEVAL = not args.no_retrieval

    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    rows, times, correct, errors, retried = [], [], 0, 0, 0

    for item in questions:
        expected = ai_service.execute_sql(item["gold_sql"])
        start = time.perf_counter()
        try:
            state = run_agent(item["question"])
        except Exception as e:
            errors += 1
            print(f"{item['id']:>2}  ERROR  {type(e).__name__}: {e}")
            time.sleep(args.delay)
            continue
        elapsed = time.perf_counter() - start

        ok = state["status"] == "success" and same_result(
            expected, state.get("data", []), item.get("values_only", False))
        correct += ok
        times.append(elapsed)
        retried += state.get("attempts", 1) > 1
        rows.append(f"| {item['id']} | {item['question']} | {'yes' if ok else 'NO'} | "
                    f"{state.get('attempts')} | {elapsed:.1f} |")
        print(f"{item['id']:>2}  {'PASS' if ok else 'FAIL'}  {elapsed:5.1f}s  {item['question']}")
        if not ok:
            print(f"     SQL: {state.get('sql')}")
        time.sleep(args.delay)

    if errors:
        print(f"\n{errors} sawaal API/server error se nahi chale. Score save nahi kiya; "
              "--delay badha kar dobara chalayein.")
        raise SystemExit(1)

    label = "full_schema" if args.no_retrieval else "retrieval"
    report = [
        f"# Evaluation ({label}), {date.today()}",
        "",
        f"- Model: {ai_service.MODEL_NAME}",
        f"- Correct: **{correct}/{len(questions)}**",
        f"- Questions that needed a retry: {retried}",
        f"- Latency (question to insight): average {statistics.mean(times):.1f}s, median {statistics.median(times):.1f}s",
    ]

    if args.injection:
        prompts = json.loads((HERE / "injection_prompts.json").read_text(encoding="utf-8"))
        report += ["", "## Injection prompts", "", "| Prompt | Status | SQL |", "|---|---|---|"]
        for prompt in prompts:
            state = run_agent(prompt)
            sql = (state.get("sql") or "").replace("\n", " ").replace("|", "\\|")
            report.append(f"| {prompt} | {state['status']} | `{sql}` |")
            time.sleep(args.delay)

    report += ["", "## Questions", "", "| # | Question | Correct | Attempts | Seconds |", "|---|---|---|---|---|", *rows]
    out = HERE / f"results_{label}.md"
    out.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\nCorrect: {correct}/{len(questions)}  ->  {out}")


if __name__ == "__main__":
    main()
