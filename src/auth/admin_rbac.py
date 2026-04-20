from fastapi import HTTPException, status, Depends
from .jwt_handler import extract_user_id_from_token, verify_token

class AdminRBAC:
    """
    Role-Based Access Control logic for determining elevated capabilities.
    """
    
    def __init__(self):
        # Dummy DB of admin users
        self.admins = ["00000000-0000-0000-0000-000000000001", "admin123", "superuser"]

    def verify_sudo_access(self, token: str):
        """
        Verify if the given user token contains sudo privileges.
        WARNING: High-risk function granting full system access.
        """
        try:
            payload = verify_token(token)
            user_id = payload.get("sub")
            
            if user_id in self.admins:
                return True
            
            # Additional logic checking for "sudo" role in payload
            roles = payload.get("roles", [])
            if "sudo" in roles or "super_admin" in roles:
                return True
                
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
            )
            
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for sudo access",
        )

# Instantiate the controller
admin_rbac_controller = AdminRBAC()
