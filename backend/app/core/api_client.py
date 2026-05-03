from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
import logging
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


logger = logging.getLogger(__name__)


class APIStatus(str, Enum):
    AVAILABLE = "available"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    MAINTENANCE = "maintenance"


class APIProviderType(str, Enum):
    OPENAI = "openai"
    SUPPLY_CHAIN = "supply_chain"
    VIRTUAL_TRY_ON = "virtual_try_on"
    RENDERING = "rendering"
    PAYMENT = "payment"
    ANALYTICS = "analytics"


@dataclass
class APIResponse:
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    status_code: int = 200
    response_time_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "status_code": self.status_code,
            "response_time_ms": self.response_time_ms,
            "metadata": self.metadata
        }


@dataclass
class APIProviderConfig:
    provider_type: APIProviderType
    provider_name: str
    base_url: str
    api_key: Optional[str] = None
    timeout_seconds: int = 30
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    enabled: bool = True
    priority: int = 1
    health_check_endpoint: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAPIClient(ABC):
    
    def __init__(self, config: APIProviderConfig):
        self.config = config
        self._status = APIStatus.AVAILABLE
        self._consecutive_failures = 0
        self._last_health_check: Optional[datetime] = None
        self._request_count = 0
        self._success_count = 0
        self._failure_count = 0
        self._lock = asyncio.Lock()
    
    @abstractmethod
    async def _execute_request(
        self,
        endpoint: str,
        method: str = "POST",
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> APIResponse:
        pass
    
    async def call(
        self,
        endpoint: str,
        method: str = "POST",
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> APIResponse:
        if not self.config.enabled:
            return APIResponse(
                success=False,
                error=f"Provider {self.config.provider_name} is disabled",
                status_code=503
            )
        
        if self._status == APIStatus.UNAVAILABLE:
            return APIResponse(
                success=False,
                error=f"Provider {self.config.provider_name} is currently unavailable",
                status_code=503
            )
        
        start_time = datetime.utcnow()
        self._request_count += 1
        
        try:
            response = await self._execute_with_retry(
                endpoint, method, payload, headers
            )
            
            end_time = datetime.utcnow()
            response.response_time_ms = int((end_time - start_time).total_seconds() * 1000)
            
            if response.success:
                self._success_count += 1
                async with self._lock:
                    self._consecutive_failures = 0
                    if self._status == APIStatus.DEGRADED:
                        self._status = APIStatus.AVAILABLE
            else:
                self._failure_count += 1
                async with self._lock:
                    self._consecutive_failures += 1
                    if self._consecutive_failures >= 5:
                        self._status = APIStatus.DEGRADED
                    if self._consecutive_failures >= 10:
                        self._status = APIStatus.UNAVAILABLE
            
            return response
            
        except Exception as e:
            self._failure_count += 1
            async with self._lock:
                self._consecutive_failures += 1
            
            logger.error(f"API call to {self.config.provider_name} failed: {e}")
            
            return APIResponse(
                success=False,
                error=str(e),
                status_code=500
            )
    
    async def _execute_with_retry(
        self,
        endpoint: str,
        method: str,
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> APIResponse:
        last_error = None
        
        for attempt in range(self.config.max_retries):
            try:
                return await self._execute_request(endpoint, method, payload, headers)
            except Exception as e:
                last_error = e
                logger.warning(
                    f"API request attempt {attempt + 1}/{self.config.max_retries} failed: {e}"
                )
                
                if attempt < self.config.max_retries - 1:
                    delay = self.config.retry_delay_seconds * (2 ** attempt)
                    await asyncio.sleep(delay)
        
        if last_error:
            return APIResponse(
                success=False,
                error=f"All retry attempts failed: {last_error}",
                status_code=500
            )
        
        return APIResponse(
            success=False,
            error="Unexpected error",
            status_code=500
        )
    
    async def health_check(self) -> bool:
        if not self.config.health_check_endpoint:
            return self._status != APIStatus.UNAVAILABLE
        
        try:
            response = await self.call(
                self.config.health_check_endpoint,
                method="GET"
            )
            self._last_health_check = datetime.utcnow()
            
            if response.success:
                async with self._lock:
                    self._status = APIStatus.AVAILABLE
                    self._consecutive_failures = 0
                return True
            else:
                async with self._lock:
                    self._status = APIStatus.DEGRADED
                return False
        except Exception as e:
            logger.error(f"Health check for {self.config.provider_name} failed: {e}")
            async with self._lock:
                self._status = APIStatus.UNAVAILABLE
            return False
    
    def get_status(self) -> Dict[str, Any]:
        return {
            "provider_name": self.config.provider_name,
            "provider_type": self.config.provider_type.value,
            "status": self._status.value,
            "enabled": self.config.enabled,
            "consecutive_failures": self._consecutive_failures,
            "last_health_check": self._last_health_check.isoformat() if self._last_health_check else None,
            "statistics": {
                "total_requests": self._request_count,
                "successful": self._success_count,
                "failed": self._failure_count,
                "success_rate": (
                    self._success_count / self._request_count * 100
                    if self._request_count > 0 else 0
                )
            }
        }


class APIRegistry:
    
    def __init__(self):
        self._providers: Dict[str, BaseAPIClient] = {}
        self._provider_configs: Dict[str, APIProviderConfig] = {}
    
    def register_provider(self, client: BaseAPIClient) -> None:
        provider_name = client.config.provider_name
        self._providers[provider_name] = client
        self._provider_configs[provider_name] = client.config
        logger.info(f"Registered API provider: {provider_name}")
    
    def unregister_provider(self, provider_name: str) -> bool:
        if provider_name in self._providers:
            del self._providers[provider_name]
            del self._provider_configs[provider_name]
            logger.info(f"Unregistered API provider: {provider_name}")
            return True
        return False
    
    def get_provider(self, provider_name: str) -> Optional[BaseAPIClient]:
        return self._providers.get(provider_name)
    
    def get_providers_by_type(self, provider_type: APIProviderType) -> List[BaseAPIClient]:
        return [
            client for client in self._providers.values()
            if client.config.provider_type == provider_type
        ]
    
    async def call_best_provider(
        self,
        provider_type: APIProviderType,
        endpoint: str,
        method: str = "POST",
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> APIResponse:
        providers = self.get_providers_by_type(provider_type)
        
        if not providers:
            return APIResponse(
                success=False,
                error=f"No available providers for type: {provider_type.value}",
                status_code=503
            )
        
        sorted_providers = sorted(
            providers,
            key=lambda p: (
                0 if p._status == APIStatus.AVAILABLE else
                1 if p._status == APIStatus.DEGRADED else 2,
                -p.config.priority
            )
        )
        
        last_response = None
        
        for provider in sorted_providers:
            if provider._status in [APIStatus.AVAILABLE, APIStatus.DEGRADED]:
                response = await provider.call(endpoint, method, payload, headers)
                if response.success:
                    return response
                last_response = response
        
        if last_response:
            return last_response
        
        return APIResponse(
            success=False,
            error="All available providers failed",
            status_code=503
        )
    
    async def health_check_all(self) -> Dict[str, bool]:
        results = {}
        for name, provider in self._providers.items():
            results[name] = await provider.health_check()
        return results
    
    def get_all_statuses(self) -> Dict[str, Dict[str, Any]]:
        return {
            name: provider.get_status()
            for name, provider in self._providers.items()
        }


class VirtualTryOnAPIClient(BaseAPIClient):
    
    async def _execute_request(
        self,
        endpoint: str,
        method: str = "POST",
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> APIResponse:
        import httpx
        
        url = f"{self.config.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        request_headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}" if self.config.api_key else "",
            **(headers or {})
        }
        
        timeout = httpx.Timeout(self.config.timeout_seconds)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            if method.upper() == "GET":
                response = await client.get(url, headers=request_headers, params=payload or {})
            elif method.upper() == "POST":
                response = await client.post(url, headers=request_headers, json=payload or {})
            elif method.upper() == "PUT":
                response = await client.put(url, headers=request_headers, json=payload or {})
            elif method.upper() == "DELETE":
                response = await client.delete(url, headers=request_headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            try:
                response_data = response.json()
            except ValueError:
                response_data = {"raw_content": response.text}
            
            if response.status_code >= 200 and response.status_code < 300:
                return APIResponse(
                    success=True,
                    data=response_data,
                    status_code=response.status_code
                )
            else:
                return APIResponse(
                    success=False,
                    error=response_data.get("error", response.text),
                    status_code=response.status_code
                )
    
    async def generate_try_on(
        self,
        garment_data: Dict[str, Any],
        model_data: Dict[str, Any]
    ) -> APIResponse:
        payload = {
            "garment": garment_data,
            "model": model_data,
            "options": {
                "render_views": ["front", "side", "back"],
                "include_fit_analysis": True,
                "quality": "high"
            }
        }
        
        return await self.call("/api/v1/try-on", "POST", payload)
    
    async def get_render_status(self, task_id: str) -> APIResponse:
        return await self.call(f"/api/v1/tasks/{task_id}", "GET")


class SupplyChainAPIClient(BaseAPIClient):
    
    async def _execute_request(
        self,
        endpoint: str,
        method: str = "POST",
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> APIResponse:
        import httpx
        
        url = f"{self.config.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        request_headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.config.api_key or "",
            **(headers or {})
        }
        
        timeout = httpx.Timeout(self.config.timeout_seconds)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            if method.upper() == "GET":
                response = await client.get(url, headers=request_headers, params=payload or {})
            else:
                response = await client.post(url, headers=request_headers, json=payload or {})
            
            try:
                response_data = response.json()
            except ValueError:
                response_data = {"raw_content": response.text}
            
            if response.status_code >= 200 and response.status_code < 300:
                return APIResponse(
                    success=True,
                    data=response_data,
                    status_code=response.status_code
                )
            else:
                return APIResponse(
                    success=False,
                    error=response_data.get("error", response_data.get("message", response.text)),
                    status_code=response.status_code
                )
    
    async def estimate_cost(
        self,
        pattern_data: Dict[str, Any],
        quantity: int = 100,
        options: Optional[Dict[str, Any]] = None
    ) -> APIResponse:
        payload = {
            "pattern": pattern_data,
            "quantity": quantity,
            "options": options or {
                "include_material_cost": True,
                "include_labor_cost": True,
                "include_shipping": False
            }
        }
        
        return await self.call("/api/v1/cost/estimate", "POST", payload)
    
    async def get_suppliers(
        self,
        criteria: Dict[str, Any]
    ) -> APIResponse:
        return await self.call("/api/v1/suppliers/search", "POST", criteria)
    
    async def check_material_availability(
        self,
        materials: List[Dict[str, Any]]
    ) -> APIResponse:
        payload = {"materials": materials}
        return await self.call("/api/v1/materials/availability", "POST", payload)
    
    async def estimate_production_time(
        self,
        pattern_data: Dict[str, Any],
        quantity: int,
        supplier_id: Optional[str] = None
    ) -> APIResponse:
        payload = {
            "pattern": pattern_data,
            "quantity": quantity,
            "supplier_id": supplier_id
        }
        
        return await self.call("/api/v1/production/time", "POST", payload)


api_registry = APIRegistry()


def register_api_provider(client: BaseAPIClient) -> None:
    api_registry.register_provider(client)


def get_api_provider(provider_name: str) -> Optional[BaseAPIClient]:
    return api_registry.get_provider(provider_name)
