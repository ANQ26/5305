from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
import uuid
import asyncio
from collections import defaultdict


class NegotiationType(Enum):
    STYLE_SELECTION = "style_selection"
    COLOR_PALETTE = "color_palette"
    FABRIC_SELECTION = "fabric_selection"
    PRICING_STRATEGY = "pricing_strategy"
    DESIGN_TRADEOFF = "design_tradeoff"
    RESOURCE_ALLOCATION = "resource_allocation"
    TASK_PRIORITIZATION = "task_prioritization"
    CONFLICT_RESOLUTION = "conflict_resolution"


class NegotiationStatus(Enum):
    INITIATED = "initiated"
    PROPOSING = "proposing"
    VOTING = "voting"
    RESOLVING = "resolving"
    AGREED = "agreed"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


class VoteValue(Enum):
    APPROVE = "approve"
    REJECT = "reject"
    ABSTAIN = "abstain"


@dataclass
class Proposal:
    proposal_id: str
    negotiation_id: str
    proposer: str
    content: Dict[str, Any]
    rationale: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    votes: Dict[str, VoteValue] = field(default_factory=dict)
    supporting_evidence: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "proposal_id": self.proposal_id,
            "negotiation_id": self.negotiation_id,
            "proposer": self.proposer,
            "content": self.content,
            "rationale": self.rationale,
            "timestamp": self.timestamp.isoformat(),
            "votes": {k: v.value for k, v in self.votes.items()},
            "supporting_evidence": self.supporting_evidence
        }


@dataclass
class Negotiation:
    negotiation_id: str
    negotiation_type: NegotiationType
    initiator: str
    participants: List[str]
    topic: str
    context: Dict[str, Any]
    status: NegotiationStatus = NegotiationStatus.INITIATED
    proposals: List[Proposal] = field(default_factory=list)
    winning_proposal: Optional[Proposal] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    timeout_seconds: int = 120
    
    def add_proposal(self, proposal: Proposal) -> None:
        self.proposals.append(proposal)
        self.updated_at = datetime.utcnow()
    
    def add_vote(self, proposal_id: str, voter: str, vote: VoteValue) -> bool:
        for proposal in self.proposals:
            if proposal.proposal_id == proposal_id:
                proposal.votes[voter] = vote
                self.updated_at = datetime.utcnow()
                return True
        return False
    
    def get_vote_results(self) -> Dict[str, Dict[str, int]]:
        results = {}
        for proposal in self.proposals:
            vote_count = {
                "approve": 0,
                "reject": 0,
                "abstain": 0
            }
            for vote in proposal.votes.values():
                vote_count[vote.value] += 1
            results[proposal.proposal_id] = vote_count
        return results
    
    def determine_winner(self, majority_threshold: float = 0.5) -> Optional[Proposal]:
        if not self.proposals:
            return None
        
        vote_results = self.get_vote_results()
        total_participants = len(self.participants)
        
        max_approve = -1
        winning_proposal = None
        
        for proposal in self.proposals:
            vote_count = vote_results.get(proposal.proposal_id, {"approve": 0, "reject": 0, "abstain": 0})
            approve_count = vote_count["approve"]
            
            if approve_count > max_approve:
                max_approve = approve_count
                winning_proposal = proposal
        
        if winning_proposal and max_approve >= total_participants * majority_threshold:
            self.winning_proposal = winning_proposal
            self.status = NegotiationStatus.AGREED
            return winning_proposal
        
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "negotiation_id": self.negotiation_id,
            "negotiation_type": self.negotiation_type.value,
            "initiator": self.initiator,
            "participants": self.participants,
            "topic": self.topic,
            "context": self.context,
            "status": self.status.value,
            "proposals": [p.to_dict() for p in self.proposals],
            "winning_proposal": self.winning_proposal.to_dict() if self.winning_proposal else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "timeout_seconds": self.timeout_seconds
        }


@dataclass
class Conversation:
    conversation_id: str
    project_id: Optional[int]
    participants: List[str]
    messages: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_message(self, message: Dict[str, Any]) -> None:
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
    
    def get_messages_by_sender(self, sender: str) -> List[Dict[str, Any]]:
        return [m for m in self.messages if m.get("sender") == sender]
    
    def get_messages_by_type(self, message_type: str) -> List[Dict[str, Any]]:
        return [m for m in self.messages if m.get("message_type") == message_type]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "project_id": self.project_id,
            "participants": self.participants,
            "message_count": len(self.messages),
            "messages": self.messages,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata
        }


