"""
Seed script: creates demo candidates, resumes, and completed applications
so the Recruiter Dashboard shows realistic ranked candidates for every job,
without manually registering/interviewing anyone.

Run from the backend folder:
    python seed_demo_candidates.py
"""

import random
from app.db import SessionLocal
from app.models import User, Resume, Job, Application
from app.core.security import hash_password

db = SessionLocal()

# ---------------------------------------------------------------------------
# 1) Demo candidates with realistic skill sets
# ---------------------------------------------------------------------------
CANDIDATES = [
    {
        "name": "Aarav Sharma",
        "email": "aarav.sharma.demo@example.com",
        "skills": ["react", "javascript", "tailwind", "html", "css"],
        "experience_years": 3,
    },
    {
        "name": "Priya Nair",
        "email": "priya.nair.demo@example.com",
        "skills": ["python", "fastapi", "sql", "postgresql", "docker"],
        "experience_years": 4,
    },
    {
        "name": "Rohan Mehta",
        "email": "rohan.mehta.demo@example.com",
        "skills": ["react", "css", "javascript", "html"],
        "experience_years": 1,
    },
    {
        "name": "Sneha Iyer",
        "email": "sneha.iyer.demo@example.com",
        "skills": ["python", "deep learning", "nlp", "tensorflow", "pytorch"],
        "experience_years": 5,
    },
    {
        "name": "Karan Verma",
        "email": "karan.verma.demo@example.com",
        "skills": ["node", "mongodb", "express", "javascript"],
        "experience_years": 2,
    },
    {
        "name": "Ananya Rao",
        "email": "ananya.rao.demo@example.com",
        "skills": ["java", "spring", "sql", "docker", "rest"],
        "experience_years": 4,
    },
    {
        "name": "Vikram Singh",
        "email": "vikram.singh.demo@example.com",
        "skills": ["python", "data analysis", "sql", "excel", "tableau"],
        "experience_years": 2,
    },
    {
        "name": "Ishita Desai",
        "email": "ishita.desai.demo@example.com",
        "skills": ["react", "node", "javascript", "mongodb", "css"],
        "experience_years": 3,
    },
    {
        "name": "Arjun Kapoor",
        "email": "arjun.kapoor.demo@example.com",
        "skills": ["ui", "ux", "figma", "html", "css"],
        "experience_years": 2,
    },
    {
        "name": "Meera Pillai",
        "email": "meera.pillai.demo@example.com",
        "skills": ["devops", "docker", "kubernetes", "aws", "ci/cd"],
        "experience_years": 3,
    },
]

DEMO_PASSWORD = "Demo@1234"  # same password for every demo candidate


def skill_overlap(candidate_skills, job_skills):
    """Rough overlap score between candidate skills and a job's required skills."""
    if not job_skills:
        return 0
    cs = {s.lower() for s in candidate_skills}
    js = {s.lower() for s in job_skills}
    return len(cs & js)


def random_breakdown(base_score):
    """Generate a realistic technical/communication/confidence breakdown around a base score."""
    jitter = lambda: max(0, min(100, base_score + random.randint(-12, 12)))
    return {
        "technical": jitter(),
        "communication": jitter(),
        "confidence": jitter(),
    }


def main():
    jobs = db.query(Job).all()
    if not jobs:
        print("No jobs found in the database. Post at least one job before seeding candidates.")
        return

    created_users = 0
    created_applications = 0

    for c in CANDIDATES:
        # Skip if this demo candidate already exists (safe to re-run)
        existing = db.query(User).filter(User.email == c["email"]).first()
        if existing:
            user = existing
        else:
            user = User(
                name=c["name"],
                email=c["email"],
                password_hash=hash_password(DEMO_PASSWORD),
                role="candidate",
                location="Bengaluru",
                skills=c["skills"],
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            created_users += 1

            # Give them a matching resume
            resume = Resume(
                user_id=user.id,
                filename=f"{c['name'].replace(' ', '_').lower()}_resume.pdf",
                path="",
                raw_text=f"{c['name']} - {c['experience_years']} years experience. Skills: {', '.join(c['skills'])}.",
                parsed={
                    "name": c["name"],
                    "skills": c["skills"],
                    "experience_years": c["experience_years"],
                    "education": "B.Tech",
                },
                confirmed=True,
            )
            db.add(resume)
            db.commit()

        # Rank jobs by skill overlap, apply to the top 2-3 relevant ones
        ranked_jobs = sorted(jobs, key=lambda j: skill_overlap(c["skills"], j.skills), reverse=True)
        relevant_jobs = [j for j in ranked_jobs if skill_overlap(c["skills"], j.skills) > 0][:3]

        # Fallback: if nothing overlaps, just apply to 2 random jobs so they still show up somewhere
        if not relevant_jobs:
            relevant_jobs = random.sample(jobs, min(2, len(jobs)))

        for job in relevant_jobs:
            already_applied = (
                db.query(Application)
                .filter(Application.candidate_id == user.id, Application.job_id == job.id)
                .first()
            )
            if already_applied:
                continue

            overlap = skill_overlap(c["skills"], job.skills)
            match_score = min(98, 55 + overlap * 10 + random.randint(-5, 10))
            ai_score = min(99, match_score + random.randint(-8, 8))
            decision = random.choice([None, None, "shortlisted", "hired", "rejected"])

            application = Application(
                candidate_id=user.id,
                job_id=job.id,
                status="interviewed",
                match_score=match_score,
                ai_score=ai_score,
                score_breakdown=random_breakdown(ai_score),
                feedback="Strong alignment with role requirements based on resume and interview responses."
                if ai_score >= 70
                else "Some gaps against role requirements; review recommended.",
                decision=decision,
            )
            db.add(application)
            created_applications += 1

        db.commit()

    print(f"Done. Created {created_users} new candidates and {created_applications} applications.")
    print(f"All demo candidates share the password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
    db.close()