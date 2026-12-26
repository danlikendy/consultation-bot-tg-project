"""
Скрипт прогона экспериментов: no-RAG / RAG / hybrid.
Собирает метрики и пишет таблицы в experiments/outputs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Корень проекта
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml
from src.core.config import get_config, load_config
from experiments.evidence import evidence
from src.rag.generator import Generator, NO_CONTEXT_RESPONSE
from src.rag.retriever import Retriever
from src.policy.router import decide_strategy, _classify_risk_simple
from src.core.types import ResponseStrategy


def load_test_questions(path: str | Path) -> list[str]:
    p = Path(path)
    if not p.exists():
        return [
            "Что такое срок исковой давности?",
            "Куда подать жалобу на решение суда?",
            "Какие документы нужны для расторжения договора?",
        ]
    return [line.strip() for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_mode(
    mode_id: str,
    use_retriever: bool,
    require_sources: bool,
    questions: list[str],
    require_attribution: bool = False,
) -> list[dict[str, Any]]:
    """Прогон одного режима (no_rag / with_rag / hybrid)."""
    results = []
    retriever = Retriever() if use_retriever else None
    generator = Generator()

    for q in questions:
        chunks = evidence(q, retriever, require_attribution)
        has_sources = bool(chunks)
        strategy = decide_strategy(
            risk=_classify_risk_simple(q),
            has_sources=has_sources,
            require_sources=require_sources,
            max_risk_for_direct=get_config().policy.max_risk_for_direct_answer,
        )
        if strategy == ResponseStrategy.ESCALATION:
            results.append({
                "question": q,
                "mode": mode_id,
                "strategy": "escalation",
                "has_sources": has_sources,
                "answer_preview": "",
            })
            continue
        if strategy == ResponseStrategy.REFUSAL:
            results.append({
                "question": q,
                "mode": mode_id,
                "strategy": "refusal",
                "has_sources": has_sources,
                "answer_preview": "refusal",
            })
            continue

        answer = generator.generate(q, chunks, require_sources=require_sources)
        results.append({
            "question": q,
            "mode": mode_id,
            "strategy": "refusal" if answer == NO_CONTEXT_RESPONSE else "generated",
            "has_sources": has_sources,
            "answer_preview": answer[:300] if answer else "",
        })
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RAG experiments")
    parser.add_argument("--config", default="experiments/configs/default.yaml", help="Path to experiment config")
    parser.add_argument("--output", default=None, help="Override output dir")
    args = parser.parse_args()

    load_config()
    with open(args.config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    output_dir = Path(args.output or cfg.get("output_dir", "experiments/outputs"))
    output_dir.mkdir(parents=True, exist_ok=True)

    questions = load_test_questions(cfg.get("test_set_path", ""))
    all_results = []

    for mode in cfg.get("modes", []):
        mode_id = mode.get("id", "unknown")
        use_retriever = mode.get("use_retriever", True)
        require_sources = mode.get("require_sources", True)
        rows = run_mode(mode_id, use_retriever, require_sources, questions,
                        require_attribution=mode.get("require_attribution", False))
        all_results.extend(rows)

    out_json = output_dir / f"{cfg.get('experiment_id', 'exp')}_results.json"
    out_json.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")

    # Краткая таблица метрик по режимам
    by_mode: dict[str, dict[str, int]] = {}
    for r in all_results:
        m = r["mode"]
        if m not in by_mode:
            by_mode[m] = {"generated": 0, "refusal": 0, "escalation": 0, "with_sources": 0}
        by_mode[m][r["strategy"]] = by_mode[m].get(r["strategy"], 0) + 1
        if r.get("has_sources"):
            by_mode[m]["with_sources"] += 1

    metrics_path = output_dir / f"{cfg.get('experiment_id', 'exp')}_metrics.json"
    metrics_path.write_text(json.dumps(by_mode, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Results: {out_json}")
    print(f"Metrics: {metrics_path}")
    print("By mode:", by_mode)


if __name__ == "__main__":
    main()
