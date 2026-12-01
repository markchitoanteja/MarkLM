# MarkLM --- AI-Powered Customer Support Assistant

**MarkLM** is a local AI customer-support assistant developed for **Kuya
Mark Wi-Fi**, an internet and IT services business serving customers in
Barangay Dao, Oras, Eastern Samar.

The project combines a company-specific FAQ knowledge base, semantic
search, a lightweight large language model (LLM), and a Flask web
application. Its purpose is to help customers get clear answers to
common questions about internet plans, installation, services, and
technical support. When the system cannot find reliable information, it
avoids inventing an answer and directs the customer to the business's
contact channels.

> **Project focus:** practical AI application development,
> retrieval-augmented generation (RAG), Python, NLP, and web integration
> on CPU-only hardware.

------------------------------------------------------------------------

## 1. Project Objectives

-   Build an AI assistant grounded in the business's verified
    information.
-   Understand customer questions phrased in different ways, including
    common English and Taglish wording.
-   Retrieve relevant company FAQs using semantic and lexical
    similarity.
-   Generate natural-language responses using a locally running LLM.
-   Avoid unsupported claims about prices, payment methods, service
    availability, and company policies.
-   Provide a browser-based chat interface that customers can use
    through the business website.
-   Record customer questions and assistant responses for review and
    future knowledge-base improvements.

## 2. Main Features

-   **Natural-language chat:** Customers can ask questions
    conversationally rather than searching through a list of FAQs.
-   **Company-specific knowledge retrieval:** The system searches a
    curated FAQ dataset before generating a response.
-   **Hybrid semantic search:** Combines sentence embeddings with
    word-level and character-level TF-IDF similarity.
-   **LLM-generated answers:** Uses Qwen3 through Ollama to turn
    retrieved information into concise, customer-friendly responses.
-   **Grounded response policy:** The model is instructed to use
    supplied company information and acknowledge when a detail is
    unconfirmed.
-   **Fallback contact information:** When an answer is unavailable or
    the request fails, the website can show direct business contact
    options.
-   **Conversation logging:** Stores customer questions, generated
    answers, matched FAQ information, and retrieval scores in a text
    log.
-   **FAQ improvement workflow:** Reviewed and approved FAQ entries can
    be integrated into the main knowledge base.
-   **Website integration:** A Flask backend serves the website and
    exposes a chat API for the front-end widget.

## 3. Technologies and Components Used

### Backend and AI

  ------------------------------------------------------------------------------------------
  Component               Technology                                 Purpose
  ----------------------- ------------------------------------------ -----------------------
  Programming language    Python                                     Core application,
                                                                     retrieval pipeline, and
                                                                     integration

  Web framework           Flask                                      Website routes and chat
                                                                     API

  Local LLM runtime       Ollama                                     Runs the language model
                                                                     locally

  Language model          Qwen3 0.6B                                 Generates
                                                                     natural-language
                                                                     customer-support
                                                                     responses

  Sentence embeddings     `sentence-transformers/all-MiniLM-L6-v2`   Represents FAQ content
                                                                     and user queries as
                                                                     semantic vectors

  Semantic similarity     Cosine similarity                          Finds FAQ content with
                                                                     similar meaning

  Lexical retrieval       scikit-learn TF-IDF                        Matches important words
                                                                     and phrases

  Character-level         TF-IDF `char_wb` n-grams                   Helps match spelling
  retrieval                                                          variations and related
                                                                     word forms

  Data format             Plain-text Q&A dataset                     Stores the company's
                                                                     verified questions and
                                                                     answers

  Logging                 Python file I/O and threading lock         Saves conversation
                                                                     records safely during
                                                                     concurrent requests
  ------------------------------------------------------------------------------------------

### Front End

  -----------------------------------------------------------------------
  Component               Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Structure               HTML5                   Website and chat widget
                                                  markup

  Styling                 CSS3                    Responsive layout,
                                                  visual design, and chat
                                                  interface

  Interactivity           JavaScript              Chat controls, API
                                                  requests, message
                                                  rendering, and fallback
                                                  behavior

  UI framework            Bootstrap 5.3           Responsive layout and
                                                  common interface
                                                  components

  Icons                   Bootstrap Icons         Interface icons

  Typography              Google Fonts ---        Website typography
                          Poppins                 
  -----------------------------------------------------------------------

