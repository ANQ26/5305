from typing import Dict, Any, Optional, List, Callable, Awaitable, TypeVar, ParamSpec
from datetime import datetime
from contextlib import asynccontextmanager
from enum import Enum
import logging
import traceback
import asyncio
from functools import wraps


logger = logging.getLogger(__name__)


P = ParamSpec("P")
R = TypeVar("R")


class DatabaseError(Exception):
    def __init__(self, message: str, original_error: Optional[Exception] = None, operation: Optional[str] = None):
        self.message = message
        self.original_error = original_error
        self.operation = operation
        self.timestamp = datetime.utcnow()
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message,
            "original_error": str(self.original_error) if self.original_error else None,
            "operation": self.operation,
            "timestamp": self.timestamp.isoformat(),
            "error_type": self.__class__.__name__
        }


class ConnectionError(DatabaseError):
    pass


class TransactionError(DatabaseError):
    pass


class QueryError(DatabaseError):
    pass


class ConstraintViolationError(DatabaseError):
    pass


class DataValidationError(DatabaseError):
    pass


class TransactionStatus(str, Enum):
    ACTIVE = "active"
    COMMITTED = "committed"
    ROLLED_BACK = "rolled_back"
    FAILED = "failed"


@dataclass
class TransactionInfo:
    transaction_id: str
    status: TransactionStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    operations: List[Dict[str, Any]] = field(default_factory=list)
    error: Optional[Exception] = None
    savepoints: List[str] = field(default_factory=list)


class TransactionManager:
    
    def __init__(self, session_factory):
        self.session_factory = session_factory
        self._active_transactions: Dict[str, TransactionInfo] = {}
        self._transaction_count = 0
        self._commit_count = 0
        self._rollback_count = 0
    
    @asynccontextmanager
    async def transaction(self):
        session = None
        transaction_info = None
        transaction_id = f"txn_{datetime.utcnow().timestamp()}_{self._transaction_count}"
        
        try:
            session = self.session_factory()
            self._transaction_count += 1
            
            transaction_info = TransactionInfo(
                transaction_id=transaction_id,
                status=TransactionStatus.ACTIVE,
                start_time=datetime.utcnow()
            )
            self._active_transactions[transaction_id] = transaction_info
            
            logger.debug(f"Transaction {transaction_id} started")
            
            yield session
            
            session.commit()
            transaction_info.status = TransactionStatus.COMMITTED
            transaction_info.end_time = datetime.utcnow()
            self._commit_count += 1
            
            logger.debug(f"Transaction {transaction_id} committed")
            
        except Exception as e:
            if session:
                try:
                    session.rollback()
                    logger.warning(f"Transaction {transaction_id} rolled back due to: {e}")
                except Exception as rollback_error:
                    logger.error(f"Rollback failed for transaction {transaction_id}: {rollback_error}")
            
            if transaction_info:
                transaction_info.status = TransactionStatus.ROLLED_BACK
                transaction_info.error = e
                transaction_info.end_time = datetime.utcnow()
            self._rollback_count += 1
            
            if isinstance(e, DatabaseError):
                raise
            else:
                raise TransactionError(
                    message=f"Transaction failed: {str(e)}",
                    original_error=e,
                    operation="transaction"
                ) from e
        
        finally:
            if session:
                session.close()
            if transaction_id in self._active_transactions:
                del self._active_transactions[transaction_id]
    
    def with_transaction(self, func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            async with self.transaction() as session:
                return await func(*args, session=session, **kwargs)
        return wrapper
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_transactions": self._transaction_count,
            "committed": self._commit_count,
            "rolled_back": self._rollback_count,
            "active_transactions": len(self._active_transactions),
            "success_rate": (
                self._commit_count / self._transaction_count * 100
                if self._transaction_count > 0 else 100
            )
        }


