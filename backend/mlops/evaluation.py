import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional
from loguru import logger
import mlflow

from ragas import evaluate, EvaluationDataset
from ragas.dataset_schema import SingleTurnSample
from ragas.metrics import Faithfulness, AnswerRelevancy, ContextPrecision, ContextRecall
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_ollama import ChatOllama, OllamaEmbeddings

from backend.core.config import settings

@dataclass
class EvalConfig:
    """
    Configuration for an evaluation run.
    Every field can be overridden.
    """
    llm_model : str = field(default_factory = lambda: settings.llm_model)
    embedding_model : str = field(default_factory = lambda: settings.embedding_model)
    chunk_size : int = field(default_factory = lambda: settings.chunk_size)
    chunk_overlap : int = field(default_factory = lambda: settings.chunk_overlap)
    retrieval_top_k : int = field(default_factory = lambda: settings.retrieval_top_k)
    rerank_top_n : int = field(default_factory = lambda: settings.rerank_top_n)
    vision_chunk_size : int = field(default_factory = lambda: settings.vision_chunk_size)
    vision_chunk_overlap : int = field(default_factory = lambda: settings.vision_chunk_overlap)
    testset_path : Path = field(default_factory = lambda: Path("evaluation/testsets/qa_testset.json"))
    run_name: str = "ragas-evaluation"

def load_testset(path: Path) -> List[Dict]:
    """
    Load QA test set from JSON file.
    """
    with open(path) as f:
        return json.load(f)
    
def build_ragas_llm(model: str) -> LangchainLLMWrapper:
    """
    Build a RAGAS-compatible LLM wrapper.
    Use Gemini if model starts with 'gemini', otherwise Ollama.
    """
    
    if model.startswith("gemini"):
        from langchain_google_genai import ChatGoogleGenerativeAI
        llm = ChatGoogleGenerativeAI(
            model = model,
            google_api_key = settings.google_api_key,
        )
    else:
        llm = ChatOllama(
            model = model,
            base_url = settings.ollama_base_url,
            temperature = 0.0 # Deterministic for evaluation
        )
    return LangchainLLMWrapper(llm)

def build_ragas_embeddings(model: str) -> LangchainEmbeddingsWrapper:
    """
    Build RAGAS-compatible embeddings wrapper.
    Use Google embeddings if model starts with 'gemini', otherwise Ollama.
    """

    if model.startswith("gemini"):
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        embeddings = GoogleGenerativeAIEmbeddings(
            model = "models/text-embedding-004",
            google_api_key = settings.google_api_key,
        )
    else:
        embeddings = OllamaEmbeddings(
            model = model,
            base_url = settings.ollama_base_url,
        )
    return LangchainEmbeddingsWrapper(embeddings)

# def compute_answer_similarity(answer: str, reference: str) -> float:
#     """
#     Simple word overlap similarity between answer and reference.
#     Returns a score between 0 and 1.
#     """
#     answer_words = set(answer.lower().split())
#     reference_words = set(reference.lower().split())

#     if not reference_words:
#         return 0.0
    
#     overlap = answer_words.interesection(reference_words)
#     return len(overlap) / len(reference_words)

