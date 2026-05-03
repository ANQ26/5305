from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field, asdict
import logging
import logging.handlers
import json
import asyncio
import uuid
from collections import deque
import os


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EventType(str, Enum):
    SYSTEM = "system"
    AGENT = "agent"
    TASK = "task"
    API = "api"
    DATABASE = "database"
    NEGOTIATION = "negotiation"
    USER = "user"
    SECURITY = "security"


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class StructuredLog:
    log_id: str
    level: LogLevel
    event_type: EventType
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    source: str = "unknown"
    correlation_id: Optional[str] = None
    parent_id: Optional[str] = None
    project_id: Optional[int] = None
    agent_id: Optional[str] = None
    task_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    duration_ms: Optional[int] = None
    error: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "log_id": self.log_id,
            "level": self.level.value,
            "event_type": self.event_type.value,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source,
            "correlation_id": self.correlation_id,
            "parent_id": self.parent_id,
            "project_id": self.project_id,
            "agent_id": self.agent_id,
            "task_id": self.task_id,
            "metadata": self.metadata,
            "duration_ms": self.duration_ms
        }
        
        if self.error:
            result["error"] = self.error
        
        return result


@dataclass
class Alert:
    alert_id: str
    severity: AlertSeverity
    title: str
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_type: Optional[EventType] = None
    source: str = "system"
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "severity": self.severity.value,
            "title": self.title,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type.value if self.event_type else None,
            "source": self.source,
            "correlation_id": self.correlation_id,
            "metadata": self.metadata,
            "acknowledged": self.acknowledged,
            "acknowledged_by": self.acknowledged_by,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None
        }


class JSONFormatter(logging.Formatter):
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        if hasattr(record, "structured_data"):
            log_data.update(record.structured_data)
        
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info)
            }
        
        return json.dumps(log_data, ensure_ascii=False)


class CorrelationContext:
    _local = asyncio.Lock()
    _current: Dict[str, Any] = {}
    
    @classmethod
    def set(cls, correlation_id: str, parent_id: Optional[str] = None):
        cls._current = {
            "correlation_id": correlation_id,
            "parent_id": parent_id
        }
    
    @classmethod
    def get(cls) -> Dict[str, Any]:
        return cls._current.copy()
    
    @classmethod
    def clear(cls):
        cls._current = {}
    
    @classmethod
    def get_correlation_id(cls) -> Optional[str]:
        return cls._current.get("correlation_id")


def create_correlation_id() -> str:
    return str(uuid.uuid4())[:12]


def with_correlation_id(func: Callable) -> Callable:
    async def wrapper(*args, **kwargs):
        correlation_id = kwargs.pop("correlation_id", None) or create_correlation_id()
        CorrelationContext.set(correlation_id)
        
        try:
            return await func(*args, **kwargs)
        finally:
            CorrelationContext.clear()
    
    return wrapper