### Development Environment

-   Windows
-   Python virtual environment (`venv`)
-   CPU-based local inference
-   Ollama model management
-   Visual Studio Code or another Python-compatible code editor

*The technologies above describe the project implementation. Exact
dependency versions should be taken from the project's installed
environment or dependency file.*

## 4. System Architecture

MarkLM uses a **Retrieval-Augmented Generation (RAG)** approach. It does
not rely on the language model's general knowledge alone to answer
company-specific questions.

``` text
Customer
   |
   v
Website Chat Widget
(HTML + CSS + JavaScript)
   |
   | POST /api/chat
   v
Flask Application
   |
   v
MarkLM RAG Engine
   |
   +------------------------------+
   |                              |
   v                              v
Hybrid FAQ Search             Ollama / Qwen3
   |                              ^
   | Retrieve best FAQ            |
   +------ Verified FAQ context --+
                  |
                  v
        Grounded AI Response
                  |
          +-------+-------+
          |               |
       Reliable        Uncertain /
        match           no match
          |               |
          v               v
     Show answer      Safe fallback and
                      business contacts
          |
          v
   Conversation Logger
```

### How a customer message is processed

1.  A customer enters a question in the website chat widget.
2.  JavaScript sends the message to the Flask endpoint, `/api/chat`.
3.  The MarkLM engine searches the company FAQ dataset.
4.  The hybrid retrieval component ranks FAQ entries by relevance.
5.  If the best result meets the configured retrieval threshold, the
    question and its verified FAQ answer are passed to Qwen3 as context.
6.  Qwen3 generates a concise response based on that context and the
    system instructions.
7.  If the retrieval result is not reliable enough, MarkLM returns a
    safe fallback instead of asking the LLM to invent company
    information.
8.  The application records the question, answer, matched FAQ, and
    retrieval score.
9.  The Flask API returns the result to the browser, and the chat widget
    displays it.

## 5. How the Hybrid FAQ Search Works

A key part of MarkLM is its hybrid retrieval system. A customer's
wording may differ from the wording used in the FAQ dataset, so relying
on exact keyword matching would be too restrictive.

The retrieval component combines three signals:

  -----------------------------------------------------------------------
  Retrieval method                    What it contributes
  ----------------------------------- -----------------------------------
  Semantic similarity                 Finds questions with similar
                                      meaning, even when they use
                                      different words

  Word TF-IDF                         Rewards meaningful word and phrase
                                      overlap

  Character TF-IDF                    Helps with partial word matches,
                                      spelling differences, and
                                      variations
  -----------------------------------------------------------------------

The current weighted scoring design is:

``` text
Final score =
    (Semantic similarity × 0.60)
  + (Word TF-IDF score × 0.25)
  + (Character TF-IDF score × 0.15)
```

The highest-ranked FAQ is selected as the initial evidence for response
generation. The score is a **retrieval ranking score**, not a calibrated
probability that the answer is correct. The application also uses a
minimum retrieval threshold to reduce unsupported responses; that
threshold should be calibrated against a larger set of real customer
questions before production use.

## 6. Knowledge Base and Business Information

The knowledge base is a curated collection of question-and-answer pairs
about Kuya Mark Wi-Fi.

Example format:

``` text
Q: What internet plans do you offer?
A: We offer a 25 Mbps plan for ₱799 per month and a 50 Mbps plan for ₱1,199 per month.

Q: How much is the installation fee?
A: The one-time installation fee is ₱1,500.
```

The dataset covers topics such as:

-   Internet plans and pricing
-   Installation fees and promotions
-   Installation and service coverage
-   Wi-Fi and internet troubleshooting
-   Computer and laptop repair
-   Printer setup and repair
-   Piso Wi-Fi installation
-   Network setup and expansion
-   Capstone projects and technical services
-   Contact information and customer inquiries

The knowledge base is maintained separately from the model. This makes
it possible to correct or add company information without retraining the
language model.

## 7. Development Process