class EnhancedMessageType(str, Enum):
    NEGOTIATION_INITIATE = "negotiation_initiate"
    NEGOTIATION_PROPOSAL = "negotiation_proposal"
    NEGOTIATION_VOTE = "negotiation_vote"
    NEGOTIATION_RESULT = "negotiation_result"
    QUERY_REQUEST = "query_request"
    QUERY_RESPONSE = "query_response"
    COLLABORATION_REQUEST = "collaboration_request"
    COLLABORATION_RESPONSE = "collaboration_response"
    STATUS_UPDATE = "status_update"
    CONFLICT_NOTIFICATION = "conflict_notification"
    RESOLUTION_PROPOSAL = "resolution_proposal"
    ACKNOWLEDGMENT = "acknowledgment"


class NegotiationManager:
    
    def __init__(self, message_bus):
        self.message_bus = message_bus
        self.negotiations: Dict[str, Negotiation] = {}
        self.conversations: Dict[str, Conversation] = {}
        self._negotiation_tasks: Dict[str, asyncio.Task] = {}
        self._negotiation_callbacks: Dict[str, Callable] = {}
    
    def create_conversation(
        self,
        project_id: Optional[int],
        participants: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Conversation:
        conversation_id = str(uuid.uuid4())[:12]
        conversation = Conversation(
            conversation_id=conversation_id,
            project_id=project_id,
            participants=participants,
            metadata=metadata or {}
        )
        self.conversations[conversation_id] = conversation
        return conversation
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        return self.conversations.get(conversation_id)
    
    async def initiate_negotiation(
        self,
        negotiation_type: NegotiationType,
        initiator: str,
        participants: List[str],
        topic: str,
        context: Dict[str, Any],
        project_id: Optional[int] = None,
        timeout_seconds: int = 120,
        callback: Optional[Callable] = None
    ) -> Negotiation:
        negotiation_id = str(uuid.uuid4())[:12]
        
        negotiation = Negotiation(
            negotiation_id=negotiation_id,
            negotiation_type=negotiation_type,
            initiator=initiator,
            participants=participants,
            topic=topic,
            context=context,
            timeout_seconds=timeout_seconds
        )
        
        self.negotiations[negotiation_id] = negotiation
        
        if callback:
            self._negotiation_callbacks[negotiation_id] = callback
        
        conversation = self.create_conversation(
            project_id=project_id,
            participants=participants,
            metadata={"negotiation_id": negotiation_id}
        )
        
        negotiation_message = {
            "action": "initiate_negotiation",
            "negotiation_id": negotiation_id,
            "negotiation_type": negotiation_type.value,
            "topic": topic,
            "context": context,
            "participants": participants,
            "timeout_seconds": timeout_seconds,
            "conversation_id": conversation.conversation_id
        }
        
        for participant in participants:
            if participant != initiator:
                await self.message_bus.publish({
                    "sender": initiator,
                    "receiver": participant,
                    "message_type": EnhancedMessageType.NEGOTIATION_INITIATE.value,
                    "content": negotiation_message,
                    "conversation_id": conversation.conversation_id,
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        negotiation.status = NegotiationStatus.PROPOSING
        
        timeout_task = asyncio.create_task(
            self._negotiation_timeout(negotiation_id, timeout_seconds)
        )
        self._negotiation_tasks[negotiation_id] = timeout_task
        
        return negotiation
    
    async def _negotiation_timeout(self, negotiation_id: str, timeout_seconds: int):
        await asyncio.sleep(timeout_seconds)
        
        if negotiation_id not in self.negotiations:
            return
        
        negotiation = self.negotiations[negotiation_id]
        
        if negotiation.status not in [NegotiationStatus.AGREED, NegotiationStatus.REJECTED]:
            negotiation.status = NegotiationStatus.TIMEOUT
            negotiation.updated_at = datetime.utcnow()
            
            callback = self._negotiation_callbacks.pop(negotiation_id, None)
            if callback:
                await self._invoke_callback(callback, negotiation)
    
    async def submit_proposal(
        self,
        negotiation_id: str,
        proposer: str,
        content: Dict[str, Any],
        rationale: str,
        supporting_evidence: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[Proposal]:
        if negotiation_id not in self.negotiations:
            return None
        
        negotiation = self.negotiations[negotiation_id]
        
        if proposer not in negotiation.participants:
            return None
        
        proposal_id = str(uuid.uuid4())[:8]
        proposal = Proposal(
            proposal_id=proposal_id,
            negotiation_id=negotiation_id,
            proposer=proposer,
            content=content,
            rationale=rationale,
            supporting_evidence=supporting_evidence or []
        )
        
        negotiation.add_proposal(proposal)
        negotiation.status = NegotiationStatus.VOTING
        
        conversation_id = None
        for conv in self.conversations.values():
            if conv.metadata.get("negotiation_id") == negotiation_id:
                conversation_id = conv.conversation_id
                conv.add_message({
                    "sender": proposer,
                    "message_type": "proposal",
                    "content": proposal.to_dict(),
                    "timestamp": datetime.utcnow().isoformat()
                })
                break
        
        proposal_message = {
            "action": "new_proposal",
            "negotiation_id": negotiation_id,
            "proposal": proposal.to_dict()
        }
        
        for participant in negotiation.participants:
            if participant != proposer:
                await self.message_bus.publish({
                    "sender": proposer,
                    "receiver": participant,
                    "message_type": EnhancedMessageType.NEGOTIATION_PROPOSAL.value,
                    "content": proposal_message,
                    "conversation_id": conversation_id,
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        return proposal
    
    async def cast_vote(
        self,
        negotiation_id: str,
        proposal_id: str,
        voter: str,
        vote: VoteValue
    ) -> bool:
        if negotiation_id not in self.negotiations:
            return False
        
        negotiation = self.negotiations[negotiation_id]
        
        if voter not in negotiation.participants:
            return False
        
        success = negotiation.add_vote(proposal_id, voter, vote)
        if not success:
            return False
        
        conversation_id = None
        for conv in self.conversations.values():
            if conv.metadata.get("negotiation_id") == negotiation_id:
                conversation_id = conv.conversation_id
                conv.add_message({
                    "sender": voter,
                    "message_type": "vote",
                    "content": {
                        "proposal_id": proposal_id,
                        "vote": vote.value
                    },
                    "timestamp": datetime.utcnow().isoformat()
                })
                break
        
        all_voted = all(
            any(voter in p.votes for p in negotiation.proposals)
            for voter in negotiation.participants
        )
        
        if all_voted:
            negotiation.status = NegotiationStatus.RESOLVING
            winner = negotiation.determine_winner()
            
            result_message = {
                "action": "negotiation_result",
                "negotiation_id": negotiation_id,
                "status": negotiation.status.value,
                "winning_proposal": winner.to_dict() if winner else None,
                "vote_results": negotiation.get_vote_results()
            }
            
            for participant in negotiation.participants:
                await self.message_bus.publish({
                    "sender": "negotiation_manager",
                    "receiver": participant,
                    "message_type": EnhancedMessageType.NEGOTIATION_RESULT.value,
                    "content": result_message,
                    "conversation_id": conversation_id,
                    "timestamp": datetime.utcnow().isoformat()
                })
            
            if winner:
                callback = self._negotiation_callbacks.pop(negotiation_id, None)
                if callback:
                    await self._invoke_callback(callback, negotiation)
                
                if negotiation_id in self._negotiation_tasks:
                    self._negotiation_tasks[negotiation_id].cancel()
            
        return True
    
    async def _invoke_callback(self, callback: Callable, negotiation: Negotiation):
        try:
            if asyncio.iscoroutinefunction(callback):
                await callback(negotiation)
            else:
                callback(negotiation)
        except Exception as e:
            print(f"Negotiation callback error: {e}")
    
    def get_negotiation(self, negotiation_id: str) -> Optional[Negotiation]:
        return self.negotiations.get(negotiation_id)
    
    def get_active_negotiations(self) -> List[Negotiation]:
        return [
            n for n in self.negotiations.values()
            if n.status not in [NegotiationStatus.AGREED, NegotiationStatus.REJECTED, NegotiationStatus.TIMEOUT]
        ]
    
    def cancel_negotiation(self, negotiation_id: str, reason: str = "cancelled_by_user") -> bool:
        if negotiation_id not in self.negotiations:
            return False
        
        negotiation = self.negotiations[negotiation_id]
        negotiation.status = NegotiationStatus.REJECTED
        negotiation.updated_at = datetime.utcnow()
        
        if negotiation_id in self._negotiation_tasks:
            self._negotiation_tasks[negotiation_id].cancel()
        
        return True
    
    def get_negotiation_statistics(self) -> Dict[str, Any]:
        status_counts = defaultdict(int)
        type_counts = defaultdict(int)
        
        for negotiation in self.negotiations.values():
            status_counts[negotiation.status.value] += 1
            type_counts[negotiation.negotiation_type.value] += 1
        
        return {
            "total_negotiations": len(self.negotiations),
            "active_negotiations": len(self.get_active_negotiations()),
            "status_distribution": dict(status_counts),
            "type_distribution": dict(type_counts),
            "total_conversations": len(self.conversations)
        }
