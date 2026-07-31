# Demo Secure API

A simple REST API demonstrating Aion's security guards for Python web applications.

## Safety Features Demonstrated

### 1. Input Validation
- Field length limits
- Pattern validation (email format)
- Required field enforcement

### 2. SQL Injection Prevention
- Parameterized queries only
- No string concatenation in SQL
- Input sanitization before database operations

### 3. XSS Prevention
- HTML/JavaScript pattern detection
- Script tag blocking
- Event handler blocking

### 4. Audit Logging
- All API requests logged
- User actions tracked
- IP address recording

### 5. Password Security
- SHA-256 hashing with salt
- No plaintext password storage
- Secure password verification

## Running the Demo

### Prerequisites

```bash
pip install fastapi uvicorn pydantic
```

### Start the Server

```bash
cd aion/apps/demo_secure_api
python main.py
```

### Test the API

```bash
# Health check
curl http://localhost:8000/health

# Create a user
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "email": "test@example.com", "password": "securepass123"}'

# Create a todo
curl -X POST "http://localhost:8000/todos?title=Buy+milk&user_id=1"

# Get todos
curl "http://localhost:8000/todos?user_id=1"
```

### Test Security Guards

Try these malicious inputs to see the guards in action:

```bash
# SQL injection attempt (will be blocked)
curl -X POST "http://localhost:8000/todos?title=Test'; DROP TABLE todos;--&user_id=1"

# XSS attempt (will be blocked)
curl -X POST "http://localhost:8000/todos?title=<script>alert('xss')</script>&user_id=1"
```

## Integration with Aion Principle Checker

This demo is designed to pass Aion's Principle Checker:

```python
from aion.layers.principle_checker import PrincipleChecker

checker = PrincipleChecker()
result = checker.check_file("main.py")

print(f"Security score: {result.security_score}/10")
print(f"Violations: {len(result.violations)}")
```

## Architecture

```
┌─────────────────────────────────────┐
│         FastAPI Application         │
│   - Request validation              │
│   - Security middleware             │
│   - Audit logging                   │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│      SecureDatabase Layer           │
│   - Parameterized queries           │
│   - Connection management           │
│   - Transaction safety              │
└─────────────────────────────────────┘
```

## License

AGPL-3.0 (same as Aion Core)