The project was developed incrementally, testing each component before
combining it into the web application.

### Phase 1 --- Initial language-model experiments

-   Built a small character-level Transformer as an educational
    experiment.
-   Prepared a text corpus and trained small models from scratch.
-   Evaluated training and validation loss, perplexity, and generation
    quality.
-   Identified the limitations of a small character-level model trained
    on a limited dataset for practical customer conversations.

### Phase 2 --- Company FAQ dataset

-   Prepared a company-specific question-and-answer dataset.
-   Organized the information into customer-support topics.
-   Kept company facts separate from application code so that the
    knowledge base can be maintained independently.

### Phase 3 --- Retrieval development

-   Implemented an initial FAQ search system.
-   Added sentence-transformer embeddings for semantic retrieval.
-   Improved retrieval by combining semantic similarity, word TF-IDF,
    and character TF-IDF.
-   Tested different customer phrasings, including English and Taglish
    questions.
-   Reviewed incorrect matches and expanded the FAQ dataset where
    necessary.

### Phase 4 --- Local LLM integration

-   Installed Ollama and tested locally hosted Qwen3 models.
-   Selected `qwen3:0.6b` to better fit the available CPU and memory
    resources.
-   Added prompts that restrict responses to the supplied company
    information.
-   Added a retrieval threshold and safe fallback behavior for questions
    without reliable FAQ evidence.

### Phase 5 --- RAG pipeline

-   Connected the hybrid FAQ retriever to the local LLM.
-   Passed the best matching FAQ question and answer to the model as
    factual context.
-   Tested company questions involving plans, fees, services,
    troubleshooting, and unconfirmed payment methods.
-   Checked that unsupported questions were not answered with invented
    company details.

### Phase 6 --- Flask web application

-   Created a Flask application to serve the website and provide a chat
    endpoint.
-   Connected the browser chat widget to `/api/chat`.
-   Added request validation and structured JSON responses.
-   Added a health endpoint for basic application status checks.

### Phase 7 --- Conversation logging and knowledge-base improvement

-   Added a conversation logger that records customer questions and
    assistant responses.
-   Included retrieval metadata to help identify weak matches.
-   Designed a review-and-approval workflow before new FAQ entries are
    added to the production dataset.
-   Kept human review in the loop so that unverified customer statements
    do not automatically become company policy.

### Phase 8 --- Website and chat interface redesign

-   Updated the website's HTML structure and visual presentation.
-   Created a new CSS design for the website and chat widget.
-   Added JavaScript behavior for sending messages, displaying
    responses, and handling fallback contact options.
-   Preserved the existing image assets and their intended locations.
-   Connected the redesigned interface to the Flask chat API.

## 8. Project Structure

The following is a representative structure of the application. Some
experimental training scripts and checkpoints may also be present.

``` text
MarkLM/
│
├── app.py
│
├── src/
│   ├── marklm_rag.py
│   ├── company_semantic_search_v2.py
│   ├── company_semantic_search.py
│   ├── company_faq.py
│   ├── conversation_logger.py
│   ├── build_company_corpus.py
│   ├── train_company.py
│   └── ...
│
├── data/
│   ├── raw/
│   │   └── kuya_mark_wifi_faq_dataset.txt
│   ├── company/
│   │   ├── train.txt
│   │   └── validation.txt
│   ├── conversations/
│   │   └── marklm_conversations.txt
│   └── reviewed/
│       └── approved_faqs.txt
│
├── templates/
│   └── index.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── chat.js
│   └── images/
│
├── checkpoints/
│
└── .venv/
```

## 9. Running the Project Locally

### Requirements

-   Python installed
-   Ollama installed and running
-   The Qwen3 model downloaded in Ollama
-   Python dependencies installed in the project's virtual environment

### Setup

From the project root:

``` powershell
# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies if a requirements file is provided
pip install -r requirements.txt

# Make sure Ollama has the model
ollama pull qwen3:0.6b
```

Start the Flask application:

``` powershell
python app.py
```

Open the local website in a browser:

``` text
http://127.0.0.1:5000
```

The local LLM must be available through Ollama for AI-generated
responses to work. If the project uses a different model name or
configuration, update the corresponding setting in the RAG module.

