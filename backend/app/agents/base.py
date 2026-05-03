from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
import json
import asyncio
from enum import Enum

class MessageType(Enum):
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    QUERY = "query"
    PROPOSAL = "proposal"
    DECISION = "decision"

class AgentMessage:
    def __init__(
        self,
        sender: str,
        receiver: Optional[str],
        message_type: MessageType,
        content: Dict[str, Any],
        conversation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.sender = sender
        self.receiver = receiver
        self.message_type = message_type
        self.content = content
        self.conversation_id = conversation_id
        self.metadata = metadata or {}
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "message_type": self.message_type.value,
            "content": self.content,
            "conversation_id": self.conversation_id,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMessage":
        return cls(
            sender=data["sender"],
            receiver=data.get("receiver"),
            message_type=MessageType(data["message_type"]),
            content=data["content"],
            conversation_id=data.get("conversation_id"),
            metadata=data.get("metadata")
        )

class AgentState(Enum):
    IDLE = "idle"
    WORKING = "working"
    WAITING = "waiting"
    COMPLETED = "completed"
    ERROR = "error"

class BaseAgent(ABC):
    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        name: str,
        description: str = ""
    ):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.name = name
        self.description = description
        self.state = AgentState.IDLE
        self.current_task: Optional[Dict[str, Any]] = None
        self.message_handlers: Dict[MessageType, Callable] = {}
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        self.message_handlers[MessageType.REQUEST] = self._handle_request
        self.message_handlers[MessageType.RESPONSE] = self._handle_response
        self.message_handlers[MessageType.NOTIFICATION] = self._handle_notification
        self.message_handlers[MessageType.QUERY] = self._handle_query
        self.message_handlers[MessageType.PROPOSAL] = self._handle_proposal
        self.message_handlers[MessageType.DECISION] = self._handle_decision
    
    async def send_message(
        self,
        message_bus,
        receiver: str,
        message_type: MessageType,
        content: Dict[str, Any],
        conversation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        message = AgentMessage(
            sender=self.agent_id,
            receiver=receiver,
            message_type=message_type,
            content=content,
            conversation_id=conversation_id,
            metadata=metadata
        )
        await message_bus.publish(message)
        return message
    
    async def receive_message(self, message: AgentMessage):
        handler = self.message_handlers.get(message.message_type)
        if handler:
            await handler(message)
        else:
            await self._handle_unknown_message(message)
    
    async def _handle_request(self, message: AgentMessage):
        pass
    
    async def _handle_response(self, message: AgentMessage):
        pass
    
    async def _handle_notification(self, message: AgentMessage):
        pass
    
    async def _handle_query(self, message: AgentMessage):
        pass
    
    async def _handle_proposal(self, message: AgentMessage):
        pass
    
    async def _handle_decision(self, message: AgentMessage):
        pass
    
    async def _handle_unknown_message(self, message: AgentMessage):
        pass
    
    @abstractmethod
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    async def collaborate(self, other_agents: List[str], task: Dict[str, Any]) -> Dict[str, Any]:
        pass
    
    def get_status(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "name": self.name,
            "description": self.description,
            "state": self.state.value,
            "current_task": self.current_task
        }

class MessageBus:
    def __init__(self):
        self.subscribers: Dict[str, List[Callable]] = {}
        self.message_history: List[AgentMessage] = []
    
    def subscribe(self, agent_id: str, handler: Callable):
        if agent_id not in self.subscribers:
            self.subscribers[agent_id] = []
        self.subscribers[agent_id].append(handler)
    
    def unsubscribe(self, agent_id: str, handler: Callable):
        if agent_id in self.subscribers:
            self.subscribers[agent_id] = [
                h for h in self.subscribers[agent_id] if h != handler
            ]
    
    async def publish(self, message: AgentMessage):
        self.message_history.append(message)
        
        if message.receiver:
            handlers = self.subscribers.get(message.receiver, [])
            for handler in handlers:
                await handler(message)
        else:
            for agent_id, handlers in self.subscribers.items():
                if agent_id != message.sender:
                    for handler in handlers:
                        await handler(message)
    
    def get_conversation_history(self, conversation_id: str) -> List[AgentMessage]:
        return [
            msg for msg in self.message_history
            if msg.conversation_id == conversation_id
        ]
    
    def get_agent_history(self, agent_id: str) -> List[AgentMessage]:
        return [
            msg for msg in self.message_history
            if msg.sender == agent_id or msg.receiver == agent_id
        ]
