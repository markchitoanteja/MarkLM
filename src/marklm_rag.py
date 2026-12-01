
import ollama

from company_semantic_search import CompanySemanticSearch

# ==========================================
# CONFIGURATION
# ==========================================

MODEL_NAME = "qwen3:0.6b"

MAX_TOKENS = 180
CONTEXT_SIZE = 2048
CPU_THREADS = 4

# Experimental threshold. We will calibrate this
# using relevant and unrelated test questions.
MIN_RETRIEVAL_SCORE = 0.38


# ==========================================
# SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are MarkLM, the official AI customer-support
assistant for Kuya Mark Wi-Fi.

Your task is to answer customer questions using
the supplied company knowledge.

STRICT RULES:

1. Use only the supplied company information
   when answering questions about Kuya Mark Wi-Fi.

2. Never invent prices, payment methods, plans,
   service availability, policies, or guarantees.

3. If the supplied information says something
   is unconfirmed, clearly communicate that.

4. Do not change numerical values, prices,
   internet speeds, or durations.

5. Do not claim that a service is available
   unless the supplied information confirms it.

6. If the information does not answer the
   customer's question, say that the information
   is not currently available and recommend
   contacting Kuya Mark Wi-Fi.

7. Communicate naturally and professionally.

8. Use simple English. You may understand
   Filipino and Taglish questions.

9. Keep answers concise and helpful.

10. Do not mention embeddings, similarity scores,
    retrieval systems, or internal technical processes.

The retrieved FAQ is your factual reference.
Do not add unsupported details.
"""


# ==========================================
# MARKLM RAG ENGINE
# ==========================================

class MarkLM:

    def __init__(self):

        print("Initializing MarkLM...")

        self.search_engine = CompanySemanticSearch()

        print("\nChecking Ollama model...")

        models = ollama.list()

        available_models = [
            model.model for model in models.models
        ]

        if not any(
            name.split(":")[0] == MODEL_NAME.split(":")[0]
            and name == MODEL_NAME
            for name in available_models
        ):
            raise RuntimeError(
                f"Model {MODEL_NAME} is not available. "
                f"Run: ollama pull {MODEL_NAME}"
            )

        print("\nMarkLM RAG engine is ready.")

    # ======================================
    # GENERATE RESPONSE
    # ======================================

    def generate_response(self, question, faq):

        context = f"""
OFFICIAL COMPANY FAQ

Question:
{faq['question']}

Verified answer:
{faq['answer']}
"""

        response = ollama.chat(

            model=MODEL_NAME,

            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": f"""
Company information:

{context}

Customer question:
{question}

Answer the customer using only the company
information provided above.
"""
                }
            ],

            think=False,

            stream=False,

            options={
                "temperature": 0.2,
                "num_predict": MAX_TOKENS,
                "num_ctx": CONTEXT_SIZE,
                "num_thread": CPU_THREADS
            }
        )

        message = response.get("message", {})

        answer = message.get("content", "").strip()

        if not answer:
            answer = (
                "I'm sorry, but I couldn't generate "
                "a reliable answer. Please contact "
                "Kuya Mark Wi-Fi directly."
            )

        return answer

    # ======================================
    # ASK MARKLM
    # ======================================

    def ask(self, question):

        question = question.strip()

        if not question:
            return {
                "success": False,
                "answer": "Please enter a question."
            }

        # Search company knowledge.
        results = self.search_engine.search(
            question,
            top_k=1
        )

        if not results:

            return {
                "success": True,
                "answer": (
                    "I'm sorry, but I couldn't find "
                    "relevant information in the "
                    "Kuya Mark Wi-Fi knowledge base. "
                    "Please contact us directly for assistance."
                ),
                "matched": False
            }

        best_match = results[0]

        score = best_match["score"]

        # Reject weak matches.
        if score < MIN_RETRIEVAL_SCORE:

            return {
                "success": True,
                "answer": (
                    "I'm sorry, but I don't have "
                    "reliable information to answer "
                    "that question. Please contact "
                    "Kuya Mark Wi-Fi directly for assistance."
                ),
                "matched": False,
                "score": score
            }

        # Generate an answer using retrieved information.
        answer = self.generate_response(
            question,
            best_match
        )

        return {
            "success": True,
            "answer": answer,
            "matched": True,
            "matched_question": best_match["question"],
            "score": score
        }


# ==========================================
# INTERACTIVE TEST
# ==========================================

def main():

    print("=" * 60)
    print("MARKLM - RETRIEVAL AUGMENTED GENERATION")
    print("=" * 60)

    marklm = MarkLM()

    print("\n" + "=" * 60)
    print("MARKLM IS READY")
    print("Type 'exit' to stop.")
    print("=" * 60)

    while True:

        try:

            question = input("\nCustomer: ").strip()

            if question.lower() in ["exit", "quit"]:

                print("\nMarkLM: Goodbye!")
                break

            if not question:
                continue

            print("\nMarkLM: Thinking...")

            result = marklm.ask(question)

            print("\nMarkLM:")
            print(result["answer"])

            print("\n" + "-" * 60)

            if result.get("matched"):

                print(
                    "Retrieved FAQ:",
                    result["matched_question"]
                )

                print(
                    "Similarity:",
                    f"{result['score']:.4f}"
                )

            elif "score" in result:

                print(
                    "Best similarity:",
                    f"{result['score']:.4f}"
                )

                print("No reliable match accepted.")

            else:

                print("No matching FAQ found.")

            print("-" * 60)

        except KeyboardInterrupt:

            print("\n\nMarkLM stopped.")
            break

        except Exception as error:

            print("\nERROR:")
            print(error)


if __name__ == "__main__":
    main()
