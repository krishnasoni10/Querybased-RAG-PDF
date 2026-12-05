import logging
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.rag_service import get_rag
from config import EVAL_DATASET_PATH, EVAL_RESULTS_PATH
from src.dataset_generator import DatasetGenerator
from src.evaluator import RAGEvaluator

logger = logging.getLogger("docinsight.evaluation_service")


def run_evaluation() -> Dict[str, Any]:
    try:
        rag = get_rag()
        generator = DatasetGenerator(
            vector_store=rag.vector_store,
            llm=rag.llm,
            rag_system=rag,
        )
        dataset = generator.generate(num_questions=5, save_path=EVAL_DATASET_PATH)

        samples: List[Dict[str, Any]] = []
        for item in dataset:
            result = rag.ask(item["question"])
            samples.append({
                "question": item["question"],
                "answer": result["answer"],
                "contexts": item.get("contexts") or [d["content"] for d in result.get("chunks", [])],
                "ground_truth": item["ground_truth"],
            })

        evaluator = RAGEvaluator()
        results = evaluator.evaluate(samples, save_path=EVAL_RESULTS_PATH)

        return {
            "status": "success",
            "dataset_size": len(samples),
            "results": results,
        }
    except Exception as exc:
        logger.exception("Evaluation failed")
        raise RuntimeError(f"Evaluation failed: {exc}") from exc


def get_metrics() -> Dict[str, Any]:
    try:
        return RAGEvaluator.load(EVAL_RESULTS_PATH) or {"aggregate": {}, "per_sample": [], "num_samples": 0}
    except Exception as exc:
        logger.exception("Failed to load metrics")
        raise RuntimeError(f"Failed to load metrics: {exc}") from exc
