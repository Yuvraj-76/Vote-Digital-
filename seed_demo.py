"""
seed_demo.py
Run this to wipe + repopulate the DB with a realistic demo dataset.
Usage:  python seed_demo.py
"""
import random
import datetime
from database import engine, SessionLocal
import models
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Candidates with party & description ───────────────────────────────────────
CANDIDATES = [
    {
        "name": "Yuvraj Singh Parihar",
        "party": "Student Progress Party",
        "description": "Focused on academic excellence, mental-health resources, and campus inclusivity.",
        "color": "#6366f1",
    },
    {
        "name": "Prince Shahu",
        "party": "Youth Forward Alliance",
        "description": "Championing affordable canteen food, sports infrastructure, and digital classrooms.",
        "color": "#22c55e",
    },
    {
        "name": "Smriti Khare",
        "party": "Independent",
        "description": "A student-first independent voice for transparency and anti-ragging reform.",
        "color": "#f59e0b",
    },
    {
        "name": "Himanshu Tamrakar",
        "party": "Campus Unity Front",
        "description": "Promoting cultural diversity, inter-department clubs, and grievance redressal.",
        "color": "#ec4899",
    },
]

# Realistic vote weights (adds up naturally via random.choices)
VOTE_WEIGHTS = [38, 29, 20, 13]   # rough % each candidate gets

# ── Fake voter names ───────────────────────────────────────────────────────────
FIRST_NAMES = [
    "Aarav", "Ananya", "Karan", "Divya", "Rohan", "Meera", "Vikram", "Pooja",
    "Aditya", "Nisha", "Siddharth", "Kavya", "Nikhil", "Shruti", "Rajat",
    "Ishaan", "Tanvi", "Mohit", "Simran", "Aryan", "Riya", "Harsh", "Anjali",
    "Gaurav", "Deepika", "Varun", "Swati", "Akash", "Priyanka", "Yash",
    "Bhavna", "Tarun", "Neha", "Manish", "Kritika", "Kunal", "Sonal",
    "Parth", "Radhika", "Vivek",
]
LAST_NAMES = [
    "Patel", "Sharma", "Singh", "Kumar", "Gupta", "Joshi", "Rao", "Nair",
    "Iyer", "Verma", "Shah", "Mehta", "Das", "Reddy", "Mishra",
]

TOTAL_VOTERS   = 47   # registered voters
VOTES_TO_CAST  = 38   # voters who actually voted (81 % turnout)

def seed():
    # ── Reset tables ──────────────────────────────────────────────────────────
    models.Base.metadata.drop_all(bind=engine)
    models.Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    # ── Admin ─────────────────────────────────────────────────────────────────
    db.add(models.Admin(
        username="admin",
        hashed_password=pwd_context.hash("admin123"),
    ))

    # ── Settings ──────────────────────────────────────────────────────────────
    db.add(models.Settings(
        id=1,
        is_election_active=True,
        election_name="College Student Council Election 2025",
    ))

    db.commit()

    # ── Candidates ────────────────────────────────────────────────────────────
    candidate_objs = []
    for c in CANDIDATES:
        obj = models.Candidate(
            name=c["name"],
            party=c["party"],
            description=c["description"],
            color=c["color"],
        )
        db.add(obj)
        candidate_objs.append(obj)

    db.commit()   # flush so we get IDs

    # ── Voters ────────────────────────────────────────────────────────────────
    used_names = set()
    user_pool  = []
    hashed_pw  = pwd_context.hash("demo1234")

    for i in range(TOTAL_VOTERS):
        while True:
            fn = random.choice(FIRST_NAMES)
            ln = random.choice(LAST_NAMES)
            full = f"{fn} {ln}"
            if full not in used_names:
                used_names.add(full)
                break
        email = f"{fn.lower()}.{ln.lower()}{i}@college.edu"
        u = models.User(name=full, email=email, hashed_password=hashed_pw)
        db.add(u)
        user_pool.append(u)

    # One predictable demo account
    demo_user = models.User(
        name="Demo Voter",
        email="voter@demo.com",
        hashed_password=pwd_context.hash("demo1234"),
    )
    db.add(demo_user)
    db.commit()

    # ── Cast fake votes ───────────────────────────────────────────────────────
    voters_who_vote = random.sample(user_pool, VOTES_TO_CAST)
    chosen_candidates = random.choices(candidate_objs, weights=VOTE_WEIGHTS, k=VOTES_TO_CAST)

    base_time = datetime.datetime.utcnow() - datetime.timedelta(hours=3)
    for idx, (voter, candidate) in enumerate(zip(voters_who_vote, chosen_candidates)):
        voted_at = base_time + datetime.timedelta(minutes=random.randint(0, 180))
        db.add(models.Vote(user_id=voter.id, candidate_id=candidate.id, voted_at=voted_at))
        candidate.votes_count += 1
        voter.has_voted = True

    db.commit()
    db.close()

    print("Demo database seeded successfully!")
    print(f"    Admin login  --> username: admin  | password: admin123")
    print(f"    Voter login  --> email: voter@demo.com | password: demo1234")
    print(f"    Voters registered: {TOTAL_VOTERS + 1}  |  Votes cast: {VOTES_TO_CAST}")

if __name__ == "__main__":
    seed()
