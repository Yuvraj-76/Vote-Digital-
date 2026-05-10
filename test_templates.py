import asyncio
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.datastructures import Headers
import models

templates = Jinja2Templates(directory="templates")

scope = {
    "type": "http",
    "method": "GET",
    "headers": Headers({"host": "localhost"}).raw,
    "path": "/",
    "session": {"user_name": "Test User", "admin_name": "Admin"}
}
request = Request(scope)

class DummyUser:
    has_voted = False

class DummySettings:
    is_election_active = True
    election_name = "Test Election"

class DummyCandidate:
    id = 1
    name = "Test Candidate"
    party = "Test Party"
    description = "Test Desc"
    color = "#ffffff"
    votes_count = 10

try:
    print("Rendering dashboard.html...")
    templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": DummyUser(),
        "settings": DummySettings(),
        "candidates": [DummyCandidate()],
        "flash": None
    })
    print("dashboard.html OK!")
except Exception as e:
    print(f"dashboard.html ERROR: {e}")

try:
    print("Rendering admin_dashboard.html...")
    templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "settings": DummySettings(),
        "candidates": [DummyCandidate()],
        "total_voters": 100,
        "votes_cast": 50
    })
    print("admin_dashboard.html OK!")
except Exception as e:
    print(f"admin_dashboard.html ERROR: {e}")
