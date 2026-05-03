from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
import uuid
import asyncio
from collections import deque
import logging
from functools import wraps
import time


logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    RETRYING = "retrying"


class TaskPriority(int, Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


@dataclass(order=True)
class QueuedTask:
    priority: TaskPriority
    task_id: str = field(compare=False)
    task_name: str = field(compare=False)
    task_type: str = field(compare=False)
    payload: Dict[str, Any] = field(compare=False)
    handler: Callable = field(compare=False)
    status: TaskStatus = field(default=TaskStatus.PENDING, compare=False)
    retries: int = field(default=0, compare=False)
    max_retries: int = field(default=3, compare=False)
    timeout_seconds: int = field(default=60, compare=False)
    created_at: datetime = field(default_factory=datetime.utcnow, compare=False)
    started_at: Optional[datetime] = field(default=None, compare=False)
    completed_at: Optional[datetime] = field(default=None, compare=False)
    error: Optional[str] = field(default=None, compare=False)
    result: Optional[Any] = field(default=None, compare=False)
    dependencies: List[str] = field(default_factory=list, compare=False)
    metadata: Dict[str, Any] = field(default_factory=dict, compare=False)
    callbacks: List[Callable] = field(default_factory=list, compare=False)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_name": self.task_name,
            "task_type": self.task_type,
            "status": self.status.value,
            "priority": self.priority.value,
            "retries": self.retries,
            "max_retries": self.max_retries,
            "timeout_seconds": self.timeout_seconds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "dependencies": self.dependencies,
            "metadata": self.metadata
        }


class RetryPolicy:
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
        jitter: bool = True,
        retry_exceptions: Optional[List[type]] = None
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.jitter = jitter
        self.retry_exceptions = retry_exceptions or [Exception]
    
    def get_delay(self, retry_count: int) -> float:
        delay = self.initial_delay * (self.backoff_factor ** retry_count)
        delay = min(delay, self.max_delay)
        
        if self.jitter:
            import random
            delay = delay * (0.5 + random.random())
        
        return delay
    
    def should_retry(self, exception: Exception, retry_count: int) -> bool:
        if retry_count >= self.max_retries:
            return False
        
        for exc_type in self.retry_exceptions:
            if isinstance(exception, exc_type):
                return True
        
        return False


