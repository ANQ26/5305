from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
import hashlib
import secrets
import re
import logging
from functools import wraps
from pydantic import BaseModel, validator, ValidationError


logger = logging.getLogger(__name__)


class UserRole(str, Enum):
    ANONYMOUS = "anonymous"
    USER = "user"
    DESIGNER = "designer"
    MANAGER = "manager"
    ADMIN = "admin"


class Permission(str, Enum):
    VIEW_PROJECT = "view:project"
    CREATE_PROJECT = "create:project"
    EDIT_PROJECT = "edit:project"
    DELETE_PROJECT = "delete:project"
    APPROVE_PROJECT = "approve:project"
    REJECT_PROJECT = "reject:project"
    VIEW_AGENT = "view:agent"
    MANAGE_AGENT = "manage:agent"
    VIEW_LOGS = "view:logs"
    MANAGE_USERS = "manage:users"
    MANAGE_SYSTEM = "manage:system"


ROLE_PERMISSIONS: Dict[UserRole, List[Permission]] = {
    UserRole.ANONYMOUS: [],
    UserRole.USER: [
        Permission.VIEW_PROJECT,
        Permission.CREATE_PROJECT,
        Permission.EDIT_PROJECT
    ],
    UserRole.DESIGNER: [
        Permission.VIEW_PROJECT,
        Permission.CREATE_PROJECT,
        Permission.EDIT_PROJECT,
        Permission.APPROVE_PROJECT,
        Permission.VIEW_AGENT
    ],
    UserRole.MANAGER: [
        Permission.VIEW_PROJECT,
        Permission.CREATE_PROJECT,
        Permission.EDIT_PROJECT,
        Permission.DELETE_PROJECT,
        Permission.APPROVE_PROJECT,
        Permission.REJECT_PROJECT,
        Permission.VIEW_AGENT,
        Permission.VIEW_LOGS
    ],
    UserRole.ADMIN: [p for p in Permission]
}


@dataclass
class UserContext:
    user_id: str
    username: str
    role: UserRole
    email: Optional[str] = None
    project_ids: List[int] = field(default_factory=list)
    permissions: List[Permission] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_active_at: Optional[datetime] = None
    
    def has_permission(self, permission: Permission) -> bool:
        if permission in self.permissions:
            return True
        role_perms = ROLE_PERMISSIONS.get(self.role, [])
        return permission in role_perms
    
    def can_access_project(self, project_id: int) -> bool:
        if self.role in [UserRole.ADMIN, UserRole.MANAGER]:
            return True
        return project_id in self.project_ids
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "username": self.username,
            "role": self.role.value,
            "email": self.email,
            "project_ids": self.project_ids,
            "permissions": [p.value for p in self.permissions],
            "created_at": self.created_at.isoformat(),
            "last_active_at": self.last_active_at.isoformat() if self.last_active_at else None
        }


