from app.models.schemas import TaskStep
from app.security.permissions import RiskClassifier

KEYWORDS = {
    "open": "open-app",
    "search": "search",
    "screen": "read-screen",
    "summarize": "read-screen",
    "read": "read-doc",
    "file": "read-doc",
    "type": "type-form",
    "download": "download",
    "delete": "delete-file",
    "send": "send-email",
    "submit": "submit-application",
    "install": "install-software",
    "run": "run-command",
}

def plan(instruction: str) -> tuple[list[TaskStep], str]:
    low = instruction.lower()
    steps: list[TaskStep] = []
    # Simple heuristic planning
    if "open" in low:
        steps.append(TaskStep(id="s1", title=f"Open requested application/website", risk="low"))
    if "search" in low or "find" in low:
        steps.append(TaskStep(id="s2", title="Search for the requested information", risk="low"))
    if "screen" in low or "summarize" in low or "explain" in low:
        steps.append(TaskStep(id="s3", title="Capture and analyze screen content", risk="low"))
    if "file" in low or "folder" in low or "organize" in low:
        steps.append(TaskStep(id="s4", title="Access approved files/folders", risk="medium", requires_approval=True))
    if "email" in low or "message" in low:
        steps.append(TaskStep(id="s5", title="Compose message (approval required)", risk="high", requires_approval=True))
    if not steps:
        steps.append(TaskStep(id="s1", title="Understand and respond to instruction", risk="low"))
    # mark high-risk requires_approval
    for st in steps:
        if RiskClassifier.classify(st.title) == "high":
            st.requires_approval = True
    summary = f"Planned {len(steps)} step(s) for: {instruction[:80]}"
    return steps, summary
