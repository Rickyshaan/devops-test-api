from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import time
from .logger import logger

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        """
        Dummy middleware to log incoming API requests.
        Logs the HTTP method, URL path, and processing time.
        """
        start_time = time.time()
        
        # Process the request
        response = await call_next(request)
        
        process_time = time.time() - start_time
        
        # Log request details
        logger.info(
            f"Method: {request.method} "
            f"Path: {request.url.path} "
            f"Status: {response.status_code} "
            f"Processing Time: {process_time:.4f}s"
        )
        
        return response
