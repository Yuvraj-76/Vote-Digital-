from database import engine, SessionLocal
import models
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def init_db():
    models.Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # Check if admin exists
    admin = db.query(models.Admin).filter(models.Admin.username == "admin").first()
    if not admin:
        hashed_password = pwd_context.hash("admin_password")
        db_admin = models.Admin(username="admin", hashed_password=hashed_password)
        db.add(db_admin)
    
    # Check if settings exist
    settings = db.query(models.Settings).filter(models.Settings.id == 1).first()
    if not settings:
        db_settings = models.Settings(id=1, is_election_active=True, election_name="College Student Council Election 2024")
        db.add(db_settings)
    # Add Fake Candidates
    if not db.query(models.Candidate).first():
        candidates_data = ["Alice Johnson", "Bob Smith", "Charlie Brown", "Diana Prince"]
        for name in candidates_data:
            db.add(models.Candidate(name=name))
        db.commit() # Commit to get candidate IDs
    
    # Add Fake Voters and Votes
    if db.query(models.User).count() < 10:
        candidates = db.query(models.Candidate).all()
        if candidates:
            import random
            for i in range(1, 11):
                email = f"voter{i}@example.com"
                user = db.query(models.User).filter(models.User.email == email).first()
                if not user:
                    hashed_password = pwd_context.hash("password123")
                    new_user = models.User(name=f"Voter {i}", email=email, hashed_password=hashed_password, has_voted=True)
                    db.add(new_user)
                    db.commit() # Commit to get user ID
                    
                    # Cast a fake vote
                    chosen_candidate = random.choice(candidates)
                    new_vote = models.Vote(user_id=new_user.id, candidate_id=chosen_candidate.id)
                    db.add(new_vote)
                    chosen_candidate.votes_count += 1
                    db.commit()
    
    db.commit()
    db.close()
    print("Database initialized successfully.")

if __name__ == "__main__":
    init_db()
