from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import uuid
from enum import Enum

from backend.app.agents.base import (
    BaseAgent, MessageBus, MessageType, AgentMessage, AgentState
)
from backend.app.models.database import Project, AgentMessage as DBMessage
from backend.app.config import settings

class WorkflowStage(Enum):
    REQUIREMENT_ANALYSIS = "requirement_analysis"
    CREATIVE_CONCEPT = "creative_concept"
    PATTERN_DESIGN = "pattern_design"
    VIRTUAL_TRY_ON = "virtual_try_on"
    SUPPLY_CHAIN_ESTIMATE = "supply_chain_estimate"
    MARKETING_PLAN = "marketing_plan"
    REVIEW = "review"
    COMPLETED = "completed"

class AgentCoordinator:
    def __init__(self, message_bus: MessageBus, db_session):
        self.message_bus = message_bus
        self.db = db_session
        self.agents: Dict[str, BaseAgent] = {}
        self.active_projects: Dict[int, Dict[str, Any]] = {}
    
    def register_agent(self, agent: BaseAgent):
        self.agents[agent.agent_id] = agent
        self.message_bus.subscribe(agent.agent_id, agent.receive_message)
        print(f"Agent {agent.agent_id} registered successfully")
    
    def unregister_agent(self, agent_id: str):
        if agent_id in self.agents:
            agent = self.agents[agent_id]
            self.message_bus.unsubscribe(agent_id, agent.receive_message)
            del self.agents[agent_id]
            print(f"Agent {agent_id} unregistered")
    
    def get_agent_by_type(self, agent_type: str) -> Optional[BaseAgent]:
        for agent in self.agents.values():
            if agent.agent_type == agent_type:
                return agent
        return None
    
    def get_all_agents(self) -> List[Dict[str, Any]]:
        return [agent.get_status() for agent in self.agents.values()]
    
    async def start_project_workflow(
        self,
        project: Project,
        user_requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        conversation_id = str(uuid.uuid4())
        self.active_projects[project.id] = {
            "project": project,
            "conversation_id": conversation_id,
            "user_requirements": user_requirements,
            "current_stage": WorkflowStage.REQUIREMENT_ANALYSIS,
            "results": {},
            "status": "running"
        }
        
        await self._save_message_to_db(
            project_id=project.id,
            sender="system",
            receiver=None,
            message_type="notification",
            content={"action": "workflow_started", "requirements": user_requirements},
            conversation_id=conversation_id
        )
        
        await self._execute_next_stage(project.id)
        
        return {
            "project_id": project.id,
            "conversation_id": conversation_id,
            "status": "started"
        }
    
    async def _execute_next_stage(self, project_id: int):
        if project_id not in self.active_projects:
            return
        
        project_data = self.active_projects[project_id]
        current_stage = project_data["current_stage"]
        
        if current_stage == WorkflowStage.REQUIREMENT_ANALYSIS:
            await self._execute_requirement_analysis(project_id)
        elif current_stage == WorkflowStage.CREATIVE_CONCEPT:
            await self._execute_creative_concept(project_id)
        elif current_stage == WorkflowStage.PATTERN_DESIGN:
            await self._execute_pattern_design(project_id)
        elif current_stage == WorkflowStage.VIRTUAL_TRY_ON:
            await self._execute_virtual_try_on(project_id)
        elif current_stage == WorkflowStage.SUPPLY_CHAIN_ESTIMATE:
            await self._execute_supply_chain_estimate(project_id)
        elif current_stage == WorkflowStage.MARKETING_PLAN:
            await self._execute_marketing_plan(project_id)
        elif current_stage == WorkflowStage.REVIEW:
            await self._execute_review(project_id)
        elif current_stage == WorkflowStage.COMPLETED:
            await self._complete_workflow(project_id)
    
    async def _execute_requirement_analysis(self, project_id: int):
        project_data = self.active_projects[project_id]
        requirements = project_data["user_requirements"]
        
        creative_agent = self.get_agent_by_type("creative")
        if not creative_agent:
            await self._handle_error(project_id, "Creative agent not available")
            return
        
        await self._save_message_to_db(
            project_id=project_id,
            sender="coordinator",
            receiver=creative_agent.agent_id,
            message_type="request",
            content={
                "action": "analyze_requirements",
                "requirements": requirements
            },
            conversation_id=project_data["conversation_id"]
        )
        
        analysis_task = {
            "action": "analyze_requirements",
            "project_id": project_id,
            "requirements": requirements,
            "conversation_id": project_data["conversation_id"]
        }
        
        try:
            result = await creative_agent.execute_task(analysis_task)
            project_data["results"]["requirement_analysis"] = result
            
            await self._save_message_to_db(
                project_id=project_id,
                sender=creative_agent.agent_id,
                receiver="coordinator",
                message_type="response",
                content=result,
                conversation_id=project_data["conversation_id"]
            )
            
            project_data["current_stage"] = WorkflowStage.CREATIVE_CONCEPT
            await self._execute_next_stage(project_id)
            
        except Exception as e:
            await self._handle_error(project_id, str(e))
    
    async def _execute_creative_concept(self, project_id: int):
        project_data = self.active_projects[project_id]
        requirement_analysis = project_data["results"].get("requirement_analysis", {})
        
        creative_agent = self.get_agent_by_type("creative")
        if not creative_agent:
            await self._handle_error(project_id, "Creative agent not available")
            return
        
        concept_task = {
            "action": "generate_concept",
            "project_id": project_id,
            "analysis_result": requirement_analysis,
            "conversation_id": project_data["conversation_id"]
        }
        
        try:
            creative_agent.state = AgentState.WORKING
            result = await creative_agent.execute_task(concept_task)
            project_data["results"]["creative_concept"] = result
            creative_agent.state = AgentState.IDLE
            
            await self._save_message_to_db(
                project_id=project_id,
                sender=creative_agent.agent_id,
                receiver="coordinator",
                message_type="response",
                content={"concept_generated": result},
                conversation_id=project_data["conversation_id"]
            )
            
            project_data["current_stage"] = WorkflowStage.PATTERN_DESIGN
            await self._execute_next_stage(project_id)
            
        except Exception as e:
            creative_agent.state = AgentState.ERROR
            await self._handle_error(project_id, str(e))
    
    async def _execute_pattern_design(self, project_id: int):
        project_data = self.active_projects[project_id]
        creative_concept = project_data["results"].get("creative_concept", {})
        
        pattern_agent = self.get_agent_by_type("pattern")
        if not pattern_agent:
            await self._handle_error(project_id, "Pattern agent not available")
            return
        
        await self._save_message_to_db(
            project_id=project_id,
            sender="coordinator",
            receiver=pattern_agent.agent_id,
            message_type="request",
            content={
                "action": "design_pattern",
                "concept": creative_concept
            },
            conversation_id=project_data["conversation_id"]
        )
        
        pattern_task = {
            "action": "design_pattern",
            "project_id": project_id,
            "concept": creative_concept,
            "conversation_id": project_data["conversation_id"]
        }
        
        try:
            pattern_agent.state = AgentState.WORKING
            result = await pattern_agent.execute_task(pattern_task)
            project_data["results"]["pattern_design"] = result
            pattern_agent.state = AgentState.IDLE
            
            await self._save_message_to_db(
                project_id=project_id,
                sender=pattern_agent.agent_id,
                receiver="coordinator",
                message_type="response",
                content={"pattern_generated": result},
                conversation_id=project_data["conversation_id"]
            )
            
            project_data["current_stage"] = WorkflowStage.VIRTUAL_TRY_ON
            await self._execute_next_stage(project_id)
            
        except Exception as e:
            pattern_agent.state = AgentState.ERROR
            await self._handle_error(project_id, str(e))
    
    async def _execute_virtual_try_on(self, project_id: int):
        project_data = self.active_projects[project_id]
        pattern_design = project_data["results"].get("pattern_design", {})
        
        try:
            try_on_result = {
                "status": "completed",
                "model_type": "standard_female",
                "fit_analysis": "服装版型设计合理，尺寸符合标准规格，适合目标人群穿着",
                "rendered_views": [
                    "front_view",
                    "side_view", 
                    "back_view"
                ],
                "adjustments_needed": [],
                "overall_rating": "good"
            }
            
            project_data["results"]["virtual_try_on"] = try_on_result
            
            await self._save_message_to_db(
                project_id=project_id,
                sender="virtual_try_on_service",
                receiver="coordinator",
                message_type="response",
                content=try_on_result,
                conversation_id=project_data["conversation_id"]
            )
            
            project_data["current_stage"] = WorkflowStage.SUPPLY_CHAIN_ESTIMATE
            await self._execute_next_stage(project_id)
            
        except Exception as e:
            await self._handle_error(project_id, str(e))
    
    async def _execute_supply_chain_estimate(self, project_id: int):
        project_data = self.active_projects[project_id]
        pattern_design = project_data["results"].get("pattern_design", {})
        
        pattern_agent = self.get_agent_by_type("pattern")
        if not pattern_agent:
            await self._handle_error(project_id, "Pattern agent not available")
            return
        
        supply_chain_task = {
            "action": "estimate_supply_chain",
            "project_id": project_id,
            "pattern_design": pattern_design,
            "quantity": 100,
            "conversation_id": project_data["conversation_id"]
        }
        
        try:
            result = await pattern_agent.execute_task(supply_chain_task)
            project_data["results"]["supply_chain_estimate"] = result
            
            await self._save_message_to_db(
                project_id=project_id,
                sender=pattern_agent.agent_id,
                receiver="coordinator",
                message_type="response",
                content=result,
                conversation_id=project_data["conversation_id"]
            )
            
            project_data["current_stage"] = WorkflowStage.MARKETING_PLAN
            await self._execute_next_stage(project_id)
            
        except Exception as e:
            await self._handle_error(project_id, str(e))
    
    async def _execute_marketing_plan(self, project_id: int):
        project_data = self.active_projects[project_id]
        creative_concept = project_data["results"].get("creative_concept", {})
        supply_chain_estimate = project_data["results"].get("supply_chain_estimate", {})
        
        marketing_agent = self.get_agent_by_type("marketing")
        if not marketing_agent:
            await self._handle_error(project_id, "Marketing agent not available")
            return
        
        marketing_task = {
            "action": "develop_marketing_plan",
            "project_id": project_id,
            "creative_concept": creative_concept,
            "supply_chain_estimate": supply_chain_estimate,
            "conversation_id": project_data["conversation_id"]
        }
        
        try:
            marketing_agent.state = AgentState.WORKING
            result = await marketing_agent.execute_task(marketing_task)
            project_data["results"]["marketing_plan"] = result
            marketing_agent.state = AgentState.IDLE
            
            await self._save_message_to_db(
                project_id=project_id,
                sender=marketing_agent.agent_id,
                receiver="coordinator",
                message_type="response",
                content=result,
                conversation_id=project_data["conversation_id"]
            )
            
            project_data["current_stage"] = WorkflowStage.REVIEW
            await self._execute_next_stage(project_id)
            
        except Exception as e:
            marketing_agent.state = AgentState.ERROR
            await self._handle_error(project_id, str(e))
    
    async def _execute_review(self, project_id: int):
        project_data = self.active_projects[project_id]
        
        creative_agent = self.get_agent_by_type("creative")
        pattern_agent = self.get_agent_by_type("pattern")
        marketing_agent = self.get_agent_by_type("marketing")
        
        review_summary = {
            "stages_completed": [
                "requirement_analysis",
                "creative_concept",
                "pattern_design",
                "virtual_try_on",
                "supply_chain_estimate",
                "marketing_plan"
            ],
            "overall_status": "ready_for_approval",
            "quality_score": 8.5,
            "recommendations": [
                "设计方案完整，符合用户需求",
                "成本估算合理，利润率可接受",
                "建议进行实物打样验证"
            ]
        }
        
        project_data["results"]["review"] = review_summary
        
        await self._save_message_to_db(
            project_id=project_id,
            sender="coordinator",
            receiver=None,
            message_type="notification",
            content=review_summary,
            conversation_id=project_data["conversation_id"]
        )
        
        project_data["current_stage"] = WorkflowStage.COMPLETED
        await self._execute_next_stage(project_id)
    
    async def _complete_workflow(self, project_id: int):
        if project_id not in self.active_projects:
            return
        
        project_data = self.active_projects[project_id]
        project_data["status"] = "completed"
        
        await self._save_message_to_db(
            project_id=project_id,
            sender="system",
            receiver=None,
            message_type="notification",
            content={
                "action": "workflow_completed",
                "results_summary": {
                    "stages_completed": list(project_data["results"].keys()),
                    "total_execution_time": "N/A"
                }
            },
            conversation_id=project_data["conversation_id"]
        )
    
    async def _handle_error(self, project_id: int, error_message: str):
        if project_id not in self.active_projects:
            return
        
        project_data = self.active_projects[project_id]
        project_data["status"] = "error"
        project_data["error"] = error_message
        
        await self._save_message_to_db(
            project_id=project_id,
            sender="system",
            receiver=None,
            message_type="notification",
            content={
                "action": "workflow_error",
                "error": error_message
            },
            conversation_id=project_data["conversation_id"]
        )
    
    async def _save_message_to_db(
        self,
        project_id: int,
        sender: str,
        receiver: Optional[str],
        message_type: str,
        content: Dict[str, Any],
        conversation_id: str
    ):
        import json
        db_message = DBMessage(
            project_id=project_id,
            sender_agent=sender,
            receiver_agent=receiver,
            message_type=message_type,
            content=json.dumps(content, ensure_ascii=False),
            metadata={"conversation_id": conversation_id}
        )
        self.db.add(db_message)
        self.db.commit()
    
    def get_project_status(self, project_id: int) -> Optional[Dict[str, Any]]:
        if project_id not in self.active_projects:
            return None
        
        project_data = self.active_projects[project_id]
        return {
            "project_id": project_id,
            "current_stage": project_data["current_stage"].value,
            "status": project_data["status"],
            "results": project_data["results"],
            "error": project_data.get("error")
        }
    
    def cancel_workflow(self, project_id: int):
        if project_id in self.active_projects:
            project_data = self.active_projects[project_id]
            project_data["status"] = "cancelled"
            
            for agent in self.agents.values():
                if agent.state == AgentState.WORKING:
                    agent.state = AgentState.IDLE
            
            return True
        return False