class DataSensitivityLevel(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


SENSITIVITY_ROLE_REQUIREMENT: Dict[DataSensitivityLevel, UserRole] = {
    DataSensitivityLevel.PUBLIC: UserRole.ANONYMOUS,
    DataSensitivityLevel.INTERNAL: UserRole.USER,
    DataSensitivityLevel.CONFIDENTIAL: UserRole.DESIGNER,
    DataSensitivityLevel.RESTRICTED: UserRole.ADMIN
}


class SecurityValidator:
    
    @staticmethod
    def validate_email(email: str) -> bool:
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(email_pattern, email))
    
    @staticmethod
    def validate_password(password: str) -> Dict[str, Any]:
        errors = []
        
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        
        if len(password) > 128:
            errors.append("Password must be at most 128 characters long")
        
        if not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter")
        
        if not re.search(r'[a-z]', password):
            errors.append("Password must contain at least one lowercase letter")
        
        if not re.search(r'[0-9]', password):
            errors.append("Password must contain at least one digit")
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append("Password must contain at least one special character: !@#$%^&*(),.?\":{}|<>")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def validate_username(username: str) -> Dict[str, Any]:
        errors = []
        
        if len(username) < 3:
            errors.append("Username must be at least 3 characters long")
        
        if len(username) > 50:
            errors.append("Username must be at most 50 characters long")
        
        if not re.match(r'^[a-zA-Z0-9_.-]+$', username):
            errors.append("Username can only contain letters, numbers, and special characters: _ . -")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def sanitize_input(value: str) -> str:
        dangerous_patterns = [
            (r'<script.*?>.*?</script>', ''),
            (r'javascript:', '', re.IGNORECASE),
            (r'on\w+=', ''),
            (r'style=', ''),
            (r'<.*?style.*?>', ''),
        ]
        
        sanitized = value
        
        for pattern, replacement, *flags in dangerous_patterns:
            flag_sum = 0
            for flag in flags:
                flag_sum |= flag
            sanitized = re.sub(pattern, replacement, sanitized, flags=flag_sum)
        
        sanitized = re.sub(r'<[^>]*>', '', sanitized)
        
        return sanitized.strip()
    
    @staticmethod
    def redact_sensitive_data(data: Dict[str, Any], keys_to_redact: Optional[List[str]] = None) -> Dict[str, Any]:
        if keys_to_redact is None:
            keys_to_redact = [
                "password", "password_hash", "secret", "api_key", "token",
                "credit_card", "ssn", "private_key", "access_token",
                "refresh_token"
            ]
        
        def redact_value(value: Any) -> Any:
            if isinstance(value, str):
                if len(value) <= 4:
                    return "[REDACTED]"
                return value[:2] + "****" + value[-2:]
            elif isinstance(value, (int, float)):
                return "****"
            elif isinstance(value, dict):
                return SecurityValidator.redact_sensitive_data(value, keys_to_redact)
            elif isinstance(value, list):
                return [redact_value(v) for v in value]
            return value
        
        result = {}
        for key, value in data.items():
            key_lower = key.lower()
            if any(redact_key in key_lower for redact_key in keys_to_redact):
                result[key] = redact_value(value)
            elif isinstance(value, dict):
                result[key] = SecurityValidator.redact_sensitive_data(value, keys_to_redact)
            elif isinstance(value, list):
                result[key] = [
                    SecurityValidator.redact_sensitive_data(v, keys_to_redact) if isinstance(v, dict) else v
                    for v in value
                ]
            else:
                result[key] = value
        
        return result
    
    @staticmethod
    def validate_project_name(name: str) -> Dict[str, Any]:
        errors = []
        
        if not name or not name.strip():
            errors.append("Project name cannot be empty")
        
        elif len(name.strip()) < 2:
            errors.append("Project name must be at least 2 characters long")
        
        elif len(name.strip()) > 200:
            errors.append("Project name must be at most 200 characters long")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def validate_budget(amount: float, min_amount: float = 0.0, max_amount: float = 1_000_000_000.0) -> Dict[str, Any]:
        errors = []
        
        if amount < min_amount:
            errors.append(f"Budget must be at least {min_amount}")
        
        if amount > max_amount:
            errors.append(f"Budget must be at most {max_amount}")
        
        if amount < 0:
            errors.append("Budget cannot be negative")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }


class PasswordHasher:
    
    def __init__(self, iterations: int = 100000):
        self.iterations = iterations
    
    def hash_password(self, password: str, salt: Optional[bytes] = None) -> Dict[str, str]:
        if salt is None:
            salt = secrets.token_bytes(32)
        
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            self.iterations
        )
        
        return {
            "hash": password_hash.hex(),
            "salt": salt.hex(),
            "iterations": str(self.iterations)
        }
    
    def verify_password(self, password: str, stored_hash: str, stored_salt: str, iterations: Optional[int] = None) -> bool:
        try:
            salt_bytes = bytes.fromhex(stored_salt)
            actual_iterations = iterations or self.iterations
            
            computed_hash = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode('utf-8'),
                salt_bytes,
                actual_iterations
            )
            
            return secrets.compare_digest(computed_hash.hex(), stored_hash)
            
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False
    
    def generate_token(self, length: int = 32) -> str:
        return secrets.token_urlsafe(length)


class RateLimiter:
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, List[datetime]] = {}
        self._lock = None
    
    async def _get_lock(self):
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock
    
    async def check_rate_limit(self, identifier: str) -> Dict[str, Any]:
        lock = await self._get_lock()
        async with lock:
            now = datetime.utcnow()
            window_start = now - timedelta(seconds=self.window_seconds)
            
            if identifier not in self._requests:
                self._requests[identifier] = []
            
            self._requests[identifier] = [
                t for t in self._requests[identifier]
                if t > window_start
            ]
            
            request_count = len(self._requests[identifier])
            remaining = max(0, self.max_requests - request_count)
            
            return {
                "allowed": request_count < self.max_requests,
                "current": request_count,
                "limit": self.max_requests,
                "remaining": remaining,
                "reset_seconds": self.window_seconds
            }
    
    async def increment(self, identifier: str) -> bool:
        lock = await self._get_lock()
        async with lock:
            now = datetime.utcnow()
            window_start = now - timedelta(seconds=self.window_seconds)
            
            if identifier not in self._requests:
                self._requests[identifier] = []
            
            self._requests[identifier] = [
                t for t in self._requests[identifier]
                if t > window_start
            ]
            
            if len(self._requests[identifier]) >= self.max_requests:
                return False
            
            self._requests[identifier].append(now)
            return True