class DatabaseErrorHandler:
    
    @staticmethod
    def handle_operation_error(
        operation: str,
        entity: str,
        exception: Exception,
        raise_error: bool = True
    ) -> Optional[DatabaseError]:
        error_message = f"Failed to {operation} {entity}"
        
        error_type = DatabaseError
        original_error_str = str(exception).lower()
        
        if any(term in original_error_str for term in ["connection", "connect", "timeout", "network"]):
            error_type = ConnectionError
            error_message = f"Database connection error while {operation} {entity}"
        
        elif any(term in original_error_str for term in ["constraint", "unique", "foreign key", "duplicate"]):
            error_type = ConstraintViolationError
            error_message = f"Constraint violation while {operation} {entity}"
        
        elif any(term in original_error_str for term in ["validation", "invalid", "required", "format"]):
            error_type = DataValidationError
            error_message = f"Data validation error while {operation} {entity}"
        
        elif any(term in original_error_str for term in ["query", "syntax", "sql"]):
            error_type = QueryError
            error_message = f"Query error while {operation} {entity}"
        
        db_error = error_type(
            message=error_message,
            original_error=exception,
            operation=f"{operation}_{entity}"
        )
        
        logger.error(
            f"Database error: {db_error.message}\n"
            f"Original error: {str(exception)}\n"
            f"Traceback: {traceback.format_exc()}"
        )
        
        if raise_error:
            raise db_error
        
        return db_error
    
    @staticmethod
    async def safe_execute(
        operation: str,
        entity: str,
        func: Callable,
        *args,
        **kwargs
    ):
        try:
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        except Exception as e:
            DatabaseErrorHandler.handle_operation_error(operation, entity, e)


class RetryableDatabaseOperation:
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 10.0,
        backoff_factor: float = 2.0,
        retry_exceptions: tuple = (ConnectionError, TimeoutError)
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.retry_exceptions = retry_exceptions
    
    def __call__(self, func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last_exception = None
            
            for attempt in range(self.max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except self.retry_exceptions as e:
                    last_exception = e
                    
                    if attempt >= self.max_retries:
                        logger.error(
                            f"Database operation failed after {self.max_retries} retries: {e}"
                        )
                        raise
                    
                    delay = min(
                        self.initial_delay * (self.backoff_factor ** attempt),
                        self.max_delay
                    )
                    
                    logger.warning(
                        f"Database operation attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {delay:.2f} seconds..."
                    )
                    
                    await asyncio.sleep(delay)
            
            if last_exception:
                raise last_exception
            
            raise RuntimeError("Unexpected state in retry logic")
        
        return wrapper


retry_db = RetryableDatabaseOperation()


def safe_db_operation(operation: str, entity: str):
    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            return await DatabaseErrorHandler.safe_execute(
                operation, entity, func, *args, **kwargs
            )
        return wrapper
    return decorator


class DatabaseHealthChecker:
    
    def __init__(self, session_factory, check_interval_seconds: int = 60):
        self.session_factory = session_factory
        self.check_interval_seconds = check_interval_seconds
        self._last_check: Optional[datetime] = None
        self._last_status: bool = True
        self._consecutive_failures: int = 0
        self._check_task: Optional[asyncio.Task] = None
    
    async def check_health(self) -> bool:
        try:
            session = self.session_factory()
            try:
                from sqlalchemy import text
                session.execute(text("SELECT 1"))
                session.commit()
                self._last_status = True
                self._consecutive_failures = 0
                logger.debug("Database health check passed")
                return True
            finally:
                session.close()
        except Exception as e:
            self._last_status = False
            self._consecutive_failures += 1
            logger.error(f"Database health check failed: {e}")
            return False
        finally:
            self._last_check = datetime.utcnow()
    
    def get_health_status(self) -> Dict[str, Any]:
        return {
            "last_check": self._last_check.isoformat() if self._last_check else None,
            "last_status": self._last_status,
            "consecutive_failures": self._consecutive_failures,
            "check_interval_seconds": self.check_interval_seconds,
            "healthy": self._last_status and self._consecutive_failures < 3
        }
    
    async def start_monitoring(self):
        if self._check_task and not self._check_task.done():
            return
        
        async def monitor_loop():
            while True:
                await self.check_health()
                await asyncio.sleep(self.check_interval_seconds)
        
        self._check_task = asyncio.create_task(monitor_loop())
        logger.info("Database health monitoring started")
    
    async def stop_monitoring(self):
        if self._check_task:
            self._check_task.cancel()
            try:
                await self._check_task
            except asyncio.CancelledError:
                pass
            logger.info("Database health monitoring stopped")
