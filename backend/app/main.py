from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Depends, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, validator
from typing import Dict, List, Any, Optional
import asyncio
import uuid
from datetime import datetime
import logging
from contextlib import asynccontextmanager


from .agents.base import MessageBus, MessageType
from .agents.enhanced_coordinator import (
    EnhancedAgentCoordinator, WorkflowStatus, WorkflowAction,
    ApprovalType, ApprovalRequest, set_enhanced_coordinator
)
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
from .core.task_queue import (
    TaskQueue, TaskStatus, TaskPriority, RetryPolicy, with_retries
)
from .core.api_client import (
    APIProviderConfig, APIProviderType, APIStatus,
    api_registry, register_api_provider, get_api_provider
)
from .core.monitoring import (
    logger, alert_manager, status_monitor,
    EventType, AlertSeverity, LogLevel, CorrelationContext, create_correlation_id,
    get_logger, get_alert_manager, get_status_monitor
)
from .core.security import (
    UserContext, UserRole, Permission,
    SecurityValidator, PasswordHasher, RateLimiter,
    requires_permission, requires_role, protect_sensitive_data,
    password_hasher, rate_limiter, get_password_hasher, get_rate_limiter
)
from .config import settings


security = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    message_bus = MessageBus()
    coordinator = EnhancedAgentCoordinator(message_bus)
    set_enhanced_coordinator(coordinator)
    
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
    
    app.state.coordinator = coordinator
    app.state.message_bus = message_bus
    app.state.virtual_try_on_service = VirtualTryOnService()
    app.state.task_queue = TaskQueue(max_concurrent=5)
    
    status_monitor.register_component("coordinator", lambda: coordinator.get_stats().get("total_workflows", 0) >= 0)
    status_monitor.register_component("agents", lambda: len(coordinator.agents) > 0)
    status_monitor.set_metric("start_time", datetime.utcnow())
    status_monitor.set_metric("requests_total", 0)
    status_monitor.set_metric("requests_failed", 0)
    
    logger.info(
        EventType.SYSTEM,
        f"Application started. Agents registered: {list(coordinator.agents.keys())}"
    )
    
    yield
    
    logger.info(
        EventType.SYSTEM,
        "Application shutting down..."
    )


