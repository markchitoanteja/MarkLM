
import re
import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer


# ==========================================
# CONFIGURATION
# ==========================================

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

DATASET_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "raw"
    / "kuya_mark_wifi_faq_dataset.txt"
)

SEMANTIC_WEIGHT = 0.60
WORD_WEIGHT = 0.25
CHAR_WEIGHT = 0.15


# ==========================================
# SEARCH TERM EXPANSION
# ==========================================

SYNONYMS = {
    "fix": "repair",
    "fixed": "repair",
    "fixing": "repair",
    "broken": "repair problem",
    "damage": "repair",
    "damaged": "repair",
    "notebook": "laptop",
    "notebooks": "laptops",
    "computer": "computer laptop",
    "computers": "computer laptops",
    "pc": "computer",
    "pcs": "computers",
    "wifi": "wireless network",
    "wi-fi": "wireless network",
    "internet connection": "internet connectivity",
    "brownout": "power outage",
    "brownouts": "power outages",
    "payment": "pay",
    "payments": "pay",
    "packages": "plans",
    "package": "plan",
}


def expand_query(text):

    text = text.lower()

    for original, replacement in SYNONYMS.items():

        pattern = r"\b" + re.escape(original) + r"\b"

        text = re.sub(
            pattern,
            replacement,
            text
        )

    return text


# ==========================================
# FAQ SEARCH ENGINE
# ==========================================

class CompanySemanticSearch:

    def __init__(self):

        print("Loading FAQ dataset...")

        self.faqs = self.load_faqs()

        if not self.faqs:
            raise ValueError("No FAQ records found.")

        print(f"Loaded FAQs: {len(self.faqs)}")

        # Use both FAQ question and answer.
        self.documents = [
            expand_query(
                faq["question"] + " " + faq["answer"]
            )
            for faq in self.faqs
        ]

        print("\nLoading semantic model...")

        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        print("\nGenerating semantic embeddings...")

        self.semantic_embeddings = self.model.encode(
            self.documents,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        print("\nBuilding word index...")

        self.word_vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True
        )

        self.word_matrix = self.word_vectorizer.fit_transform(
            self.documents
        )

        print("Building character index...")

        self.char_vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            max_features=100000
        )

        self.char_matrix = self.char_vectorizer.fit_transform(
            self.documents
        )

        print("\nHybrid search engine ready.")

    # ======================================
    # LOAD DATASET
    # ======================================

    def load_faqs(self):

        if not DATASET_PATH.exists():

            raise FileNotFoundError(
                f"Dataset not found: {DATASET_PATH}"
            )

        content = DATASET_PATH.read_text(
            encoding="utf-8-sig"
        )

        blocks = re.split(
            r"\n\s*\n",
            content
        )

        records = []

        for block in blocks:

            block = block.strip()

            if not block:
                continue

            match = re.search(
                r"Q:\s*(.*?)\s*A:\s*(.*)",
                block,
                flags=re.DOTALL | re.IGNORECASE
            )

            if not match:
                continue

            question = match.group(1).strip()
            answer = match.group(2).strip()

            if question and answer:

                records.append({
                    "question": question,
                    "answer": answer
                })

        return records

    # ======================================
    # SEARCH
    # ======================================

    def search(self, query, top_k=5):

        if not query or not query.strip():
            return []

        expanded_query = expand_query(query)

        # 1. Semantic similarity

        query_embedding = self.model.encode(
            [expanded_query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )[0]

        semantic_scores = np.dot(
            self.semantic_embeddings,
            query_embedding
        )

        semantic_scores = np.clip(
            semantic_scores,
            0,
            1
        )

        # 2. Word similarity

        query_word = self.word_vectorizer.transform(
            [expanded_query]
        )

        word_scores = (
            self.word_matrix @ query_word.T
        ).toarray().flatten()

        # 3. Character similarity

        query_char = self.char_vectorizer.transform(
            [expanded_query]
        )

        char_scores = (
            self.char_matrix @ query_char.T
        ).toarray().flatten()

        # 4. Weighted hybrid score

        final_scores = (
            SEMANTIC_WEIGHT * semantic_scores
            + WORD_WEIGHT * word_scores
            + CHAR_WEIGHT * char_scores
        )

        best_indices = np.argsort(
            final_scores
        )[::-1][:top_k]

        results = []

        for index in best_indices:

            faq = self.faqs[index]

            results.append({

                "question": faq["question"],

                "answer": faq["answer"],

                "score": float(final_scores[index]),

                "semantic_score": float(
                    semantic_scores[index]
                ),

                "word_score": float(
                    word_scores[index]
                ),

                "char_score": float(
                    char_scores[index]
                )
            })

        return results


# ==========================================
# INTERACTIVE TEST
# ==========================================

def main():

    print("=" * 60)
    print("MARKLM - HYBRID SEMANTIC SEARCH")
    print("=" * 60)

    start_time = time.time()

    search_engine = CompanySemanticSearch()

    initialization_time = time.time() - start_time

    print("\n" + "=" * 60)
    print("HYBRID SEARCH READY")
    print(
        f"Initialization: {initialization_time:.2f} seconds"
    )
    print("=" * 60)

    while True:

        try:

            query = input("\nCustomer: ").strip()

            if query.lower() in ["exit", "quit"]:

                print("\nSearch test terminated.")
                break

            if not query:
                continue

            start_time = time.time()

            results = search_engine.search(
                query,
                top_k=5
            )

            elapsed_time = time.time() - start_time

            print("\nTOP MATCHES")
            print("=" * 60)

            for rank, result in enumerate(results, start=1):

                print(f"\nRANK: {rank}")

                print(
                    f"FINAL SCORE: {result['score']:.4f}"
                )

                print(
                    f"Semantic: {result['semantic_score']:.4f}"
                )

                print(
                    f"Word: {result['word_score']:.4f}"
                )

                print(
                    f"Character: {result['char_score']:.4f}"
                )

                print(f"\nQuestion: {result['question']}")

                print(f"Answer: {result['answer']}")

                print("-" * 60)

            print(
                f"\nSearch time: {elapsed_time:.4f} seconds"
            )

        except KeyboardInterrupt:

            print("\n\nSearch test terminated.")
            break


if __name__ == "__main__":
    main()
