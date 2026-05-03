from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from backend.app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="created")  # created, analyzing, designing, reviewing, completed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    concepts = relationship("CreativeConcept", back_populates="project", cascade="all, delete-orphan")
    patterns = relationship("Pattern", back_populates="project", cascade="all, delete-orphan")
    marketing_plans = relationship("MarketingPlan", back_populates="project", cascade="all, delete-orphan")
    virtual_try_ons = relationship("VirtualTryOn", back_populates="project", cascade="all, delete-orphan")
    supply_chain_estimates = relationship("SupplyChainEstimate", back_populates="project", cascade="all, delete-orphan")

class CreativeConcept(Base):
    __tablename__ = "creative_concepts"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    theme = Column(String(255), nullable=False)
    style = Column(String(100), nullable=False)
    target_audience = Column(Text, nullable=True)
    color_palette = Column(JSON, default=list)
    inspiration_sources = Column(JSON, default=list)
    design_description = Column(Text, nullable=False)
    mood_board_url = Column(String(500), nullable=True)
    status = Column(String(50), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="concepts")

class Pattern(Base):
    __tablename__ = "patterns"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    concept_id = Column(Integer, ForeignKey("creative_concepts.id"))
    garment_type = Column(String(100), nullable=False)
    size_specs = Column(JSON, default=dict)
    fabric_type = Column(String(100), nullable=False)
    fabric_requirements = Column(Text, nullable=True)
    pattern_description = Column(Text, nullable=False)
    technical_drawing_url = Column(String(500), nullable=True)
    measurements = Column(JSON, default=dict)
    construction_notes = Column(Text, nullable=True)
    status = Column(String(50), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="patterns")

class MarketingPlan(Base):
    __tablename__ = "marketing_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    target_market = Column(Text, nullable=False)
    price_strategy = Column(JSON, default=dict)
    distribution_channels = Column(JSON, default=list)
    marketing_messaging = Column(Text, nullable=True)
    campaign_ideas = Column(JSON, default=list)
    swot_analysis = Column(JSON, default=dict)
    competitive_analysis = Column(Text, nullable=True)
    status = Column(String(50), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="marketing_plans")

class VirtualTryOn(Base):
    __tablename__ = "virtual_try_ons"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    pattern_id = Column(Integer, ForeignKey("patterns.id"))
    model_type = Column(String(50), default="standard")
    try_on_image_url = Column(String(500), nullable=True)
    rendered_image_urls = Column(JSON, default=list)
    fit_analysis = Column(Text, nullable=True)
    adjustments_needed = Column(JSON, default=list)
    status = Column(String(50), default="processing")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="virtual_try_ons")

class SupplyChainEstimate(Base):
    __tablename__ = "supply_chain_estimates"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    pattern_id = Column(Integer, ForeignKey("patterns.id"))
    quantity = Column(Integer, default=100)
    fabric_cost_estimate = Column(Float, nullable=True)
    labor_cost_estimate = Column(Float, nullable=True)
    total_cost_estimate = Column(Float, nullable=True)
    production_days_estimate = Column(Integer, nullable=True)
    shipping_days_estimate = Column(Integer, nullable=True)
    total_days_estimate = Column(Integer, nullable=True)
    supplier_suggestions = Column(JSON, default=list)
    material_availability = Column(Text, nullable=True)
    risk_assessment = Column(Text, nullable=True)
    status = Column(String(50), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="supply_chain_estimates")

class AgentMessage(Base):
    __tablename__ = "agent_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    sender_agent = Column(String(100), nullable=False)
    receiver_agent = Column(String(100), nullable=True)
    message_type = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    metadata = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
