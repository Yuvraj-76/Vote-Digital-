from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
import models, database, auth
import os

app = FastAPI()

# Session configuration (use a random secret key in production)
app.add_middleware(SessionMiddleware, secret_key="super-secret-key")

# Static files and Templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Dependency
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Landing Page ---
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})

# --- Authentication ---
@app.get("/login", response_class=HTMLResponse)
async def login_get(request: Request):
    if auth.is_voter_logged_in(request):
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login_post(request: Request, email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == email).first()
    if user and auth.verify_password(password, user.hashed_password):
        request.session["user_id"] = user.id
        request.session["user_name"] = user.name
        request.session["role"] = "voter"
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid email or password."})

@app.get("/register", response_class=HTMLResponse)
async def register_get(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register_post(request: Request, name: str = Form(...), email: str = Form(...), password: str = Form(...), confirm_password: str = Form(...), db: Session = Depends(get_db)):
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {"request": request, "error": "Passwords do not match."})
    
    existing_user = db.query(models.User).filter(models.User.email == email).first()
    if existing_user:
        return templates.TemplateResponse("register.html", {"request": request, "error": "Email already registered."})
    
    hashed_password = auth.get_password_hash(password)
    new_user = models.User(name=name, email=email, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    return templates.TemplateResponse("register.html", {"request": request, "success": "Registration successful! You can now login."})

@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_get(request: Request):
    if auth.is_admin_logged_in(request):
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    return templates.TemplateResponse("admin_login.html", {"request": request})

@app.post("/admin/login")
async def admin_login_post(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    admin = db.query(models.Admin).filter(models.Admin.username == username).first()
    if admin and auth.verify_password(password, admin.hashed_password):
        request.session["admin_id"] = admin.id
        request.session["admin_name"] = admin.username
        request.session["role"] = "admin"
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    return templates.TemplateResponse("admin_login.html", {"request": request, "error": "Invalid admin credentials."})

@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)

# --- Voter Dashboard ---
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    if not auth.is_voter_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)
    
    user = db.query(models.User).filter(models.User.id == request.session["user_id"]).first()
    if not user:
        request.session.clear()
        return RedirectResponse(url="/login", status_code=303)
        
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    candidates = db.query(models.Candidate).all()
    
    # Pop flash message from session (read once)
    flash = request.session.pop("flash", None)
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": user,
        "settings": settings,
        "candidates": candidates,
        "flash": flash
    })

@app.post("/vote")
async def vote(request: Request, candidate_id: int = Form(...), db: Session = Depends(get_db)):
    if not auth.is_voter_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)
    
    user_id = request.session["user_id"]
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        request.session.clear()
        return RedirectResponse(url="/login", status_code=303)
        
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    
    if not settings.is_election_active:
        request.session["flash"] = {"type": "danger", "message": "Election is not active."}
    elif user.has_voted:
        request.session["flash"] = {"type": "danger", "message": "You have already voted."}
    else:
        # Transaction
        try:
            new_vote = models.Vote(user_id=user_id, candidate_id=candidate_id)
            db.add(new_vote)
            
            candidate = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
            candidate.votes_count += 1
            
            user.has_voted = True
            db.commit()
            request.session["flash"] = {"type": "success", "message": "Your vote has been cast!"}
        except Exception:
            db.rollback()
            request.session["flash"] = {"type": "danger", "message": "An error occurred."}
            
    return RedirectResponse(url="/dashboard", status_code=303)


# --- Admin Dashboard ---
@app.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    if not auth.is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    candidates = db.query(models.Candidate).order_by(models.Candidate.votes_count.desc()).all()
    total_voters = db.query(models.User).count()
    votes_cast = db.query(models.Vote).count()
    
    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "settings": settings,
        "candidates": candidates,
        "total_voters": total_voters,
        "votes_cast": votes_cast
    })

@app.post("/admin/candidates/add")
async def add_candidate(
    request: Request,
    name: str = Form(...),
    party: str = Form("Independent"),
    description: str = Form(""),
    db: Session = Depends(get_db)
):
    if not auth.is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    # Cycle through some colours for new candidates
    import random
    colours = ["#6366f1","#22c55e","#f59e0b","#ec4899","#14b8a6","#f97316","#8b5cf6"]
    new_candidate = models.Candidate(
        name=name,
        party=party,
        description=description,
        color=random.choice(colours),
    )
    db.add(new_candidate)
    db.commit()
    return RedirectResponse(url="/admin/dashboard", status_code=303)

@app.post("/admin/candidates/delete/{candidate_id}")
async def delete_candidate(request: Request, candidate_id: int, db: Session = Depends(get_db)):
    if not auth.is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    candidate = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if candidate:
        db.delete(candidate)
        db.commit()
    return RedirectResponse(url="/admin/dashboard", status_code=303)

@app.post("/admin/election/toggle")
async def toggle_election(request: Request, db: Session = Depends(get_db)):
    if not auth.is_admin_logged_in(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    settings.is_election_active = not settings.is_election_active
    db.commit()
    return RedirectResponse(url="/admin/dashboard", status_code=303)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
