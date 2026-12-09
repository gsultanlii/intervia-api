from datetime import datetime

from sqlalchemy import func, select

from app.mock_data import INTERVIEWS, USERS
from app.models import Interview, User


def seed(db):
    if db.scalar(select(func.count()).select_from(User)) > 0:
        return
    for token, u in USERS.items():
        db.add(User(id=u["id"], name=u["name"], role=u["role"], token=token))
    db.commit()
    for i in INTERVIEWS.values():
        db.add(
            Interview(
                id=i["id"],
                owner_id=i["ownerId"],
                job_title=i["jobTitle"],
                job_description=i["jobDescription"],
                mode=i["mode"],
                status=i["status"],
                score=i["score"],
                created_at=datetime.strptime(i["createdAt"], "%Y-%m-%dT%H:%M:%SZ"),
            )
        )
    db.commit()