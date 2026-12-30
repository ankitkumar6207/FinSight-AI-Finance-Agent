import requests
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings
from app.db.models import GmailAccount
from app.db.session import SessionLocal
from app.gmail.sync import AlreadySyncing, ReconnectNeeded, sync_account

# For testing. Change it to 30 for normal use
SYNC_MINUTES = 10

celery_app = Celery("finsight", broker=settings.redis_url)
celery_app.conf.broker_connection_retry_on_startup = True

# Beat reads this list, and adds the job to Redis at the right time
celery_app.conf.beat_schedule = {
    "sync-all-users": {
        "task": "app.worker.sync_all_users",
        "schedule": crontab(minute=f"*/{SYNC_MINUTES}"),
        # If the worker is off, old jobs are thrown away and don't pile up
        "options": {"expires": SYNC_MINUTES * 60},
    },
}


@celery_app.task
def sync_all_users():
    with SessionLocal() as db:
        accounts = db.query(GmailAccount).filter(GmailAccount.needs_reconnect.is_(False)).all()
        user_ids = [account.user_id for account in accounts]

    # One job for each user, so one user's error does not stop the others
    for user_id in user_ids:
        sync_user.delay(user_id)


@celery_app.task
def sync_user(user_id):
    with SessionLocal() as db:
        account = db.query(GmailAccount).filter(GmailAccount.user_id == user_id).first()
        if account is None:
            return "Gmail is not connected"

        try:
            result = sync_account(db, account)
        except AlreadySyncing:
            return "Already syncing"
        except ReconnectNeeded:
            return "Gmail must be connected again"
        except requests.RequestException:
            return "Gmail is not reachable. The next sync will try again"

        return f"{result['read']} emails read, {result['saved']} payments saved"