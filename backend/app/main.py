import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.models.schemas import ChatRequest, ChatResponse, PlanRequest, PlanResponse, AuditEntry
from app.security.permissions import PermissionManager, EmergencyStop, AuditLog, RiskClassifier
from app.memory.store import MemoryStore
from app.agent.orchestrator import AgentOrchestrator
from app.services.ai import chat as ai_chat
from app.tools.screen import capture_to_base64, ocr_image_bytes
import base64

DATA_DIR = Path(os.getenv("NEXUS_DATA_DIR", str(Path.home() / ".nexus-island-ai")))
PERMS_STORE = DATA_DIR / "permissions.json"
AUDIT_PATH = DATA_DIR / "audit.log"
DB_PATH = DATA_DIR / "nexus.db"

perms = PermissionManager(PERMS_STORE)
emergency = EmergencyStop()
audit = AuditLog(AUDIT_PATH)
memory = MemoryStore(DB_PATH)
agent = AgentOrchestrator(perms, emergency, audit)

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    await memory.init()
    yield

app = FastAPI(title="Nexus Island AI Backend", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
async def health():
    return {"status": "ok", "emergency": emergency.is_active(), "mode": "running"}

@app.get("/permissions")
async def list_perms():
    return {"permissions": perms.list()}

class PermSet(BaseModel):
    id: str
    value: bool

@app.post("/permissions")
async def set_perm(p: PermSet):
    ok = perms.set(p.id, p.value)
    if not ok:
        raise HTTPException(400, "unknown permission")
    audit.write("permission-change", permission=p.id, status="granted" if p.value else "revoked")
    return {"ok": True, "permissions": perms.list()}

@app.post("/emergency/stop")
async def emergency_stop():
    emergency.trigger()
    agent.stop()
    audit.write("emergency-stop", status="triggered")
    return {"ok": True, "active": True}

@app.post("/emergency/resume")
async def emergency_resume():
    emergency.resume()
    audit.write("emergency-resume", status="ok")
    return {"ok": True, "active": False}

@app.get("/audit")
async def get_audit(n: int = 50):
    return {"entries": audit.recent(n)}

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    if emergency.is_active():
        raise HTTPException(423, "Emergency stop active")
    reply = await ai_chat(req.provider, req.model, req.message)
    await memory.add_task(req.message, reply, "done")
    audit.write("chat", status="ok", result=req.message[:80])
    return ChatResponse(reply=reply, provider=req.provider, model=req.model)

@app.post("/plan", response_model=PlanResponse)
async def plan_endpoint(req: PlanRequest):
    from app.planner.planner import plan as make_plan
    steps, summary = make_plan(req.instruction)
    return PlanResponse(steps=steps, summary=summary)

class RunRequest(BaseModel):
    instruction: str

@app.post("/agent/run")
async def run_agent(req: RunRequest):
    if emergency.is_active():
        raise HTTPException(423, "Emergency stop active")
    progress = []
    def cb(p):
        progress.append(p)
    result = await agent.run(req.instruction, on_progress=cb)
    return {"result": result, "progress": progress}

@app.post("/agent/pause")
async def pause_agent():
    agent.pause()
    audit.write("agent-pause", status="ok")
    return {"ok": True}

@app.post("/agent/resume")
async def resume_agent():
    agent.resume()
    emergency.resume()
    audit.write("agent-resume", status="ok")
    return {"ok": True}

@app.post("/agent/stop")
async def stop_agent():
    agent.stop()
    audit.write("agent-stop", status="ok")
    return {"ok": True}

@app.get("/screen/capture")
async def screen_capture():
    if not perms.get("screen-capture"):
        raise HTTPException(403, "screen-capture permission denied")
    if emergency.is_active():
        raise HTTPException(423, "Emergency stop active")
    b64 = capture_to_base64()
    if not b64:
        raise HTTPException(500, "capture failed")
    audit.write("screen-capture", permission="screen-capture", status="ok")
    return {"image_base64": b64}

class OcrRequest(BaseModel):
    image_base64: str

@app.post("/screen/ocr")
async def screen_ocr(req: OcrRequest):
    if not perms.get("screen-capture"):
        raise HTTPException(403, "screen-capture permission denied")
    data = base64.b64decode(req.image_base64)
    text = ocr_image_bytes(data)
    audit.write("screen-ocr", permission="screen-capture", status="ok")
    return {"text": text}

@app.get("/memory/tasks")
async def memory_tasks(n: int = 20):
    return {"tasks": await memory.list_tasks(n)}

@app.delete("/memory/tasks")
async def clear_memory_tasks():
    await memory.clear_tasks()
    audit.write("memory-clear", status="ok")
    return {"ok": True}

@app.get("/risk/classify")
async def classify(action: str):
    return {"action": action, "risk": RiskClassifier.classify(action)}

# automation endpoints (gated)
class MoveReq(BaseModel):
    x: int; y: int
class ClickReq(BaseModel):
    x: int; y: int; button: str = "left"
class TypeReq(BaseModel):
    text: str
class KeysReq(BaseModel):
    keys: str

@app.post("/automation/move")
async def auto_move(r: MoveReq):
    if not perms.get("mouse-keyboard"): raise HTTPException(403, "mouse-keyboard permission denied")
    if emergency.is_active(): raise HTTPException(423, "Emergency stop active")
    from app.automation.desktop import move_mouse
    audit.write("automation-move", permission="mouse-keyboard", status="ok", risk="medium")
    return {"result": move_mouse(r.x, r.y)}

@app.post("/automation/click")
async def auto_click(r: ClickReq):
    if not perms.get("mouse-keyboard"): raise HTTPException(403, "mouse-keyboard permission denied")
    if emergency.is_active(): raise HTTPException(423, "Emergency stop active")
    from app.automation.desktop import click
    audit.write("automation-click", permission="mouse-keyboard", status="ok", risk="high")
    return {"result": click(r.x, r.y, r.button)}

@app.post("/automation/type")
async def auto_type(r: TypeReq):
    if not perms.get("mouse-keyboard"): raise HTTPException(403, "mouse-keyboard permission denied")
    if emergency.is_active(): raise HTTPException(423, "Emergency stop active")
    from app.automation.desktop import type_text
    audit.write("automation-type", permission="mouse-keyboard", status="ok", risk="medium")
    return {"result": type_text(r.text)}

@app.post("/automation/keys")
async def auto_keys(r: KeysReq):
    if not perms.get("mouse-keyboard"): raise HTTPException(403, "mouse-keyboard permission denied")
    if emergency.is_active(): raise HTTPException(423, "Emergency stop active")
    from app.automation.desktop import press
    audit.write("automation-keys", permission="mouse-keyboard", status="ok", risk="medium")
    return {"result": press(r.keys)}