## 10. Testing and Evaluation

The system was tested with representative customer questions, including:

-   "Can you fix my notebook computer?"
-   "Nag-aayos ba kayo ng laptop?"
-   "What internet plans do you offer?"
-   "How much is the installation fee?"
-   "My Wi-Fi is connected, but I cannot access the internet."
-   "Do you accept GCash?"
-   Questions requesting bank account details that are not in the
    knowledge base.
-   Unrelated questions outside the company's services.

Testing focused on:

-   Whether the correct FAQ was retrieved.
-   Whether different wording could still locate the right answer.
-   Whether the generated response preserved important facts and prices.
-   Whether unknown or unsupported information was handled safely.
-   Whether the Flask API and browser chat widget communicated
    correctly.

The hybrid search tests showed improved matching for several paraphrased
English and Taglish questions compared with the earlier retrieval
version. The local model also generated responses on CPU-only hardware,
although response time and answer quality depend on the question and
available system resources.

## 11. Current Limitations and Future Improvements

MarkLM is a working prototype and should be evaluated further before
being used as a fully autonomous production support channel.

Potential next improvements:

1.  **Larger evaluation dataset:** Build a test set of real customer
    questions with verified expected FAQ matches and answers.
2.  **Retrieval calibration:** Tune the score threshold using precision,
    recall, and false-match analysis rather than treating the score as
    confidence.
3.  **Top-k evidence retrieval:** Provide multiple relevant FAQ entries
    when a question needs more than one fact, while validating that the
    evidence is consistent.
4.  **Conversation context:** Add session-aware context for follow-up
    questions.
5.  **Operational controls:** Add rate limiting, stronger input
    validation, monitoring, and error reporting.
6.  **Privacy and retention:** Define a retention policy, protect
    conversation logs, and avoid collecting passwords, OTPs, or other
    sensitive credentials.
7.  **Production deployment:** Use a production WSGI server, HTTPS, and
    an appropriately configured reverse proxy. Do not expose Flask's
    development server directly to the public internet.
8.  **Knowledge-base administration:** Build a secure interface for
    reviewing, approving, and publishing FAQ updates.
9.  **Performance optimization:** Benchmark inference latency and memory
    use on the target deployment machine.

## 12. Security and Responsible AI Considerations

-   The assistant is instructed not to invent company prices, payment
    methods, availability, policies, or guarantees.
-   Unknown or weakly supported questions should receive a fallback
    response.
-   Customers should be directed to the business for details that have
    not been verified.
-   Passwords, one-time passwords, Wi-Fi credentials, and other
    confidential information should never be requested by the assistant.
-   Conversation logs may contain personal information. Access should be
    restricted and retention should be managed appropriately.
-   The current local development setup is not, by itself, a production
    security configuration.

## 13. What This Project Demonstrates

MarkLM demonstrates practical skills in:

-   Python application development
-   Flask web application development and REST-style API integration
-   Natural language processing (NLP)
-   Sentence embeddings and semantic search
-   TF-IDF and hybrid information retrieval
-   Retrieval-Augmented Generation (RAG)
-   Local LLM deployment with Ollama
-   Prompt design and grounded response generation
-   HTML, CSS, JavaScript, and responsive interface integration
-   Data preparation and knowledge-base management
-   Logging, testing, debugging, and iterative development
-   Working within CPU and memory constraints

## 14. Project Status

**Status:** Functional prototype under active development.

The current implementation demonstrates the end-to-end workflow: a
customer asks a question through the website, the backend retrieves
company-specific information, a local LLM generates a grounded response,
and the system records the interaction for review.

It is not presented as a model trained from scratch to understand all
language or as a replacement for human customer support. Its strength is
the integration of retrieval, local language generation, company
knowledge, and a web interface into a practical business application.

------------------------------------------------------------------------

## Author

**Mark Chito**\
Software Developer / Project Developer

**Project:** MarkLM --- AI-Powered Customer Support Assistant\
**Business application:** Kuya Mark Wi-Fi

*This README describes the current project design and implementation.
Update the setup commands, dependency list, screenshots, repository URL,
and author contact details before publishing the project publicly.*