class StructuredLogger:
    
    def __init__(
        self,
        name: str = "app",
        log_level: LogLevel = LogLevel.INFO,
        log_file: Optional[str] = None,
        max_file_size_mb: int = 100,
        backup_count: int = 5,
        enable_console: bool = True
    ):
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, log_level.value))
        
        if self.logger.handlers:
            self.logger.handlers.clear()
        
        json_formatter = JSONFormatter()
        
        if enable_console:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(json_formatter)
            self.logger.addHandler(console_handler)
        
        if log_file:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=max_file_size_mb * 1024 * 1024,
                backupCount=backup_count,
                encoding="utf-8"
            )
            file_handler.setFormatter(json_formatter)
            self.logger.addHandler(file_handler)
        
        self._log_buffer: deque = deque(maxlen=10000)
    
    def _create_log(
        self,
        level: LogLevel,
        event_type: EventType,
        message: str,
        source: Optional[str] = None,
        project_id: Optional[int] = None,
        agent_id: Optional[str] = None,
        task_id: Optional[str] = None,
        duration_ms: Optional[int] = None,
        error: Optional[Exception] = None,
        **kwargs
    ) -> StructuredLog:
        ctx = CorrelationContext.get()
        
        error_data = None
        if error:
            error_data = {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": logging.traceback.format_exc() if error.__traceback__ else None
            }
        
        log = StructuredLog(
            log_id=str(uuid.uuid4())[:12],
            level=level,
            event_type=event_type,
            message=message,
            source=source or self.name,
            correlation_id=ctx.get("correlation_id"),
            parent_id=ctx.get("parent_id"),
            project_id=project_id,
            agent_id=agent_id,
            task_id=task_id,
            metadata=kwargs,
            duration_ms=duration_ms,
            error=error_data
        )
        
        return log
    
    def _emit_log(self, log: StructuredLog):
        log_level = getattr(logging, log.level.value)
        
        record = self.logger.makeRecord(
            self.name,
            log_level,
            "",
            0,
            log.message,
            (),
            None
        )
        record.structured_data = log.to_dict()
        
        self.logger.handle(record)
        self._log_buffer.append(log)
    
    def debug(
        self,
        event_type: EventType,
        message: str,
        **kwargs
    ):
        log = self._create_log(
            LogLevel.DEBUG,
            event_type,
            message,
            **kwargs
        )
        self._emit_log(log)
    
    def info(
        self,
        event_type: EventType,
        message: str,
        **kwargs
    ):
        log = self._create_log(
            LogLevel.INFO,
            event_type,
            message,
            **kwargs
        )
        self._emit_log(log)
    
    def warning(
        self,
        event_type: EventType,
        message: str,
        **kwargs
    ):
        log = self._create_log(
            LogLevel.WARNING,
            event_type,
            message,
            **kwargs
        )
        self._emit_log(log)
    
    def error(
        self,
        event_type: EventType,
        message: str,
        error: Optional[Exception] = None,
        **kwargs
    ):
        log = self._create_log(
            LogLevel.ERROR,
            event_type,
            message,
            error=error,
            **kwargs
        )
        self._emit_log(log)
    
    def critical(
        self,
        event_type: EventType,
        message: str,
        error: Optional[Exception] = None,
        **kwargs
    ):
        log = self._create_log(
            LogLevel.CRITICAL,
            event_type,
            message,
            error=error,
            **kwargs
        )
        self._emit_log(log)
    
    def get_recent_logs(
        self,
        count: int = 100,
        level: Optional[LogLevel] = None,
        event_type: Optional[EventType] = None
    ) -> List[StructuredLog]:
        logs = list(self._log_buffer)[-count:]
        
        if level:
            logs = [l for l in logs if l.level == level]
        
        if event_type:
            logs = [l for l in logs if l.event_type == event_type]
        
        return logs
    
    def time_it(self, event_type: EventType, message: str, **log_kwargs):
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                start_time = datetime.utcnow()
                
                try:
                    result = await func(*args, **kwargs)
                    end_time = datetime.utcnow()
                    duration_ms = int((end_time - start_time).total_seconds() * 1000)
                    
                    self.info(
                        event_type,
                        f"{message} completed",
                        duration_ms=duration_ms,
                        **log_kwargs
                    )
                    
                    return result
                    
                except Exception as e:
                    end_time = datetime.utcnow()
                    duration_ms = int((end_time - start_time).total_seconds() * 1000)
                    
                    self.error(
                        event_type,
                        f"{message} failed",
                        error=e,
                        duration_ms=duration_ms,
                        **log_kwargs
                    )
                    
                    raise
            
            return wrapper
        return decorator


class AlertManager:
    
    def __init__(self, logger: Optional[StructuredLogger] = None):
        self._alerts: Dict[str, Alert] = {}
        self._unacknowledged_alerts: deque = deque(maxlen=1000)
        self._alert_callbacks: Dict[AlertSeverity, List[Callable]] = defaultdict(list)
        self._logger = logger
        self._lock = asyncio.Lock()
    
    def register_alert_callback(
        self,
        severity: AlertSeverity,
        callback: Callable[[Alert], Awaitable[None]]
    ):
        if severity not in self._alert_callbacks:
            self._alert_callbacks[severity] = []
        self._alert_callbacks[severity].append(callback)
    
    async def create_alert(
        self,
        severity: AlertSeverity,
        title: str,
        message: str,
        event_type: Optional[EventType] = None,
        source: str = "system",
        **metadata
    ) -> Alert:
        alert = Alert(
            alert_id=str(uuid.uuid4())[:12],
            severity=severity,
            title=title,
            message=message,
            event_type=event_type,
            source=source,
            correlation_id=CorrelationContext.get_correlation_id(),
            metadata=metadata
        )
        
        async with self._lock:
            self._alerts[alert.alert_id] = alert
            self._unacknowledged_alerts.append(alert)
        
        if self._logger:
            log_level = {
                AlertSeverity.LOW: LogLevel.INFO,
                AlertSeverity.MEDIUM: LogLevel.WARNING,
                AlertSeverity.HIGH: LogLevel.ERROR,
                AlertSeverity.CRITICAL: LogLevel.CRITICAL
            }.get(severity, LogLevel.WARNING)
            
            self._logger._emit_log(
                self._logger._create_log(
                    log_level,
                    event_type or EventType.SYSTEM,
                    f"ALERT [{severity.value}] {title}: {message}",
                    source=source,
                    alert_id=alert.alert_id,
                    **metadata
                )
            )
        
        callbacks = self._alert_callbacks.get(severity, [])
        for callback in callbacks:
            try:
                await callback(alert)
            except Exception as e:
                if self._logger:
                    self._logger.error(
                        EventType.SYSTEM,
                        f"Alert callback failed: {e}",
                        error=e,
                        alert_id=alert.alert_id
                    )
        
        return alert
    
    async def acknowledge_alert(
        self,
        alert_id: str,
        acknowledged_by: str
    ) -> bool:
        async with self._lock:
            if alert_id not in self._alerts:
                return False
            
            alert = self._alerts[alert_id]
            alert.acknowledged = True
            alert.acknowledged_by = acknowledged_by
            alert.acknowledged_at = datetime.utcnow()
            
            return True
    
    def get_alert(self, alert_id: str) -> Optional[Alert]:
        return self._alerts.get(alert_id)
    
    def get_unacknowledged_alerts(
        self,
        min_severity: AlertSeverity = AlertSeverity.LOW
    ) -> List[Alert]:
        severity_order = {
            AlertSeverity.LOW: 0,
            AlertSeverity.MEDIUM: 1,
            AlertSeverity.HIGH: 2,
            AlertSeverity.CRITICAL: 3
        }
        
        min_level = severity_order[min_severity]
        
        return [
            alert for alert in self._unacknowledged_alerts
            if not alert.acknowledged and severity_order[alert.severity] >= min_level
        ]
    
    def get_alerts(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        severity: Optional[AlertSeverity] = None,
        acknowledged: Optional[bool] = None
    ) -> List[Alert]:
        alerts = list(self._alerts.values())
        
        if start_time:
            alerts = [a for a in alerts if a.timestamp >= start_time]
        
        if end_time:
            alerts = [a for a in alerts if a.timestamp <= end_time]
        
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        if acknowledged is not None:
            alerts = [a for a in alerts if a.acknowledged == acknowledged]
        
        return alerts
    
    def get_stats(self) -> Dict[str, Any]:
        severity_counts = defaultdict(int)
        acknowledged_count = 0
        
        for alert in self._alerts.values():
            severity_counts[alert.severity.value] += 1
            if alert.acknowledged:
                acknowledged_count += 1
        
        return {
            "total_alerts": len(self._alerts),
            "unacknowledged": len(self.get_unacknowledged_alerts()),
            "acknowledged": acknowledged_count,
            "severity_distribution": dict(severity_counts)
        }


