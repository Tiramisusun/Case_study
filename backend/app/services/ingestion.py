from app.db.session import SessionLocal
from app.models import SubmissionLog


def log_submission(form_type, merchant_id, success: bool, error_message: str | None = None) -> None:
    """Insert a submission_logs row in its own session/transaction, so the log
    survives even when the main write that triggered it gets rolled back."""
    log_session = SessionLocal()
    try:
        log_session.add(
            SubmissionLog(
                form_type=form_type,
                merchant_id=str(merchant_id) if merchant_id else "",
                success=success,
                error_message=error_message,
            )
        )
        log_session.commit()
    finally:
        log_session.close()


def create_and_log(session, model_cls, form_type, merchant_id, **fields):
    """Insert a single record tied to an existing merchant_id (site_applications,
    products, reports) and log the attempt. Returns (obj, error)."""
    try:
        obj = model_cls(merchant_id=merchant_id, **fields)
        session.add(obj)
        session.commit()
        session.refresh(obj)
    except Exception as exc:
        session.rollback()
        log_submission(form_type, merchant_id, success=False, error_message=str(exc))
        return None, str(exc)
    log_submission(form_type, merchant_id, success=True)
    return obj, None