class InputValidator(BaseModel):
    
    @validator('*', pre=True)
    def sanitize_strings(cls, v):
        if isinstance(v, str):
            return SecurityValidator.sanitize_input(v)
        return v


class ProjectRequestValidator(InputValidator):
    name: str
    description: Optional[str] = None
    budget_level: Optional[str] = "medium"
    target_region: Optional[str] = "CN"
    
    @validator('name')
    def validate_name(cls, v):
        result = SecurityValidator.validate_project_name(v)
        if not result['valid']:
            raise ValueError('; '.join(result['errors']))
        return v.strip()
    
    @validator('budget_level')
    def validate_budget_level(cls, v):
        allowed_levels = ["low", "medium", "high", "premium"]
        if v not in allowed_levels:
            raise ValueError(f"Budget level must be one of: {allowed_levels}")
        return v
    
    @validator('target_region')
    def validate_target_region(cls, v):
        allowed_regions = ["CN", "US", "EU", "JP", "UK"]
        if v not in allowed_regions:
            raise ValueError(f"Target region must be one of: {allowed_regions}")
        return v


def requires_permission(permission: Permission):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user_context = kwargs.get('user_context')
            
            if not user_context:
                raise PermissionError("No user context provided")
            
            if not isinstance(user_context, UserContext):
                raise PermissionError("Invalid user context")
            
            if not user_context.has_permission(permission):
                raise PermissionError(
                    f"User {user_context.username} does not have permission: {permission.value}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def requires_role(min_role: UserRole):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user_context = kwargs.get('user_context')
            
            if not user_context:
                raise PermissionError("No user context provided")
            
            if not isinstance(user_context, UserContext):
                raise PermissionError("Invalid user context")
            
            role_hierarchy = {
                UserRole.ANONYMOUS: 0,
                UserRole.USER: 1,
                UserRole.DESIGNER: 2,
                UserRole.MANAGER: 3,
                UserRole.ADMIN: 4
            }
            
            user_level = role_hierarchy.get(user_context.role, 0)
            required_level = role_hierarchy.get(min_role, 0)
            
            if user_level < required_level:
                raise PermissionError(
                    f"User {user_context.username} requires role {min_role.value} "
                    f"(current role: {user_context.role.value})"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def protect_sensitive_data(
    keys_to_redact: Optional[List[str]] = None,
    sensitivity_level: DataSensitivityLevel = DataSensitivityLevel.INTERNAL
):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            user_context = kwargs.get('user_context')
            
            required_role = SENSITIVITY_ROLE_REQUIREMENT.get(
                sensitivity_level, UserRole.ADMIN
            )
            
            role_hierarchy = {
                UserRole.ANONYMOUS: 0,
                UserRole.USER: 1,
                UserRole.DESIGNER: 2,
                UserRole.MANAGER: 3,
                UserRole.ADMIN: 4
            }
            
            if user_context:
                user_level = role_hierarchy.get(user_context.role, 0)
                required_level = role_hierarchy.get(required_role, 0)
                
                if user_level < required_level:
                    raise PermissionError(
                        f"Insufficient permissions to access {sensitivity_level.value} data"
                    )
            
            result = await func(*args, **kwargs)
            
            if isinstance(result, dict):
                return SecurityValidator.redact_sensitive_data(result, keys_to_redact)
            elif isinstance(result, list):
                return [
                    SecurityValidator.redact_sensitive_data(r, keys_to_redact)
                    if isinstance(r, dict) else r
                    for r in result
                ]
            
            return result
        
        return wrapper
    return decorator


def validate_input(model_class: type[BaseModel]):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            for key, value in kwargs.items():
                if isinstance(value, dict):
                    try:
                        kwargs[key] = model_class(**value)
                    except ValidationError as e:
                        raise ValueError(f"Input validation failed: {e}")
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


password_hasher = PasswordHasher()
rate_limiter = RateLimiter()


def get_password_hasher() -> PasswordHasher:
    return password_hasher


def get_rate_limiter() -> RateLimiter:
    return rate_limiter
