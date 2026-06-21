from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import func

from app.api.serializers import serialize
from app.db.session import SessionLocal
from app.models import FormType, Merchant, MerchantInfoForm, Product, Report, SiteApplication, SubmissionLog
from app.services.aggregation import get_clusters
from app.services.ingestion import create_and_log, log_submission
from app.services.validation import (
    validate_merchant_info_payload,
    validate_product_payload,
    validate_report_payload,
    validate_site_application_payload,
)

app = Flask(__name__)
CORS(app)


@app.get("/api/health")
def health():
    session = SessionLocal()
    try:
        count = session.query(Merchant).count()
        sample = session.query(Merchant).limit(3).all()
        return jsonify(
            {
                "db_connected": True,
                "merchants_count": count,
                "sample": [serialize(m) for m in sample],
            }
        )
    finally:
        session.close()


@app.post("/api/merchant-info")
def submit_merchant_info():
    data = request.get_json(force=True) or {}
    error = validate_merchant_info_payload(data)
    if error:
        log_submission(FormType.merchant_info, merchant_id=None, success=False, error_message=error)
        return jsonify({"error": error}), 400

    session = SessionLocal()
    try:
        merchant = Merchant(name=data.get("business_name", ""))
        session.add(merchant)
        session.flush()  # assigns merchant.id without committing yet

        form = MerchantInfoForm(
            merchant_id=merchant.id,
            business_name=data.get("business_name", ""),
            license_no=data.get("license_no", ""),
            contact=data.get("contact", ""),
        )
        session.add(form)
        session.commit()
        session.refresh(form)
    except Exception as exc:
        session.rollback()
        log_submission(FormType.merchant_info, merchant_id=None, success=False, error_message=str(exc))
        return jsonify({"error": str(exc)}), 400
    finally:
        session.close()

    log_submission(FormType.merchant_info, form.merchant_id, success=True)
    return jsonify(serialize(form)), 201


@app.post("/api/site-applications")
def submit_site_application():
    data = request.get_json(force=True) or {}
    merchant_id = data.get("merchant_id")
    session = SessionLocal()
    try:
        error = validate_site_application_payload(session, data)
        if error:
            log_submission(FormType.site_application, merchant_id, success=False, error_message=error)
            return jsonify({"error": error}), 400

        obj, error = create_and_log(
            session,
            SiteApplication,
            FormType.site_application,
            merchant_id,
            lat=data.get("lat"),
            lng=data.get("lng"),
            address=data.get("address", ""),
        )
    finally:
        session.close()
    if error:
        return jsonify({"error": error}), 400
    return jsonify(serialize(obj)), 201


@app.get("/api/site-applications/clusters")
def site_application_clusters():
    args = request.args
    required = ["min_lat", "min_lng", "max_lat", "max_lng"]
    missing = [k for k in required if k not in args]
    if missing:
        return jsonify({"error": f"missing required query params: {missing}"}), 400

    try:
        min_lat = float(args["min_lat"])
        min_lng = float(args["min_lng"])
        max_lat = float(args["max_lat"])
        max_lng = float(args["max_lng"])
        zoom = int(args.get("zoom", 5))
    except ValueError:
        return jsonify({"error": "min_lat/min_lng/max_lat/max_lng/zoom must be numbers"}), 400

    session = SessionLocal()
    try:
        clusters = get_clusters(session, min_lat, min_lng, max_lat, max_lng, zoom)
        return jsonify(clusters)
    finally:
        session.close()


@app.post("/api/products")
def submit_product():
    data = request.get_json(force=True) or {}
    merchant_id = data.get("merchant_id")
    session = SessionLocal()
    try:
        error = validate_product_payload(session, data)
        if error:
            log_submission(FormType.product, merchant_id, success=False, error_message=error)
            return jsonify({"error": error}), 400

        obj, error = create_and_log(
            session,
            Product,
            FormType.product,
            merchant_id,
            name=data.get("name", ""),
            category=data.get("category", ""),
            price=data.get("price"),
        )
    finally:
        session.close()
    if error:
        return jsonify({"error": error}), 400
    return jsonify(serialize(obj)), 201


@app.post("/api/reports")
def submit_report():
    data = request.get_json(force=True) or {}
    merchant_id = data.get("merchant_id")
    session = SessionLocal()
    try:
        error = validate_report_payload(session, data)
        if error:
            log_submission(FormType.report, merchant_id, success=False, error_message=error)
            return jsonify({"error": error}), 400

        obj, error = create_and_log(
            session,
            Report,
            FormType.report,
            merchant_id,
            period=data.get("period", ""),
            metrics=data.get("metrics", {}),
        )
    finally:
        session.close()
    if error:
        return jsonify({"error": error}), 400
    return jsonify(serialize(obj)), 201


@app.get("/api/reports")
def list_reports():
    merchant_id = request.args.get("merchant_id")
    session = SessionLocal()
    try:
        query = session.query(Report)
        if merchant_id:
            query = query.filter(Report.merchant_id == merchant_id)
        rows = query.order_by(Report.created_at.desc()).all()
        return jsonify([serialize(r) for r in rows])
    finally:
        session.close()


@app.get("/api/submission-logs/stats")
def submission_stats():
    form_type = request.args.get("form_type")
    session = SessionLocal()
    try:
        query = session.query(
            SubmissionLog.form_type, SubmissionLog.success, func.count().label("count")
        ).group_by(SubmissionLog.form_type, SubmissionLog.success)
        if form_type:
            query = query.filter(SubmissionLog.form_type == form_type)
        rows = query.all()

        counts: dict[str, dict[str, int]] = {}
        for ft, success, count in rows:
            bucket = counts.setdefault(ft.value, {"success": 0, "failure": 0})
            bucket["success" if success else "failure"] += count

        stats = []
        for ft, bucket in counts.items():
            total = bucket["success"] + bucket["failure"]
            stats.append(
                {
                    "form_type": ft,
                    "total": total,
                    "success": bucket["success"],
                    "success_rate": (bucket["success"] / total) if total else 0.0,
                }
            )
        return jsonify(stats)
    finally:
        session.close()


@app.get("/api/submission-logs")
def list_submission_logs():
    form_type = request.args.get("form_type")
    success = request.args.get("success")
    session = SessionLocal()
    try:
        query = session.query(SubmissionLog)
        if form_type:
            query = query.filter(SubmissionLog.form_type == form_type)
        if success is not None:
            query = query.filter(SubmissionLog.success == (success.lower() == "true"))
        rows = query.order_by(SubmissionLog.created_at.desc()).limit(5).all()
        return jsonify([serialize(r) for r in rows])
    finally:
        session.close()


if __name__ == "__main__":
    app.run(port=5000, debug=True)