def with_retries(
    retry_policy: Optional[RetryPolicy] = None,
    logger: Optional[logging.Logger] = None
):
    policy = retry_policy or RetryPolicy()
    log = logger or logging.getLogger(__name__)
    
    def decorator(func: Callable[..., Awaitable[Any]]):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(policy.max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    
                    if not policy.should_retry(e, attempt):
                        log.error(f"Task failed after {attempt + 1} attempts: {e}")
                        raise
                    
                    delay = policy.get_delay(attempt)
                    log.warning(
                        f"Attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {delay:.2f} seconds..."
                    )
                    await asyncio.sleep(delay)
            
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


class TaskQueue:
    
    def __init__(
        self,
        max_concurrent: int = 10,
        default_timeout: int = 60,
        default_retry_policy: Optional[RetryPolicy] = None
    ):
        self.max_concurrent = max_concurrent
        self.default_timeout = default_timeout
        self.default_retry_policy = default_retry_policy or RetryPolicy()
        
        self._tasks: Dict[str, QueuedTask] = {}
        self._pending_queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._task_handlers: Dict[str, Callable] = {}
        
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._worker_task: Optional[asyncio.Task] = None
        self._is_running = False
        
        self._task_callbacks: Dict[str, List[Callable]] = defaultdict(list)
    
    def register_handler(self, task_type: str, handler: Callable) -> None:
        self._task_handlers[task_type] = handler
        logger.info(f"Registered handler for task type: {task_type}")
    
    def unregister_handler(self, task_type: str) -> None:
        if task_type in self._task_handlers:
            del self._task_handlers[task_type]
            logger.info(f"Unregistered handler for task type: {task_type}")
    
    async def submit_task(
        self,
        task_name: str,
        task_type: str,
        payload: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        timeout_seconds: Optional[int] = None,
        max_retries: Optional[int] = None,
        dependencies: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        callbacks: Optional[List[Callable]] = None
    ) -> str:
        task_id = str(uuid.uuid4())[:12]
        
        if task_type not in self._task_handlers:
            raise ValueError(f"No handler registered for task type: {task_type}")
        
        task = QueuedTask(
            priority=priority,
            task_id=task_id,
            task_name=task_name,
            task_type=task_type,
            payload=payload,
            handler=self._task_handlers[task_type],
            timeout_seconds=timeout_seconds or self.default_timeout,
            max_retries=max_retries or self.default_retry_policy.max_retries,
            dependencies=dependencies or [],
            metadata=metadata or {},
            callbacks=callbacks or []
        )
        
        self._tasks[task_id] = task
        task.status = TaskStatus.QUEUED
        
        await self._pending_queue.put((-task.priority.value, task_id))
        
        logger.info(f"Task {task_id} ({task_name}) queued with priority {priority.value}")
        
        return task_id
    
    async def _wait_for_dependencies(self, task: QueuedTask) -> bool:
        if not task.dependencies:
            return True
        
        for dep_id in task.dependencies:
            if dep_id not in self._tasks:
                logger.error(f"Dependency {dep_id} not found for task {task.task_id}")
                return False
            
            dep_task = self._tasks[dep_id]
            while dep_task.status not in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                await asyncio.sleep(0.1)
                if dep_id not in self._tasks:
                    return False
                dep_task = self._tasks[dep_id]
            
            if dep_task.status != TaskStatus.COMPLETED:
                logger.error(f"Dependency {dep_id} failed for task {task.task_id}")
                return False
        
        return True
    
    async def _execute_task(self, task: QueuedTask) -> Any:
        task.started_at = datetime.utcnow()
        task.status = TaskStatus.RUNNING
        
        logger.info(f"Starting task {task.task_id} ({task.task_name})")
        
        retry_policy = RetryPolicy(
            max_retries=task.max_retries,
            initial_delay=1.0,
            max_delay=30.0
        )
        
        @with_retries(retry_policy=retry_policy, logger=logger)
        async def run_with_retry():
            async with asyncio.timeout(task.timeout_seconds):
                return await task.handler(task.payload)
        
        try:
            result = await run_with_retry()
            task.result = result
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.utcnow()
            logger.info(f"Task {task.task_id} completed successfully")
            
            for callback in task.callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(task)
                    else:
                        callback(task)
                except Exception as e:
                    logger.error(f"Callback error for task {task.task_id}: {e}")
            
            return result
            
        except asyncio.TimeoutError:
            task.status = TaskStatus.TIMEOUT
            task.error = f"Task timed out after {task.timeout_seconds} seconds"
            task.completed_at = datetime.utcnow()
            logger.error(f"Task {task.task_id} timed out")
            raise
            
        except Exception as e:
            if task.retries < task.max_retries:
                task.retries += 1
                task.status = TaskStatus.RETRYING
                logger.warning(f"Task {task.task_id} failed, retrying ({task.retries}/{task.max_retries}): {e}")
                raise
            else:
                task.status = TaskStatus.FAILED
                task.error = str(e)
                task.completed_at = datetime.utcnow()
                logger.error(f"Task {task.task_id} failed after {task.max_retries} retries: {e}")
                raise
    
    async def _worker_loop(self):
        logger.info("Task queue worker started")
        
        while self._is_running:
            try:
                async with self._semaphore:
                    priority, task_id = await asyncio.wait_for(
                        self._pending_queue.get(),
                        timeout=1.0
                    )
                    
                    if task_id not in self._tasks:
                        continue
                    
                    task = self._tasks[task_id]
                    
                    deps_ready = await self._wait_for_dependencies(task)
                    if not deps_ready:
                        task.status = TaskStatus.CANCELLED
                        task.error = "Dependencies not satisfied"
                        continue
                    
                    worker_coro = self._execute_task(task)
                    worker_task = asyncio.create_task(worker_coro)
                    self._running_tasks[task_id] = worker_task
                    
                    try:
                        await worker_task
                    except Exception as e:
                        logger.error(f"Task execution error: {e}")
                    finally:
                        if task_id in self._running_tasks:
                            del self._running_tasks[task_id]
                        
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                logger.info("Worker loop cancelled")
                break
            except Exception as e:
                logger.error(f"Worker loop error: {e}")
                await asyncio.sleep(1.0)
        
        logger.info("Task queue worker stopped")
    
    async def start(self):
        if self._is_running:
            logger.warning("Task queue already running")
            return
        
        self._is_running = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        logger.info(f"Task queue started with max_concurrent={self.max_concurrent}")
    
    async def stop(self, wait: bool = True):
        if not self._is_running:
            return
        
        self._is_running = False
        
        if wait and self._worker_task:
            for task_id, task in list(self._running_tasks.items()):
                task.cancel()
            
            await self._worker_task
        
        logger.info("Task queue stopped")
    
    def get_task_status(self, task_id: str) -> Optional[QueuedTask]:
        return self._tasks.get(task_id)
    
    async def cancel_task(self, task_id: str, reason: str = "cancelled_by_user") -> bool:
        if task_id not in self._tasks:
            return False
        
        task = self._tasks[task_id]
        
        if task.status in [TaskStatus.RUNNING, TaskStatus.RETRYING]:
            if task_id in self._running_tasks:
                self._running_tasks[task_id].cancel()
        
        task.status = TaskStatus.CANCELLED
        task.error = reason
        task.completed_at = datetime.utcnow()
        
        logger.info(f"Task {task_id} cancelled: {reason}")
        return True
    
    def get_queue_stats(self) -> Dict[str, Any]:
        status_counts = {
            status.value: 0 for status in TaskStatus
        }
        
        for task in self._tasks.values():
            status_counts[task.status.value] += 1
        
        return {
            "total_tasks": len(self._tasks),
            "pending": self._pending_queue.qsize(),
            "running": len(self._running_tasks),
            "max_concurrent": self.max_concurrent,
            "status_distribution": status_counts,
            "registered_handlers": list(self._task_handlers.keys())
        }


class ConcurrencyLimiter:
    
    def __init__(self, max_concurrent: int = 10, name: str = "default"):
        self.max_concurrent = max_concurrent
        self.name = name
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._current_count = 0
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        await self._semaphore.acquire()
        async with self._lock:
            self._current_count += 1
            logger.debug(f"Concurrency limiter '{self.name}': acquired, current={self._current_count}")
    
    def release(self):
        if self._current_count > 0:
            asyncio.create_task(self._release_async())
    
    async def _release_async(self):
        async with self._lock:
            if self._current_count > 0:
                self._current_count -= 1
                logger.debug(f"Concurrency limiter '{self.name}': released, current={self._current_count}")
        self._semaphore.release()
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "max_concurrent": self.max_concurrent,
            "current": self._current_count,
            "available": self.max_concurrent - self._current_count
        }
    
    def __call__(self, func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            await self.acquire()
            try:
                return await func(*args, **kwargs)
            finally:
                self.release()
        return wrapper


class CircuitBreaker:
    
    class State(str, Enum):
        CLOSED = "closed"
        OPEN = "open"
        HALF_OPEN = "half_open"
    
    def __init__(
        self,
        name: str = "default",
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        expected_exceptions: tuple = (Exception,)
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exceptions = expected_exceptions
        
        self._state = CircuitBreaker.State.CLOSED
        self._failure_count = 0
        self._last_failure_time: Optional[float] = None
        self._lock = asyncio.Lock()
        
        self._on_open_callbacks: List[Callable] = []
        self._on_close_callbacks: List[Callable] = []
        self._on_half_open_callbacks: List[Callable] = []
    
    @property
    def state(self) -> State:
        return self._state
    
    async def _transition_to_open(self):
        async with self._lock:
            if self._state != CircuitBreaker.State.OPEN:
                self._state = CircuitBreaker.State.OPEN
                self._last_failure_time = time.time()
                logger.warning(f"Circuit breaker '{self.name}' opened after {self._failure_count} failures")
                
                for callback in self._on_open_callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback()
                        else:
                            callback()
                    except Exception as e:
                        logger.error(f"Circuit breaker callback error: {e}")
    
    async def _transition_to_half_open(self):
        async with self._lock:
            self._state = CircuitBreaker.State.HALF_OPEN
            self._failure_count = 0
            logger.info(f"Circuit breaker '{self.name}' half-open, testing...")
            
            for callback in self._on_half_open_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback()
                    else:
                        callback()
                except Exception as e:
                    logger.error(f"Circuit breaker callback error: {e}")
    
    async def _transition_to_closed(self):
        async with self._lock:
            self._state = CircuitBreaker.State.CLOSED
            self._failure_count = 0
            logger.info(f"Circuit breaker '{self.name}' closed")
            
            for callback in self._on_close_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback()
                    else:
                        callback()
                except Exception as e:
                    logger.error(f"Circuit breaker callback error: {e}")
    
    async def can_execute(self) -> bool:
        if self._state == CircuitBreaker.State.CLOSED:
            return True
        
        if self._state == CircuitBreaker.State.OPEN:
            if time.time() - (self._last_failure_time or 0) >= self.recovery_timeout:
                await self._transition_to_half_open()
                return True
            return False
        
        return self._state == CircuitBreaker.State.HALF_OPEN
    
    async def record_success(self):
        if self._state == CircuitBreaker.State.HALF_OPEN:
            await self._transition_to_closed()
        
        async with self._lock:
            if self._failure_count > 0:
                self._failure_count = max(0, self._failure_count - 1)
    
    async def record_failure(self, exception: Optional[Exception] = None):
        async with self._lock:
            self._failure_count += 1
        
        if self._state == CircuitBreaker.State.HALF_OPEN:
            await self._transition_to_open()
        elif self._state == CircuitBreaker.State.CLOSED:
            if self._failure_count >= self.failure_threshold:
                await self._transition_to_open()
    
    def on_open(self, callback: Callable):
        self._on_open_callbacks.append(callback)
    
    def on_close(self, callback: Callable):
        self._on_close_callbacks.append(callback)
    
    def on_half_open(self, callback: Callable):
        self._on_half_open_callbacks.append(callback)
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "state": self._state.value,
            "failure_count": self._failure_count,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "last_failure_time": self._last_failure_time
        }
    
    def __call__(self, func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not await self.can_execute():
                raise CircuitBreakerOpenError(
                    f"Circuit breaker '{self.name}' is open. "
                    f"Will attempt recovery in {self.recovery_timeout} seconds."
                )
            
            try:
                result = await func(*args, **kwargs)
                await self.record_success()
                return result
            except self.expected_exceptions as e:
                await self.record_failure(e)
                raise
            except Exception as e:
                raise
        
        return wrapper


class CircuitBreakerOpenError(Exception):
    """Raised when a circuit breaker is open and preventing execution."""
    pass