def run_evaluation(config: EvalConfig = None) -> Dict:
    """
    Run RAGAS evaluation on the test set and log results to MLflow.
    Returns a summary of evaluation metrics.

    RAGAS metrics:
    - Faithfulness: Does the answer contain only information from the retrieved context? Score 0-1. Measures hallucination.
    - Answer Relevancy: Does the answer actually address the question? Score 0-1. Low score = answer is off-topic.
    - Context Precision: Are the retrieved chunks ranked correctly? Are the most relevant ones at the top? Score 0-1.
    - Context Recall: Did we retrieve all information needed to answer the question? Score 0-1.
    """

    if config is None:
        config = EvalConfig()

    testset = load_testset(config.testset_path)
    logger.info(
        f"running RAGAS evaluation on {len(testset)} test cases"
        f"with model = {config.llm_model}"
    )

    # build the RAG pipeline with config overrides
    # import here to avoid circular imports
    from backend.core.generation.chain import query as rag_query

    # collect data for RAGAS
    questions = []
    answers = []
    samples = []

    for i, test_case in enumerate(testset):
        question = test_case["question"]
        reference = test_case["reference_answer"]

        logger.info(f"Evaluating {i+1}/{len(testset)}: {question[:60]}")

        result = rag_query(
            question = question,
            top_k = config.retrieval_top_k,
            top_n = config.rerank_top_n,
            provider = config.llm_model,
            )

        questions.append(question)
        answers.append(result["answer"])
        samples.append(SingleTurnSample(
            user_input = question,
            response = result["answer"],
            retrieved_contexts = [s["preview"] for s in result["sources"]],
            reference = reference,
        ))
    
    # build RAGAS dataset
    ragas_llm = build_ragas_llm(config.llm_model)
    ragas_embeddings = build_ragas_embeddings(config.embedding_model)

    metrics = [
        Faithfulness(llm = ragas_llm),
        AnswerRelevancy(llm = ragas_llm, embeddings = ragas_embeddings),
        ContextPrecision(llm = ragas_llm),
        ContextRecall(llm = ragas_llm),
    ]

    logger.info("Running RAGAS scoring...")

    dataset = EvaluationDataset(samples = samples)
    ragas_result = evaluate(dataset = dataset, metrics = metrics)

    scores = ragas_result.to_pandas()

    avg_faithfulness = float(scores["faithfulness"].mean())
    avg_relevancy = float(scores["answer_relevancy"].mean())
    avg_precision = float(scores["context_precision"].mean())
    avg_recall = float(scores["context_recall"].mean())

    logger.info(
        f"RAGAS scores | "
        f"faithfulness = {avg_faithfulness:.3f} | "
        f"relevancy = {avg_relevancy:.3f} | "
        f"precision = {avg_precision:.3f} | "
        f"recall = {avg_recall:.3f}"
    )

    # log everything to MLflow
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(f"{settings.mlflow_experiment_name}-eval")

    ragas_score = (avg_faithfulness + avg_relevancy + avg_precision + avg_recall) / 4

    with mlflow.start_run(run_name = config.run_name):

        mlflow.log_params({
            "llm_model": config.llm_model,
            "embedding_model": config.embedding_model,
            "chunk_size": config.chunk_size,
            "chunk_overlap": config.chunk_overlap,
            "vision_chunk_size": config.vision_chunk_size,
            "vision_chunk_overlap": config.vision_chunk_overlap,
            "retrieval_top_k": config.retrieval_top_k,
            "rerank_top_n": config.rerank_top_n,
            "num_test_cases": len(testset),
        })

        mlflow.log_metrics({
            "faithfulness": avg_faithfulness,
            "answer_relevancy": avg_relevancy,
            "context_precision": avg_precision,
            "context_recall": avg_recall,
            "ragas_scores": ragas_score,
        })

        # per-question RAGAS scores
        for i, row in scores.iterrows():
            mlflow.log_metrics({
                f"faithfulness_q{i+1}": row["faithfulness"],
                f"relevance_q{i+1}": row["answer_relevancy"],
                f"precision_q{i+1}": row["context_precision"],
                f"recall_q{i+1}": row["context_recall"],
            })

        # questions and answers for human review
        for i, (q, a) in enumerate(zip(questions, answers)):
            mlflow.set_tags({
                f"question_{i+1}": q[:200],
                f"answer_{i+1}": a[:200],
            })

        scores.to_csv("/tmp/ragas_scores.csv", index = False)
        mlflow.log_artifact("/tmp/ragas_scores.csv")

    return {
        "faithfulness": avg_faithfulness,
        "answer_relevancy": avg_relevancy,
        "context_precision": avg_precision,
        "context_recall": avg_recall,
        "ragas_score": ragas_score,
        "num_cases": len(testset),
    }