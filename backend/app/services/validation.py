from app.models import Merchant


def validate_non_empty_string(value, field_name):
    if not isinstance(value, str) or not value.strip():
        return f"{field_name} is required and must be a non-empty string"
    return None


def validate_number_in_range(value, field_name, min_value, max_value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return f"{field_name} must be a number"
    if value < min_value or value > max_value:
        return f"{field_name} must be between {min_value} and {max_value}"
    return None


def validate_positive_number(value, field_name):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return f"{field_name} must be a number"
    if value <= 0:
        return f"{field_name} must be greater than 0"
    return None


def validate_merchant_exists(session, merchant_id):
    if not merchant_id:
        return "merchant_id is required"
    try:
        merchant = session.get(Merchant, merchant_id)
    except Exception:
        return "merchant_id is not a valid id"
    if merchant is None:
        return "merchant_id does not refer to an existing merchant"
    return None


def validate_merchant_info_payload(data):
    for field in ("business_name", "license_no", "contact"):
        error = validate_non_empty_string(data.get(field), field)
        if error:
            return error
    return None


def validate_site_application_payload(session, data):
    error = validate_merchant_exists(session, data.get("merchant_id"))
    if error:
        return error
    error = validate_non_empty_string(data.get("address"), "address")
    if error:
        return error
    error = validate_number_in_range(data.get("lat"), "lat", -90, 90)
    if error:
        return error
    error = validate_number_in_range(data.get("lng"), "lng", -180, 180)
    if error:
        return error
    return None


def validate_product_payload(session, data):
    error = validate_merchant_exists(session, data.get("merchant_id"))
    if error:
        return error
    error = validate_non_empty_string(data.get("name"), "name")
    if error:
        return error
    error = validate_positive_number(data.get("price"), "price")
    if error:
        return error
    return None


def validate_report_payload(session, data):
    error = validate_merchant_exists(session, data.get("merchant_id"))
    if error:
        return error
    error = validate_non_empty_string(data.get("period"), "period")
    if error:
        return error
    return None
