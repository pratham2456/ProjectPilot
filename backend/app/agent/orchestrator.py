"""
The ProjectPilot agent orchestrator.

Workflow (mirrors the trace shown in the UI):

  1. Receive user question
  2. Decide whether project-specific memory could be relevant
  3. If yes -> embed the question, search CockroachDB's vector index
  4. Evaluate relevance (similarity threshold)
  5. Feed retrieved memories + question to Bedrock as context
  6. Bedrock reasons over project memory + general knowledge
  7. Return final answer, distinguishing project history from general advice
  8. Separately: explicit "remember this" requests are stored as new memories
"""
from dataclasses import dataclass, field

from app.agent.bedrock_client import embed_text, generate_answer
from app.db import memory_repo

GENERAL_KNOWLEDGE_SIGNALS = [
    "what is", "what's", "explain", "define", "how does", "difference between",
]

MEMORY_SIGNALS = [
    "we ", "our ", "previously", "before", "last time", "again", "similar",
    "have we", "did we", "why did", "history",
]


@dataclass
class AgentTraceStep:
    label: str
    detail: str = ""


@dataclass
class AgentResult:
    answer: str
    used_memories: list[dict] = field(default_factory=list)
    trace: list[AgentTraceStep] = field(default_factory=list)
    memory_saved: dict | None = None


SYSTEM_PROMPT = """You are ProjectPilot, an AI engineering assistant embedded in a software \
team's workflow. You have two sources of knowledge:

1. PROJECT MEMORY: specific past bugs, incidents, decisions, solutions, and lessons \
from THIS project, retrieved from CockroachDB via semantic search. Treat this as \
ground truth about what actually happened on this project.
2. GENERAL SOFTWARE ENGINEERING KNOWLEDGE: your own training knowledge.

Rules:
- If project memory is provided below and it is relevant, lead with it and clearly \
label it as "From this project's history". Then add general recommendations, \
clearly labeled "General recommendation", that go beyond what the memory covers.
- If NO project memory is provided, or it says "No relevant project memory was found", \
never refuse or say you don't know. Answer confidently using general engineering \
knowledge, and mention that no matching project history was found.
- Be concise, technical, and actionable. Use short paragraphs or bullet points.
"""


def _might_need_memory(question: str) -> bool:
    q = question.lower()
    if any(sig in q for sig in MEMORY_SIGNALS):
        return True
    # Default to checking memory for anything that isn't obviously a pure
    # definition/general-knowledge question — cheap vector search is fine.
    if any(q.strip().startswith(sig) for sig in GENERAL_KNOWLEDGE_SIGNALS):
        return False
    return True


def _format_memories_for_prompt(memories: list[dict]) -> str:
    if not memories:
        return "No relevant project memory was found."
    blocks = []
    for m in memories:
        blocks.append(
            f"- [{m['type']}] {m['title']} (similarity: {m['similarity']:.0%})\n"
            f"  Description: {m['description']}\n"
            f"  Solution: {m.get('solution') or 'n/a'}\n"
            f"  Outcome: {m.get('outcome') or 'n/a'}"
        )
    return "\n".join(blocks)


def ask(question: str, project_id: str) -> AgentResult:
    trace: list[AgentTraceStep] = [AgentTraceStep("User question received", question)]
    used_memories: list[dict] = []

    if _might_need_memory(question):
        trace.append(AgentTraceStep("Analyzing", "Question may relate to project history — checking memory"))
        trace.append(AgentTraceStep("Searching project memory", "Embedding query + CockroachDB vector search"))
        query_embedding = embed_text(question)
        used_memories = memory_repo.search_similar_memories(query_embedding, project_id=project_id)
        if used_memories:
            trace.append(AgentTraceStep(
                f"{len(used_memories)} relevant memor{'y' if len(used_memories)==1 else 'ies'} found",
                ", ".join(f"{m['title']} ({m['similarity']:.0%})" for m in used_memories),
            ))
        else:
            trace.append(AgentTraceStep("No relevant memory found", "Falling back to general knowledge"))
    else:
        trace.append(AgentTraceStep("Analyzing", "General-knowledge question — skipping memory search"))

    trace.append(AgentTraceStep("Bedrock reasoning", "Combining project memory (if any) with general knowledge"))
    memory_context = _format_memories_for_prompt(used_memories)
    user_prompt = f"Project memory context:\n{memory_context}\n\nDeveloper question:\n{question}"
    answer = generate_answer(SYSTEM_PROMPT, user_prompt)
    trace.append(AgentTraceStep("Final recommendation generated"))

    return AgentResult(answer=answer, used_memories=used_memories, trace=trace)


def remember(
    type_: str,
    title: str,
    description: str,
    solution: str | None,
    outcome: str | None,
    project_id: str,
) -> dict:
    content = f"{title}\n{description}\n{solution or ''}\n{outcome or ''}"
    embedding = embed_text(content)
    return memory_repo.insert_memory(
        type_=type_,
        title=title,
        description=description,
        solution=solution,
        outcome=outcome,
        content=content,
        embedding=embedding,
        project_id=project_id,
    )
