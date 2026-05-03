from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import asyncio
import uuid
from datetime import datetime

from .agents.base import MessageBus, MessageType
from .agents.coordinator import AgentCoordinator, WorkflowStage
from .agents.creative_agent import CreativeAgent
from .agents.pattern_agent import PatternAgent
from .agents.marketing_agent import MarketingAgent
from .services.virtual_try_on_service import (
    VirtualTryOnService,
    VirtualTryOnConfig,
    BodyType,
    SkinTone,
    FitStyle
)
from .config import settings


app = FastAPI(
    title="服装产业AI孵化系统",
    description="基于多智能体协同的服装设计到商品全流程辅助系统",
    version="1.0.0",
    contact={
        "name": "AI Incubator Team",
        "email": "contact@ai-incubator.com"
    }
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProjectRequest(BaseModel):
    name: str
    user_input: str
    budget_level: Optional[str] = "medium"
    target_region: Optional[str] = "CN"
    target_audience: Optional[Dict[str, Any]] = None


class TryOnRequest(BaseModel):
    creative_concept: Dict[str, Any]
    pattern_info: Dict[str, Any]
    user_config: Optional[Dict[str, Any]] = None


class StylingSuggestionRequest(BaseModel):
    clothing_items: List[Dict[str, Any]]
    user_config: Optional[Dict[str, Any]] = None
    occasion: Optional[str] = "日常休闲"


class ProjectStatusResponse(BaseModel):
    project_id: str
    status: str
    current_stage: Optional[str] = None
    stages_completed: List[str]
    results: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str


projects_store: Dict[str, Dict[str, Any]] = {}


message_bus = MessageBus()
coordinator = AgentCoordinator(message_bus)

creative_agent = CreativeAgent(
    name="creative_agent",
    openai_api_key=settings.OPENAI_API_KEY
)
pattern_agent = PatternAgent(
    name="pattern_agent",
    openai_api_key=settings.OPENAI_API_KEY
)
marketing_agent = MarketingAgent(
    name="marketing_agent",
    openai_api_key=settings.OPENAI_API_KEY
)

coordinator.register_agent(creative_agent)
coordinator.register_agent(pattern_agent)
coordinator.register_agent(marketing_agent)

virtual_try_on_service = VirtualTryOnService()


@app.get("/")
async def root():
    return {
        "message": "欢迎使用服装产业AI孵化系统",
        "version": "1.0.0",
        "endpoints": {
            "projects": "/api/v1/projects",
            "tryon": "/api/v1/tryon",
            "styling": "/api/v1/styling",
            "agents": "/api/v1/agents"
        }
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "agents_registered": list(coordinator.agents.keys())
    }


@app.post("/api/v1/projects", response_model=ProjectStatusResponse)
async def create_project(
    request: ProjectRequest,
    background_tasks: BackgroundTasks
):
    project_id = str(uuid.uuid4())[:8]
    
    project_data = {
        "id": project_id,
        "name": request.name,
        "user_input": request.user_input,
        "budget_level": request.budget_level,
        "target_region": request.target_region,
        "target_audience": request.target_audience or {},
        "status": "running",
        "current_stage": WorkflowStage.REQUIREMENT_ANALYSIS.value,
        "stages_completed": [],
        "results": {},
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    projects_store[project_id] = project_data
    
    background_tasks.add_task(
        run_project_workflow,
        project_id,
        request
    )
    
    return ProjectStatusResponse(
        project_id=project_id,
        status="running",
        current_stage=WorkflowStage.REQUIREMENT_ANALYSIS.value,
        stages_completed=[],
        created_at=project_data["created_at"],
        updated_at=project_data["updated_at"]
    )


async def run_project_workflow(project_id: str, request: ProjectRequest):
    try:
        project = projects_store.get(project_id)
        if not project:
            return
        
        task = {
            "project_id": project_id,
            "project_name": request.name,
            "user_input": request.user_input,
            "budget_level": request.budget_level,
            "target_region": request.target_region,
            "target_audience": request.target_audience or {}
        }
        
        project["stages_completed"].append(WorkflowStage.REQUIREMENT_ANALYSIS.value)
        project["current_stage"] = WorkflowStage.CREATIVE_CONCEPT.value
        projects_store[project_id] = project.copy()
        
        creative_task = {
            "action": "generate_creative_concept",
            **task
        }
        creative_result = await creative_agent.execute_task(creative_task)
        
        project["results"]["creative_concept"] = creative_result
        project["stages_completed"].append(WorkflowStage.CREATIVE_CONCEPT.value)
        project["current_stage"] = WorkflowStage.PATTERN_DESIGN.value
        projects_store[project_id] = project.copy()
        
        pattern_task = {
            "action": "design_pattern",
            "creative_concept": creative_result,
            **task
        }
        pattern_result = await pattern_agent.execute_task(pattern_task)
        
        project["results"]["pattern_design"] = pattern_result
        project["stages_completed"].append(WorkflowStage.PATTERN_DESIGN.value)
        project["current_stage"] = WorkflowStage.VIRTUAL_TRY_ON.value
        projects_store[project_id] = project.copy()
        
        try_on_config = VirtualTryOnConfig()
        try_on_result = await virtual_try_on_service.generate_virtual_try_on(
            creative_concept=creative_result,
            pattern_info=pattern_result,
            user_config=try_on_config
        )
        
        project["results"]["virtual_try_on"] = try_on_result
        project["stages_completed"].append(WorkflowStage.VIRTUAL_TRY_ON.value)
        project["current_stage"] = WorkflowStage.SUPPLY_CHAIN_ESTIMATE.value
        projects_store[project_id] = project.copy()
        
        supply_chain_task = {
            "action": "estimate_supply_chain",
            "creative_concept": creative_result,
            "pattern_info": pattern_result,
            **task
        }
        supply_chain_result = await pattern_agent.execute_task(supply_chain_task)
        
        project["results"]["supply_chain_estimate"] = supply_chain_result
        project["stages_completed"].append(WorkflowStage.SUPPLY_CHAIN_ESTIMATE.value)
        project["current_stage"] = WorkflowStage.MARKETING_PLAN.value
        projects_store[project_id] = project.copy()
        
        marketing_task = {
            "action": "develop_marketing_plan",
            "creative_concept": creative_result,
            "supply_chain_estimate": supply_chain_result,
            **task
        }
        marketing_result = await marketing_agent.execute_task(marketing_task)
        
        project["results"]["marketing_plan"] = marketing_result
        project["stages_completed"].append(WorkflowStage.MARKETING_PLAN.value)
        project["current_stage"] = WorkflowStage.REVIEW.value
        projects_store[project_id] = project.copy()
        
        project["stages_completed"].append(WorkflowStage.REVIEW.value)
        project["current_stage"] = WorkflowStage.COMPLETED.value
        project["status"] = "completed"
        project["updated_at"] = datetime.utcnow().isoformat()
        projects_store[project_id] = project.copy()
        
    except Exception as e:
        project = projects_store.get(project_id)
        if project:
            project["status"] = "failed"
            project["error"] = str(e)
            project["updated_at"] = datetime.utcnow().isoformat()
            projects_store[project_id] = project.copy()


@app.get("/api/v1/projects/{project_id}", response_model=ProjectStatusResponse)
async def get_project(project_id: str):
    project = projects_store.get(project_id)
    
    if not project:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    
    return ProjectStatusResponse(
        project_id=project["id"],
        status=project["status"],
        current_stage=project.get("current_stage"),
        stages_completed=project.get("stages_completed", []),
        results=project.get("results"),
        created_at=project["created_at"],
        updated_at=project["updated_at"]
    )


@app.get("/api/v1/projects")
async def list_projects():
    return {
        "total": len(projects_store),
        "projects": [
            {
                "id": pid,
                "name": p.get("name", ""),
                "status": p.get("status"),
                "stages_completed": p.get("stages_completed", []),
                "created_at": p.get("created_at")
            }
            for pid, p in projects_store.items()
        ]
    }


@app.delete("/api/v1/projects/{project_id}")
async def delete_project(project_id: str):
    if project_id not in projects_store:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    
    del projects_store[project_id]
    return {"message": f"项目 {project_id} 已删除"}


@app.post("/api/v1/tryon")
async def virtual_try_on(request: TryOnRequest):
    try:
        user_config = None
        if request.user_config:
            config_data = request.user_config
            user_config = VirtualTryOnConfig(
                body_type=BodyType(config_data.get("body_type", "normal")),
                skin_tone=SkinTone(config_data.get("skin_tone", "medium")),
                height_cm=config_data.get("height_cm", 170),
                weight_kg=config_data.get("weight_kg", 65),
                gender=config_data.get("gender", "unisex"),
                fit_preference=FitStyle(config_data.get("fit_preference", "regular"))
            )
        
        result = await virtual_try_on_service.generate_virtual_try_on(
            creative_concept=request.creative_concept,
            pattern_info=request.pattern_info,
            user_config=user_config
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"虚拟试穿生成失败: {str(e)}")


@app.post("/api/v1/styling")
async def get_styling_suggestions(request: StylingSuggestionRequest):
    try:
        user_config = VirtualTryOnConfig()
        if request.user_config:
            config_data = request.user_config
            user_config = VirtualTryOnConfig(
                body_type=BodyType(config_data.get("body_type", "normal")),
                skin_tone=SkinTone(config_data.get("skin_tone", "medium")),
                height_cm=config_data.get("height_cm", 170),
                weight_kg=config_data.get("weight_kg", 65),
                gender=config_data.get("gender", "unisex"),
                fit_preference=FitStyle(config_data.get("fit_preference", "regular"))
            )
        
        result = await virtual_try_on_service.generate_styling_suggestions(
            clothing_items=request.clothing_items,
            user_config=user_config,
            occasion=request.occasion
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"穿搭建议生成失败: {str(e)}")


@app.get("/api/v1/agents")
async def list_agents():
    return {
        "total": len(coordinator.agents),
        "agents": [
            {
                "name": name,
                "state": agent.state.value,
                "current_task": agent.current_task
            }
            for name, agent in coordinator.agents.items()
        ],
        "workflow_stages": [stage.value for stage in WorkflowStage]
    }


@app.get("/api/v1/agents/{agent_name}/status")
async def get_agent_status(agent_name: str):
    agent = coordinator.agents.get(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent {agent_name} 不存在")
    
    return {
        "name": agent.name,
        "state": agent.state.value,
        "current_task": agent.current_task,
        "task_history": [
            {
                "task_id": t["task_id"],
                "action": t.get("action"),
                "status": t["status"],
                "started_at": t.get("started_at"),
                "completed_at": t.get("completed_at")
            }
            for t in agent.task_history[-10:]
        ]
    }


@app.get("/api/v1/reference/styles")
async def get_style_reference():
    styles = [
        "极简主义",
        "街头风",
        "优雅风",
        "运动风",
        "复古风",
        "波西米亚",
        "商务风",
        "休闲风"
    ]
    
    return {
        "styles": styles,
        "count": len(styles)
    }


@app.get("/api/v1/reference/body-types")
async def get_body_types():
    return {
        "body_types": [
            {
                "type": bt.value,
                "info": BODY_TYPE_DATA[bt]
            }
            for bt in BodyType
        ]
    }


@app.get("/api/v1/reference/skin-tones")
async def get_skin_tones():
    return {
        "skin_tones": [
            {
                "type": st.value,
                "info": SKIN_TONE_COLOR_MATCHING[st]
            }
            for st in SkinTone
        ]
    }


@app.get("/api/v1/reference/occasions")
async def get_occasions():
    occasions = [
        "日常休闲",
        "职场办公",
        "商务会议",
        "约会派对",
        "运动健身",
        "婚礼宴会",
        "旅行度假"
    ]
    
    return {
        "occasions": occasions,
        "count": len(occasions)
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "detail": f"服务器内部错误: {str(exc)}",
            "type": type(exc).__name__
        }
    )
