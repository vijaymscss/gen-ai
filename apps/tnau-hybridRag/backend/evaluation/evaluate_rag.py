
import argparse

from deepeval.evaluate import AsyncConfig
from deepeval import evaluate
from deepeval.test_case import LLMTestCase

from deepeval.metrics import (
    AnswerRelevancyMetric,
    FaithfulnessMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric
)

from app.config import DEEPEVAL_MODEL, OPENAI_MODEL
from app.llm import generate_grounded_answer
from rag.unified_retriever import UnifiedRetriever
from evaluation.test_dataset import TEST_DATASET, SEARCH_MODES


EVAL_MODEL = DEEPEVAL_MODEL


def generate_answer(question, context):
    return generate_grounded_answer(
        question=question,
        context=context,
        model=OPENAI_MODEL,
    )



def create_metrics():

    return [
        AnswerRelevancyMetric(
            threshold=0.5,
            model=EVAL_MODEL,
            include_reason=True,
            async_mode=False
        ),

        FaithfulnessMetric(
            threshold=0.5,
            model=EVAL_MODEL,
            include_reason=True,
            async_mode=False
        ),

        ContextualPrecisionMetric(
            threshold=0.5,
            model=EVAL_MODEL,
            include_reason=True,
            async_mode=False
        ),

        ContextualRecallMetric(
            threshold=0.5,
            model=EVAL_MODEL,
            include_reason=True,
            async_mode=False
        ),

        ContextualRelevancyMetric(
            threshold=0.5,
            model=EVAL_MODEL,
            include_reason=True,
            async_mode=False
        )
    ]



def run_evaluation(
    retriever,
    search_mode,
    dataset
):

    print("\n" + "=" * 70)
    print(f"EVALUATING SEARCH MODE: {search_mode.upper()}")
    print("=" * 70)

    test_cases = []

    for index, item in enumerate(dataset, start=1):

        question = item["question"]
        expected_answer = item["expected_answer"]

        print(
            f"\n[{index}/{len(dataset)}] "
            f"Question: {question}"
        )

        # Retrieve context
        results = retriever.search(
            query=question,
            search_mode=search_mode,
            top_k=5
        )

        retrieval_context = [
            result["text"]
            for result in results
            if result.get("text")
        ]

        # Handle empty retrieval
        if not retrieval_context:

            actual_output = (
                "I couldn't find relevant information "
                "in the TNAU knowledge base."
            )

            retrieval_context = [
                "No relevant information was retrieved."
            ]

        else:

            context = "\n\n".join(retrieval_context)

            # Generate answer
            actual_output = generate_answer(
                question,
                context
            )

        print(f"Retrieved documents: {len(results)}")
        print(f"Generated answer: {actual_output[:250]}...")

        # Create DeepEval test case
        test_case = LLMTestCase(
            input=question,
            actual_output=actual_output,
            expected_output=expected_answer,
            retrieval_context=retrieval_context
        )

        test_cases.append(test_case)

    # Run DeepEval metrics
    metrics = create_metrics()

    print(f"\nRunning DeepEval for {search_mode}...")

    evaluation_result = evaluate(
        test_cases=test_cases,
        metrics=metrics,
        async_config=AsyncConfig(
            run_async=False
        )
    )
    print(f"\nCompleted evaluation: {search_mode.upper()}")

    return evaluation_result


def main():

    parser = argparse.ArgumentParser(
        description="Evaluate TNAU Hybrid RAG using DeepEval"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Number of questions to evaluate"
    )

    parser.add_argument(
        "--mode",
        choices=SEARCH_MODES,
        default=None,
        help="Evaluate only one search mode"
    )

    args = parser.parse_args()

    dataset = TEST_DATASET

    if args.limit is not None:
        if args.limit < 1:
            parser.error("--limit must be at least 1")

        dataset = dataset[:args.limit]

    modes = (
        [args.mode]
        if args.mode
        else SEARCH_MODES
    )

    retriever = UnifiedRetriever()

    try:

        print("\nTNAU HYBRID RAG - DEEPEVAL")
        print(f"Questions: {len(dataset)}")
        print(f"Search modes: {modes}")
        print(f"Generation model: {OPENAI_MODEL}")
        print(f"Evaluation model: {EVAL_MODEL}")

        for mode in modes:
            run_evaluation(
                retriever,
                mode,
                dataset
            )

        print("\nAll evaluations completed!")

    finally:
        retriever.close()


if __name__ == "__main__":
    main()
