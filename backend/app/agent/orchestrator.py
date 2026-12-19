from __future__ import annotations
import asyncio
from typing import Callable, Optional
from app.security.permissions import EmergencyStop, RiskClassifier, PermissionManager
from app.planner.planner import plan
from app.models.schemas import TaskStep

class AgentOrchestrator:
    def __init__(self, perms: PermissionManager, emergency: EmergencyStop, audit):
        self.perms = perms
        self.emergency = emergency
        self.audit = audit
        self.running = False
        self.paused = False

    async def run(self, instruction: str, on_progress: Optional[Callable] = None) -> dict:
        if self.emergency.is_active():
            return {"ok": False, "error": "Emergency stop active"}
        self.running = True
        self.paused = False
        steps, summary = plan(instruction)
        results = []
        try:
            for st in steps:
                if self.emergency.is_active():
                    self.audit.write("task-aborted", status="emergency", result=instruction[:80])
                    return {"ok": False, "error": "Emergency stop triggered", "steps": results}
                while self.paused:
                    await asyncio.sleep(0.2)
                    if self.emergency.is_active():
                        return {"ok": False, "error": "Emergency stop triggered", "steps": results}
                if on_progress:
                    on_progress({"step": st.id, "title": st.title, "status": "running"})
                # permission gate for medium/high risk tools
                risk = RiskClassifier.classify(st.title)
                st.risk = risk
                if risk in ("medium", "high") and st.requires_approval:
                    # In this build, approval is requested; here we record pending and skip execution
                    self.audit.write("approval-required", status="pending", result=st.title, risk=risk)
                    results.append({"step": st.id, "status": "pending-approval", "title": st.title})
                    if on_progress:
                        on_progress({"step": st.id, "title": st.title, "status": "pending-approval"})
                    continue
                # low risk: execute (simulated safe action)
                await asyncio.sleep(0.05)
                self.audit.write("step-executed", status="ok", result=st.title, risk=risk)
                results.append({"step": st.id, "status": "done", "title": st.title})
                if on_progress:
                    on_progress({"step": st.id, "title": st.title, "status": "done"})
        finally:
            self.running = False
        return {"ok": True, "summary": summary, "steps": results}

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def stop(self):
        self.running = False
        self.paused = False
