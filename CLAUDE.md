# Verification Agent

## Stack
- LangGraph 1.x (create_react_agent + verification loop)
- Ollama qwen3.5:9b at localhost:11434
- ChromaDB for verification result history
- Python 3.13 + venv

## Run
```bash
cd ~/Work/revidev/portofolio/10-verification
source .venv/bin/activate
python agent.py          # CLI
streamlit run streamlit_app.py  # Web UI
```

## Key Files
- `agent.py` — VerificationAgent that checks outputs from other agents
- `verifier.py` — Core verification engine (assertions, validators, scoring)
- `validators/` — Individual validators (format, factual, consistency, completeness)
- `streamlit_app.py` — Web UI with verification dashboard
- `requirements.txt` — Python dependencies

## Architecture

The verification agent is a **quality assurance layer** that validates outputs:

```
Agent Output
    │
    ▼
┌──────────────────┐
│ VerificationAgent │ ← Routes to appropriate validators
└──────┬───────────┘
       ├── format ──→ FormatValidator (structure, JSON, schema)
       ├── factual ──→ FactualValidator (cross-check with web search)
       ├── consistency ──→ ConsistencyValidator (internal contradictions)
       └── completeness ──→ CompletenessValidator (missing parts, gaps)
```

## Validators

### FormatValidator
Checks structure: valid JSON, required fields present, data types correct.

### FactualValidator
Cross-references claims against web search. Flags statements that contradict known facts.

### ConsistencyValidator
Checks for internal contradictions in multi-step outputs (e.g., planner says 5 steps but lists 6).

### CompletenessValidator
Checks against a reference checklist — missing steps, incomplete explanations, unfulfilled requirements.

## Test
```bash
source .venv/bin/activate
python3 -c "
from agent import build_verification_agent
a = build_verification_agent()
result = a.verify('The capital of France is London', expected={'capital': 'Paris'})
print(result)
"
```
