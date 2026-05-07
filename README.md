# Verification Agent

A **quality assurance multi-agent** that validates outputs from other agents — checking format correctness, factual accuracy, internal consistency, and completeness against requirements.

## What This Project Demonstrates

- **Multi-agent verification pipeline**: A supervisor-style routing layer that dispatches validation tasks to specialized validators.
- **Multi-dimensional quality checks**: Format, factual accuracy, consistency, and completeness — each handled by a focused validator agent.
- **Verification result history**: ChromaDB-backed store of all verification results, enabling audit trails and trend analysis.
- **Scored outputs with detailed reports**: Each verification returns a score (0-100) with per-dimension breakdowns and specific failure reasons.

## Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Orchestration | LangGraph 1.x | Supervisor + ReAct loops |
| Result Store | ChromaDB | Persistent verification history |
| Routing | LLM-based intent detection | Routes to the right validator |
| LLM | Ollama qwen3.5:9b | Local, free |

## Verification Dimensions

| Dimension | Validator | What it checks |
|-----------|-----------|----------------|
| Format | `FormatValidator` | JSON validity, schema compliance, field presence |
| Factual | `FactualValidator` | Claims vs. web search cross-check |
| Consistency | `ConsistencyValidator` | Internal contradictions across output |
| Completeness | `CompletenessValidator` | Checklist vs. requirements |

## Run Locally

```bash
cd ~/Work/revidev/portofolio/10-verification
source .venv/bin/activate
python agent.py          # CLI
streamlit run streamlit_app.py  # Web UI
```

## Project Structure

```
.
├── agent.py              # VerificationAgent factory + CLI
├── verifier.py            # Core engine (assertions, scoring, routing)
├── validators/
│   ├── __init__.py
│   ├── format.py          # FormatValidator
│   ├── factual.py         # FactualValidator (web cross-check)
│   ├── consistency.py     # ConsistencyValidator
│   └── completeness.py    # CompletenessValidator
├── streamlit_app.py       # Web UI dashboard
├── requirements.txt
└── README.md
```

## Usage

### CLI
```bash
python agent.py
# Enter: content to verify
# Or: verify "output here" against "requirements"
```

### Python API
```python
from agent import build_verification_agent

agent = build_verification_agent()
result = agent.verify(
    content="The capital of France is London.",
    dimensions=["factual", "format"],
    context={"expected": {"capital": "Paris"}}
)
print(result)
# {'score': 50, 'factual': 'FAIL', 'format': 'PASS', ...}
```

## Key Decisions

1. **All validators run independently**: Each validator is a stateless ReAct agent. They can run in parallel and be scaled separately.
2. **Weighted scoring**: Final score = weighted average of dimension scores (factual: 40%, consistency: 25%, completeness: 25%, format: 10%).
3. **Detailed failure reasons**: Each failed check returns a specific reason and suggestion, not just pass/fail.
4. **ChromaDB audit trail**: All verification results are stored with timestamp, content hash, and dimension scores — queryable for trends.

## Extending

- **Add a new validator**: Create `validators/<name>.py` with a `Validator` class, register in `verifier.py`.
- **Custom scoring weights**: Pass `weights` dict to `VerificationAgent.verify()`.
- **Batch verification**: Use `agent.batch_verify(items)` for bulk validation.
