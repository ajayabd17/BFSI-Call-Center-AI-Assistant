# BFSI Call Center AI Assistant – System Context

This repository implements the BFSI Call Center AI Assistant as defined in the Product Requirements Document.

The system is designed to be:

- Lightweight
- Fully local
- Compliance-safe
- Deterministic
- Dataset-first
- Retrieval-backed for complex policy queries

This is NOT a general chatbot.

It is a controlled BFSI assistant that prioritizes pre-approved responses.

---

# 1. System Objective

Provide fast, accurate, and standardized responses to common BFSI queries including:

- Loan eligibility
- EMI details and schedules
- Interest rate information
- Payment and transaction queries
- Basic account and support queries

System must:

- Run locally
- Use small language model
- Prioritize curated dataset
- Use retrieval only for complex financial queries
- Follow strict safety and compliance rules

---

# 2. Architecture (PRD-Mandated Priority Flow)

System Pipeline:

User Query  
→ Dataset Similarity Check  
→ Local Fine-Tuned SLM  
→ RAG Layer (if required)  
→ Final Response  

This priority order is mandatory.

---

# 3. Tier Definitions

## Tier 1 – Dataset Match (Primary Layer)

Source:
150+ Alpaca formatted BFSI conversation samples.

If similarity score exceeds threshold:
Return stored dataset response directly.

No model generation.
No rewriting.
No augmentation.

Dataset responses are authoritative.

---

## Tier 2 – Local Fine-Tuned Small Language Model

Used only if:

- No strong dataset similarity match found.

Model must:

- Run locally
- Be instruction-tuned
- Follow professional BFSI tone

Must not:

- Invent financial numbers
- Fabricate interest rates
- Create new policies

If unsure:
Respond with safe fallback.

---

## Tier 3 – RAG (Regulatory Retrieval Layer)

Used only when:

- Query involves complex policy
- Interest computation explanation
- Penalty rules
- Regulatory restrictions
- EMI breakdown logic
- Compliance clauses

Knowledge Source:
Structured RBI regulatory documents stored locally.

RAG Flow:

Query  
→ Embed  
→ FAISS retrieval  
→ Retrieve top-k regulatory chunks  
→ Inject context into model  
→ Generate grounded response  

If regulation not found:
Return:
"Information not available in RBI policy."

---

# 4. RAG Infrastructure Rules

Embedding Model:
all-MiniLM-L6-v2  
Dimension: 384  
Normalized: True  
Index: IndexFlatIP

Chunks must:

- Preserve section number
- Preserve regulatory language
- Contain one regulatory concept
- Be 300–500 tokens

Each chunk must include:

{
  document,
  section,
  title,
  content,
  tokens,
  chunk_id
}

Retrieval must return:

- Document reference
- Section number
- Exact regulatory clause

No synthetic summarization beyond context.

---

# 5. Guardrails (Non-Negotiable)

- No guessing of financial numbers
- No fabricated interest rates
- No invented policies
- No disclosure of sensitive customer data
- Reject out-of-domain queries
- Maintain regulatory compliance at all times

If insufficient data:
Return safe fallback message.

---

# 6. Router Logic (Mandatory)

Router must enforce:

IF dataset_similarity > threshold:
    return dataset_response

ELSE IF simple query:
    use SLM

ELSE:
    use RAG retrieval

RAG must never override dataset match.

---

# 7. Maintainability Requirements

Must support:

- Version-controlled dataset
- Version-controlled model weights
- Version-controlled regulatory documents
- Easy updates to policies
- Deterministic rebuild of FAISS index

No hard-coded business logic inside generation layer.

---

# 8. Repository Structure Contract

Runtime Components:

app/
    router.py
    retriever.py
    rag.py
    slm.py

data/
    dataset/
    structured_chunks/

index/
    rbi_index.faiss
    metadata.json
    config.json

tools/
    ingestion scripts

tests/
    retrieval validation

context.md
README.md

No ingestion scripts in runtime path.

---

# 9. Current Status

✔ OCR complete  
✔ Cleaning complete  
✔ Chunking complete  
✔ Embeddings generated  
✔ FAISS index built  
✔ Retrieval validated  

Next Phase:
Integrate router enforcing PRD priority.

---

# 10. System Identity

This system is:

A controlled BFSI compliance assistant.

It is not:
- A creative chatbot
- A financial advisor
- A rate estimator
- A policy generator

It must remain deterministic and auditable.

