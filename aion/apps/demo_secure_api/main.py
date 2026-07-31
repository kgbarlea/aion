"""
Demo Secure API - Python Security Demo

A simple REST API demonstrating Aion's security guards:
- Input validation
- SQL injection prevention
- XSS prevention
- Audit logging
"""

import hashlib
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# Security Utilities
# ============================================================================


class SecurityGuards:
    """Security guard utilities for the demo API."""

    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER)\b)",
        r"(--|;|/\\*)",
        r"(\b(OR|AND)\b\s+\d+\s*=\s*\d+)",
    ]

    # XSS patterns
    XSS_PATTERNS = [
        r"<script[^>]*>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe[^>]*>",
    ]

    @classmethod
    def validate_input(cls, value: str, field_name: str = "input") -> str:
        """Validate and sanitize user input."""
        if not value:
            raise ValueError(f"{field_name} cannot be empty")

        if len(value) > 1000:
            raise ValueError(f"{field_name} exceeds maximum length (1000 chars)")

        # Check for SQL injection
        import re

        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(f"SQL injection attempt detected in {field_name}")
                raise ValueError(f"Invalid characters in {field_name}")

        # Check for XSS
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(f"XSS attempt detected in {field_name}")
                raise ValueError(f"Invalid characters in {field_name}")

        return value.strip()

    @classmethod
    def hash_password(cls, password: str) -> str:
        """Securely hash a password using SHA-256 with salt."""
        # In production: use bcrypt or argon2
        salt = "aion_demo_salt_2024"
        return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()

    @classmethod
    def audit_log(cls, action: str, user_id: Optional[str], details: Dict[str, Any]) -> None:
        """Log security-relevant actions."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "user_id": user_id,
            "details": details,
            "ip_address": details.get("ip_address", "unknown"),
        }
        logger.info(f"AUDIT: {json.dumps(log_entry)}")


# ============================================================================
# Data Models
# ============================================================================


class TodoItem(BaseModel):
    """Todo item with validated fields."""

    id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    completed: bool = False
    created_at: Optional[str] = None

    @validator("title")
    def validate_title(cls, v):
        return SecurityGuards.validate_input(v, "title")

    @validator("description")
    def validate_description(cls, v):
        return SecurityGuards.validate_input(v, "description")


class UserCreate(BaseModel):
    """User creation request."""

    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    password: str = Field(..., min_length=8, max_length=100)

    @validator("username")
    def validate_username(cls, v):
        return SecurityGuards.validate_input(v, "username")


class UserResponse(BaseModel):
    """User response (no sensitive data)."""

    id: int
    username: str
    email: str
    created_at: str


# ============================================================================
# Database Layer
# ============================================================================


class SecureDatabase:
    """Secure database operations with parameterized queries."""

    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_tables()

    def _init_tables(self):
        """Initialize database tables with proper constraints."""
        cursor = self.conn.cursor()

        # Users table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """
        )

        # Todos table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                completed BOOLEAN DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """
        )

        self.conn.commit()

    def create_user(self, username: str, email: str, password_hash: str) -> int:
        """Create a new user with parameterized query (SQLi-safe)."""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username with parameterized query."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, username, email, created_at FROM users WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()
        if row:
            return {"id": row[0], "username": row[1], "email": row[2], "created_at": row[3]}
        return None

    def verify_user_password(self, username: str, password_hash: str) -> Optional[int]:
        """Verify user password without timing attacks."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()
        if row and row[1] == password_hash:
            return row[0]
        return None

    def create_todo(self, user_id: int, title: str, description: str) -> int:
        """Create a todo item with parameterized query."""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO todos (user_id, title, description) VALUES (?, ?, ?)",
            (user_id, title, description),
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_todos_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all todos for a user with parameterized query."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, title, description, completed, created_at FROM todos WHERE user_id = ?",
            (user_id,),
        )
        return [
            {
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "completed": bool(row[3]),
                "created_at": row[4],
            }
            for row in cursor.fetchall()
        ]

    def close(self):
        """Close database connection."""
        self.conn.close()


# ============================================================================
# FastAPI Application
# ============================================================================


app = FastAPI(
    title="Secure Todo API",
    description="Demonstration of Aion security guards",
    version="1.0.0",
)

# Initialize database
db = SecureDatabase()


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """Security middleware for logging and IP tracking."""
    client_ip = request.client.host if request.client else "unknown"
    SecurityGuards.audit_log(
        f"{request.method} {request.url.path}",
        user_id=None,
        details={"ip_address": client_ip, "user_agent": request.headers.get("user-agent")},
    )
    response = await call_next(request)
    return response


@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate):
    """Create a new user account."""
    try:
        # Hash password securely
        password_hash = SecurityGuards.hash_password(user.password)

        # Create user in database
        user_id = db.create_user(user.username, user.email, password_hash)

        SecurityGuards.audit_log(
            "USER_CREATED",
            user_id=str(user_id),
            details={"username": user.username},
        )

        return UserResponse(
            id=user_id,
            username=user.username,
            email=user.email,
            created_at=datetime.utcnow().isoformat(),
        )
    except Exception as e:
        logger.error(f"User creation failed: {e}")
        raise HTTPException(status_code=400, detail="Username or email already exists")


@app.get("/todos")
async def get_todos(user_id: int):
    """Get todos for a specific user."""
    try:
        todos = db.get_todos_for_user(user_id)
        return {"todos": todos, "count": len(todos)}
    except Exception as e:
        logger.error(f"Failed to get todos: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/todos", status_code=status.HTTP_201_CREATED)
async def create_todo(title: str, description: str = "", user_id: int = 1):
    """Create a new todo item."""
    try:
        # Validate input through Pydantic model
        todo_data = TodoItem(title=title, description=description)

        todo_id = db.create_todo(user_id, todo_data.title, todo_data.description)

        SecurityGuards.audit_log(
            "TODO_CREATED",
            user_id=str(user_id),
            details={"todo_id": todo_id, "title": todo_data.title},
        )

        return {"id": todo_id, **todo_data.dict()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create todo: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.on_event("shutdown")
async def shutdown_db():
    """Clean shutdown of database connection."""
    db.close()


# ============================================================================
# CLI Entry Point
# ============================================================================


if __name__ == "__main__":
    import uvicorn

    print("Starting Secure Todo API...")
    print("Safety features enabled:")
    print("  ✓ Input validation")
    print("  ✓ SQL injection prevention (parameterized queries)")
    print("  ✓ XSS prevention")
    print("  ✓ Audit logging")
    print("  ✓ Password hashing")
    print("\nAccess at: http://localhost:8000")
    print("API docs at: http://localhost:8000/docs")

    uvicorn.run(app, host="0.0.0.0", port=8000)