class StatusMonitor:
    
    def __init__(
        self,
        logger: Optional[StructuredLogger] = None,
        alert_manager: Optional[AlertManager] = None
    ):
        self._logger = logger
        self._alert_manager = alert_manager
        self._component_statuses: Dict[str, Dict[str, Any]] = {}
        self._health_checkers: Dict[str, Callable] = {}
        self._metrics: Dict[str, Any] = {
            "start_time": datetime.utcnow(),
            "requests_total": 0,
            "requests_failed": 0,
            "active_tasks": 0,
            "active_agents": 0
        }
        self._lock = asyncio.Lock()
    
    def register_component(
        self,
        component_name: str,
        health_checker: Optional[Callable] = None
    ):
        self._component_statuses[component_name] = {
            "status": "unknown",
            "last_check": None,
            "last_error": None
        }
        
        if health_checker:
            self._health_checkers[component_name] = health_checker
    
    def update_component_status(
        self,
        component_name: str,
        status: str,
        error: Optional[str] = None
    ):
        if component_name not in self._component_statuses:
            self._component_statuses[component_name] = {}
        
        self._component_statuses[component_name].update({
            "status": status,
            "last_check": datetime.utcnow(),
            "last_error": error
        })
    
    async def check_all_components(self) -> Dict[str, Any]:
        results = {}
        
        for component_name, checker in self._health_checkers.items():
            try:
                is_healthy = await checker() if asyncio.iscoroutinefunction(checker) else checker()
                status = "healthy" if is_healthy else "unhealthy"
                self.update_component_status(component_name, status)
                results[component_name] = status
            except Exception as e:
                self.update_component_status(component_name, "unhealthy", str(e))
                results[component_name] = f"error: {e}"
                
                if self._alert_manager:
                    await self._alert_manager.create_alert(
                        AlertSeverity.HIGH,
                        f"Component {component_name} health check failed",
                        str(e),
                        EventType.SYSTEM,
                        component=component_name
                    )
        
        return results
    
    def increment_metric(self, metric_name: str, value: int = 1):
        asyncio.create_task(self._async_increment(metric_name, value))
    
    async def _async_increment(self, metric_name: str, value: int):
        async with self._lock:
            if metric_name in self._metrics:
                if isinstance(self._metrics[metric_name], (int, float)):
                    self._metrics[metric_name] += value
            else:
                self._metrics[metric_name] = value
    
    def set_metric(self, metric_name: str, value: Any):
        self._metrics[metric_name] = value
    
    def get_metrics(self) -> Dict[str, Any]:
        uptime = datetime.utcnow() - self._metrics["start_time"]
        
        metrics = self._metrics.copy()
        metrics["uptime_seconds"] = uptime.total_seconds()
        metrics["uptime_formatted"] = str(uptime)
        
        if metrics["requests_total"] > 0:
            metrics["error_rate"] = (
                metrics["requests_failed"] / metrics["requests_total"] * 100
            )
        else:
            metrics["error_rate"] = 0
        
        return metrics
    
    def get_full_status(self) -> Dict[str, Any]:
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": self.get_metrics(),
            "components": self._component_statuses,
            "system": {
                "python_version": None,
                "platform": None
            }
        }


logger = StructuredLogger(name="app")
alert_manager = AlertManager(logger=logger)
status_monitor = StatusMonitor(logger=logger, alert_manager=alert_manager)


def get_logger() -> StructuredLogger:
    return logger


def get_alert_manager() -> AlertManager:
    return alert_manager


def get_status_monitor() -> StatusMonitor:
    return status_monitor