app = FastAPI(
    title="服装产业AI孵化系统",
    description="基于多智能体协同的服装设计到商品全流程辅助系统 - 增强版",
    version="2.0.0",
    contact={
        "name": "AI Incubator Team",
        "email": "contact@ai-incubator.com"
    },
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> UserContext:
    if credentials:
        token = credentials.credentials
        user = UserContext(
            user_id="user_" + token[:8] if token else "anonymous",
            username="authenticated_user",
            role=UserRole.USER,
            email="user@example.com"
        )
        return user
    
    return UserContext(
        user_id="anonymous",
        username="anonymous",
        role=UserRole.ANONYMOUS
    )


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    
    rate_status = await rate_limiter.check_rate_limit(client_ip)
    if not rate_status["allowed"]:
        return JSONResponse(
            status_code=429,
            content={
                "detail": "Rate limit exceeded",
                "retry_after": rate_status["reset_seconds"]
            }
        )
    
    await rate_limiter.increment(client_ip)
    
    correlation_id = request.headers.get("X-Correlation-ID") or create_correlation_id()
    CorrelationContext.set(correlation_id)
    
    start_time = datetime.utcnow()
    
    try:
        response = await call_next(request)
        
        end_time = datetime.utcnow()
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Request-Duration"] = str(duration_ms)
        
        status_monitor.increment_metric("requests_total")
        
        if response.status_code >= 400:
            status_monitor.increment_metric("requests_failed")
        
        return response
        
    except Exception as e:
        status_monitor.increment_metric("requests_failed")
        
        logger.error(
            EventType.SYSTEM,
            f"Request error: {str(e)}",
            error=e
        )
        
        raise
    finally:
        CorrelationContext.clear()


class ProjectRequest(BaseModel):
    name: str
    user_input: str
    budget_level: Optional[str] = "medium"
    target_region: Optional[str] = "CN"
    target_audience: Optional[Dict[str, Any]] = None
    quantity: Optional[int] = 100
    priority: Optional[str] = "normal"
    
    @validator('name')
    def validate_name(cls, v):
        result = SecurityValidator.validate_project_name(v)
        if not result['valid']:
            raise ValueError('; '.join(result['errors']))
        return v
    
    @validator('budget_level')
    def validate_budget_level(cls, v):
        allowed = ["low", "medium", "high", "premium"]
        if v not in allowed:
            raise ValueError(f"Budget level must be one of: {allowed}")
        return v
    
    @validator('target_region')
    def validate_target_region(cls, v):
        allowed = ["CN", "US", "EU", "JP", "UK", "KR"]
        if v not in allowed:
            raise ValueError(f"Target region must be one of: {allowed}")
        return v


class TryOnRequest(BaseModel):
    creative_concept: Dict[str, Any]
    pattern_info: Dict[str, Any]
    user_config: Optional[Dict[str, Any]] = None


class StylingSuggestionRequest(BaseModel):
    clothing_items: List[Dict[str, Any]]
    user_config: Optional[Dict[str, Any]] = None
    occasion: Optional[str] = "日常休闲"


class WorkflowActionRequest(BaseModel):
    action: str
    reason: Optional[str] = None
    modified_by: Optional[str] = None
    modifications: Optional[Dict[str, Any]] = None
    approval_id: Optional[str] = None
    comments: Optional[str] = None
    stage_index: Optional[int] = None


class ApprovalRequestModel(BaseModel):
    approval_id: str
    approved_by: str
    comments: Optional[str] = None
    modification_request: Optional[Dict[str, Any]] = None


class ProjectStatusResponse(BaseModel):
    project_id: str
    name: str
    status: str
    current_stage: Optional[str] = None
    current_stage_index: int
    total_stages: int
    stages: Optional[List[Dict[str, Any]]] = None
    results: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str
    paused_at: Optional[str] = None
    cancelled_at: Optional[str] = None
    error: Optional[str] = None
    conversation_id: Optional[str] = None


@app.get("/")
async def root():
    return {
        "message": "欢迎使用服装产业AI孵化系统 v2.0",
        "version": "2.0.0",
        "endpoints": {
            "projects": "/api/v1/projects",
            "workflow": "/api/v1/workflow",
            "approvals": "/api/v1/approvals",
            "tryon": "/api/v1/tryon",
            "styling": "/api/v1/styling",
            "agents": "/api/v1/agents",
            "monitoring": "/api/v1/monitoring",
            "alerts": "/api/v1/alerts",
            "logs": "/api/v1/logs"
        },
        "docs": {
            "swagger": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json"
        }
    }


@app.get("/health")
async def health_check():
    coordinator = app.state.coordinator
    agents_healthy = len(coordinator.agents) > 0
    
    health_status = {
        "status": "healthy" if agents_healthy else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "agents_registered": list(coordinator.agents.keys()),
        "workflows_active": len(coordinator.workflows),
        "pending_approvals": len(coordinator.get_pending_approvals())
    }
    
    if not agents_healthy:
        health_status["warnings"] = ["No agents registered"]
    
    return health_status


@app.post("/api/v1/projects")
async def create_project(
    request: ProjectRequest,
    background_tasks: BackgroundTasks,
    user: UserContext = Depends(get_current_user)
):
    project_id = int(uuid.uuid4().hex[:8], 16)
    coordinator = app.state.coordinator
    
    user_requirements = {
        "name": request.name,
        "user_input": request.user_input,
        "budget_level": request.budget_level,
        "target_region": request.target_region,
        "target_audience": request.target_audience or {},
        "quantity": request.quantity or 100
    }
    
    priority_map = {
        "low": TaskPriority.LOW,
        "normal": TaskPriority.NORMAL,
        "high": TaskPriority.HIGH,
        "critical": TaskPriority.CRITICAL
    }
    priority = priority_map.get(request.priority, TaskPriority.NORMAL)
    
    workflow = coordinator.create_workflow(
        project_id=project_id,
        project_name=request.name,
        user_requirements=user_requirements,
        owner=user,
        priority=priority
    )
    
    logger.info(
        EventType.TASK,
        f"Project created: {project_id} ({request.name})",
        project_id=project_id,
        user_id=user.user_id
    )
    
    async def start_workflow_async():
        try:
            await coordinator.start_workflow(project_id)
        except Exception as e:
            logger.error(
                EventType.TASK,
                f"Workflow failed for project {project_id}: {e}",
                error=e,
                project_id=project_id
            )
    
    background_tasks.add_task(start_workflow_async)
    
    status = coordinator.get_workflow_status(project_id)
    
    return status


@app.get("/api/v1/projects/{project_id}")
async def get_project(
    project_id: int,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    status = coordinator.get_workflow_status(project_id)
    
    if not status:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    
    return status


@app.get("/api/v1/projects")
async def list_projects(
    status_filter: Optional[str] = None,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    workflows = []
    for project_id, workflow in coordinator.workflows.items():
        if status_filter and workflow.status.value != status_filter:
            continue
        
        workflows.append({
            "project_id": project_id,
            "project_name": workflow.project_name,
            "status": workflow.status.value,
            "current_stage": workflow.get_current_stage().stage_name if workflow.get_current_stage() else None,
            "current_stage_index": workflow.current_stage_index,
            "created_at": workflow.created_at.isoformat(),
            "updated_at": workflow.updated_at.isoformat()
        })
    
    return {
        "total": len(workflows),
        "projects": workflows
    }


@app.delete("/api/v1/projects/{project_id}")
async def delete_project(
    project_id: int,
    reason: str = "user_requested",
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    if project_id not in coordinator.workflows:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    
    workflow = coordinator.workflows[project_id]
    
    if workflow.status not in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED, WorkflowStatus.CANCELLED]:
        await coordinator.cancel_workflow(project_id, reason)
    
    del coordinator.workflows[project_id]
    
    logger.info(
        EventType.TASK,
        f"Project deleted: {project_id}",
        project_id=project_id,
        reason=reason,
        user_id=user.user_id
    )
    
    return {"message": f"项目 {project_id} 已删除", "reason": reason}


@app.post("/api/v1/workflow/{project_id}/action")
async def workflow_action(
    project_id: int,
    action_request: WorkflowActionRequest,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    if project_id not in coordinator.workflows:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    
    action = action_request.action.upper()
    
    try:
        if action == "PAUSE":
            success = await coordinator.pause_workflow(
                project_id,
                action_request.reason or "user_requested"
            )
            if not success:
                raise HTTPException(status_code=400, detail="无法暂停工作流")
            
            logger.info(
                EventType.TASK,
                f"Workflow paused: {project_id}",
                project_id=project_id,
                user_id=user.user_id
            )
            
        elif action == "RESUME":
            success = await coordinator.resume_workflow(project_id)
            if not success:
                raise HTTPException(status_code=400, detail="无法恢复工作流")
            
            logger.info(
                EventType.TASK,
                f"Workflow resumed: {project_id}",
                project_id=project_id,
                user_id=user.user_id
            )
            
        elif action == "CANCEL":
            success = await coordinator.cancel_workflow(
                project_id,
                action_request.reason or "user_requested"
            )
            if not success:
                raise HTTPException(status_code=400, detail="无法取消工作流")
            
            logger.warning(
                EventType.TASK,
                f"Workflow cancelled: {project_id}",
                project_id=project_id,
                reason=action_request.reason,
                user_id=user.user_id
            )
            
        elif action == "MODIFY":
            if not action_request.modifications:
                raise HTTPException(status_code=400, detail="缺少修改内容")
            
            success = await coordinator.modify_workflow(
                project_id,
                action_request.modifications,
                action_request.modified_by or user.user_id
            )
            if not success:
                raise HTTPException(status_code=400, detail="无法修改工作流")
            
            logger.info(
                EventType.TASK,
                f"Workflow modified: {project_id}",
                project_id=project_id,
                modifications=action_request.modifications,
                user_id=user.user_id
            )
            
        elif action == "RETRY":
            success = await coordinator.retry_stage(
                project_id,
                action_request.stage_index
            )
            if not success:
                raise HTTPException(status_code=400, detail="无法重试阶段")
            
            logger.info(
                EventType.TASK,
                f"Workflow stage retried: {project_id}",
                project_id=project_id,
                stage_index=action_request.stage_index,
                user_id=user.user_id
            )
            
        elif action == "SKIP":
            success = await coordinator.skip_stage(
                project_id,
                action_request.reason or "user_requested"
            )
            if not success:
                raise HTTPException(status_code=400, detail="无法跳过阶段")
            
            logger.warning(
                EventType.TASK,
                f"Workflow stage skipped: {project_id}",
                project_id=project_id,
                reason=action_request.reason,
                user_id=user.user_id
            )
            
        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的操作: {action}。支持的操作: PAUSE, RESUME, CANCEL, MODIFY, RETRY, SKIP"
            )
        
        status = coordinator.get_workflow_status(project_id)
        return {
            "success": True,
            "action": action,
            "message": f"操作已执行: {action}",
            "workflow_status": status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            EventType.TASK,
            f"Workflow action error: {e}",
            error=e,
            project_id=project_id
        )
        raise HTTPException(status_code=500, detail=f"操作失败: {str(e)}")


@app.get("/api/v1/approvals")
async def list_approvals(
    approval_type: Optional[str] = None,
    status: Optional[str] = None,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    pending = coordinator.get_pending_approvals()
    
    if approval_type:
        pending = [a for a in pending if a["approval_type"] == approval_type]
    
    return {
        "total": len(pending),
        "approvals": pending
    }


@app.post("/api/v1/approvals/{approval_id}/approve")
async def approve_stage(
    approval_id: str,
    approval_request: ApprovalRequestModel,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    success = await coordinator.approve_stage(
        approval_id,
        approval_request.approved_by or user.user_id,
        approval_request.comments
    )
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"审批请求不存在或已处理: {approval_id}"
        )
    
    logger.info(
        EventType.USER,
        f"Approval approved: {approval_id}",
        approval_id=approval_id,
        approved_by=approval_request.approved_by or user.user_id
    )
    
    return {
        "success": True,
        "approval_id": approval_id,
        "action": "approved",
        "message": "审批已通过"
    }


@app.post("/api/v1/approvals/{approval_id}/reject")
async def reject_stage(
    approval_id: str,
    approval_request: ApprovalRequestModel,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    success = await coordinator.reject_stage(
        approval_id,
        approval_request.approved_by or user.user_id,
        approval_request.comments,
        approval_request.modification_request
    )
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"审批请求不存在或已处理: {approval_id}"
        )
    
    logger.warning(
        EventType.USER,
        f"Approval rejected: {approval_id}",
        approval_id=approval_id,
        rejected_by=approval_request.approved_by or user.user_id,
        has_modification=bool(approval_request.modification_request)
    )
    
    return {
        "success": True,
        "approval_id": approval_id,
        "action": "rejected",
        "message": "审批已拒绝",
        "has_modification_request": bool(approval_request.modification_request)
    }


@app.post("/api/v1/tryon")
async def virtual_try_on(
    request: TryOnRequest,
    user: UserContext = Depends(get_current_user)
):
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
        
        result = await app.state.virtual_try_on_service.generate_virtual_try_on(
            creative_concept=request.creative_concept,
            pattern_info=request.pattern_info,
            user_config=user_config
        )
        
        return result
        
    except Exception as e:
        logger.error(
            EventType.SYSTEM,
            f"Virtual try-on failed: {e}",
            error=e
        )
        raise HTTPException(status_code=500, detail=f"虚拟试穿生成失败: {str(e)}")


@app.post("/api/v1/styling")
async def get_styling_suggestions(
    request: StylingSuggestionRequest,
    user: UserContext = Depends(get_current_user)
):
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
        
        result = await app.state.virtual_try_on_service.generate_styling_suggestions(
            clothing_items=request.clothing_items,
            user_config=user_config,
            occasion=request.occasion
        )
        
        return result
        
    except Exception as e:
        logger.error(
            EventType.SYSTEM,
            f"Styling suggestion failed: {e}",
            error=e
        )
        raise HTTPException(status_code=500, detail=f"穿搭建议生成失败: {str(e)}")


@app.get("/api/v1/agents")
async def list_agents(
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    agents = coordinator.get_all_agents()
    
    return {
        "total": len(agents),
        "agents": agents
    }


@app.get("/api/v1/agents/{agent_name}/status")
async def get_agent_status(
    agent_name: str,
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    agent = coordinator.agents.get(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent {agent_name} 不存在")
    
    return agent.get_status()


@app.get("/api/v1/monitoring/status")
async def get_system_status(
    user: UserContext = Depends(get_current_user)
):
    coordinator = app.state.coordinator
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "metrics": status_monitor.get_metrics(),
        "components": status_monitor._component_statuses,
        "coordinator_stats": coordinator.get_stats(),
        "agents": [
            {"name": name, "state": agent.state.value}
            for name, agent in coordinator.agents.items()
        ]
    }


@app.get("/api/v1/monitoring/metrics")
async def get_metrics(
    user: UserContext = Depends(get_current_user)
):
    return status_monitor.get_metrics()


@app.get("/api/v1/alerts")
async def list_alerts(
    min_severity: str = "low",
    acknowledged: Optional[bool] = None,
    user: UserContext = Depends(get_current_user)
):
    severity_map = {
        "low": AlertSeverity.LOW,
        "medium": AlertSeverity.MEDIUM,
        "high": AlertSeverity.HIGH,
        "critical": AlertSeverity.CRITICAL
    }
    
    min_severity_enum = severity_map.get(min_severity, AlertSeverity.LOW)
    
    alerts = alert_manager.get_unacknowledged_alerts(min_severity_enum)
    
    if acknowledged is not None:
        if acknowledged:
            alerts = [a for a in alert_manager._alerts.values() if a.acknowledged]
    
    return {
        "total": len(alerts),
        "alerts": [alert.to_dict() for alert in alerts]
    }


@app.post("/api/v1/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    acknowledged_by: str = "system",
    user: UserContext = Depends(get_current_user)
):
    success = await alert_manager.acknowledge_alert(alert_id, acknowledged_by)
    
    if not success:
        raise HTTPException(status_code=404, detail=f"告警 {alert_id} 不存在")
    
    return {
        "success": True,
        "alert_id": alert_id,
        "acknowledged_by": acknowledged_by,
        "message": "告警已确认"
    }


@app.get("/api/v1/logs")
async def get_logs(
    level: Optional[str] = None,
    event_type: Optional[str] = None,
    count: int = Query(100, ge=1, le=1000),
    user: UserContext = Depends(get_current_user)
):
    log_level_map = {
        "debug": LogLevel.DEBUG,
        "info": LogLevel.INFO,
        "warning": LogLevel.WARNING,
        "error": LogLevel.ERROR,
        "critical": LogLevel.CRITICAL
    }
    
    event_type_map = {
        "system": EventType.SYSTEM,
        "agent": EventType.AGENT,
        "task": EventType.TASK,
        "api": EventType.API,
        "database": EventType.DATABASE,
        "negotiation": EventType.NEGOTIATION,
        "user": EventType.USER,
        "security": EventType.SECURITY
    }
    
    log_level = log_level_map.get(level.lower()) if level else None
    event_type_enum = event_type_map.get(event_type.lower()) if event_type else None
    
    logs = logger.get_recent_logs(
        count=count,
        level=log_level,
        event_type=event_type_enum
    )
    
    return {
        "total": len(logs),
        "logs": [log.to_dict() for log in logs]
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
    from .services.virtual_try_on_service import BODY_TYPE_DATA
    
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
    from .services.virtual_try_on_service import SKIN_TONE_COLOR_MATCHING
    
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
async def global_exception_handler(request: Request, exc):
    error_id = str(uuid.uuid4())[:8]
    
    logger.error(
        EventType.SYSTEM,
        f"Global exception [{error_id}]: {str(exc)}",
        error=exc,
        error_id=error_id
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "服务器内部错误",
            "error_id": error_id,
            "type": type(exc).__name__
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail
        }
    )


@app.exception_handler(ValueError)
async def validation_exception_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=400,
        content={
            "detail": str(exc),
            "type": "ValidationError"
        }
    )
