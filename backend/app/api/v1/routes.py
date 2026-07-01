from datetime import timedelta
from functools import wraps
from typing import Dict, List, Optional, Tuple

from flask import flash, jsonify, make_response, redirect, render_template, request, url_for
from flask_jwt_extended import (
    create_access_token,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request,
)
from passlib.hash import pbkdf2_sha256

from ...db_con import database_setup
from . import version_one as api_v1


def _get_db():
    return database_setup()


def _current_phone() -> Optional[str]:
    verify_jwt_in_request(optional=True)
    return get_jwt_identity()


def _get_user(phone: str) -> Optional[Tuple]:
    """Returns (phone, fname, lname, role) or None."""
    db = _get_db()
    try:
        db.cursor.execute(
            "SELECT phone, fname, lname, role FROM users WHERE phone = %s",
            (phone,),
        )
        row = db.cursor.fetchone()
        return row
    finally:
        db.close()


def _login_required_page(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request(optional=True)
        phone = get_jwt_identity()
        if not phone:
            return redirect(url_for("api_v1.users", next=request.path))
        user = _get_user(phone)
        if not user:
            resp = make_response(redirect(url_for("api_v1.users")))
            unset_jwt_cookies(resp)
            return resp
        return f(user=user, *args, **kwargs)

    return wrapper


def _dummy_lat_lon_from_address(address: str) -> Tuple[float, float]:
    if not address:
        return -4.043477, 39.668206
    a = address.lower()
    if "mombasa" in a:
        return -4.043477, 39.668206
    if "rongai" in a:
        return -1.3183, 36.7530
    if "nairobi" in a:
        return -1.2921, 36.8219
    return -4.043477, 39.668206


def _dummy_places(lat: float, lon: float) -> List[Dict]:
    base = [
        ("Rongai Veterinary Clinic", 4.4, "Rongai, Nairobi"),
        ("Mombasa Animal Care", 4.6, "Nyali, Mombasa"),
        ("Healthy Paws Hospital", 4.2, "Kilimani, Nairobi"),
        ("Coastline Vet Services", 4.5, "Likoni, Mombasa"),
        ("Green Pastures Vet", 4.3, "Rongai, Nairobi"),
    ]
    places = []
    for i, (name, rating, vicinity) in enumerate(base):
        dlat = (i - 2) * 0.005
        dlng = (i - 2) * 0.006
        places.append(
            {
                "name": name,
                "rating": rating,
                "vicinity": vicinity,
                "geometry": {"location": {"lat": lat + dlat, "lng": lon + dlng}},
            }
        )
    return places


def _set_login_cookie(resp, phone: str):
    token = create_access_token(identity=phone, expires_delta=timedelta(days=7))
    set_access_cookies(resp, token)
    return resp


@api_v1.route("/", methods=["GET", "POST"])
def index():
    phone = _current_phone()
    user = _get_user(phone) if phone else None

    if request.method == "GET":
        return render_template(
            "index.html",
            phone=phone,
            role=user[3] if user else None,
        )

    address = request.form.get("address") or ""
    lat, lon = _dummy_lat_lon_from_address(address)
    places = _dummy_places(lat, lon)
    return render_template(
        "care.html",
        phone=phone,
        role=user[3] if user else None,
        places=places,
        lat=lat,
        lon=lon,
        address=address,
    )


@api_v1.route("/location", methods=["GET"])
def location():
    phone = _current_phone()
    user = _get_user(phone) if phone else None
    return render_template("location.html", phone=phone, role=user[3] if user else None)


@api_v1.route("/appointments", methods=["GET", "POST"])
@_login_required_page
def appointments(user):
    phone, fname, lname, role = user

    if request.method == "POST" and role == "farmer":
        animal_type = request.form.get("animal_type", "").strip()
        problem_summary = request.form.get("problem_summary", "").strip()
        location_text = request.form.get("location_text", "").strip()
        vet_name = request.form.get("vet_name", "").strip() or None
        preferred_date = request.form.get("preferred_date") or None
        preferred_time = request.form.get("preferred_time") or None

        if not all([animal_type, problem_summary, location_text]):
            flash("Animal type, problem, and location are required.", "danger")
        else:
            db = _get_db()
            try:
                db.cursor.execute(
                    """
                    INSERT INTO service_requests
                    (farmer_phone, vet_name, animal_type, problem_summary,
                     location_text, preferred_date, preferred_time, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')
                    """,
                    (
                        phone,
                        vet_name,
                        animal_type,
                        problem_summary,
                        location_text,
                        preferred_date or None,
                        preferred_time or None,
                    ),
                )
                db.conn.commit()
                flash("Request submitted. A vet can confirm it from their appointments page.", "success")
            except Exception:
                db.conn.rollback()
                flash("Could not save request. Check database connection.", "danger")
            finally:
                db.close()
        return redirect(url_for("api_v1.appointments"))

    db = _get_db()
    try:
        if role == "farmer":
            db.cursor.execute(
                """
                SELECT id, vet_name, animal_type, problem_summary, location_text,
                       preferred_date, preferred_time, status, created_at
                FROM service_requests
                WHERE farmer_phone = %s
                ORDER BY created_at DESC
                """,
                (phone,),
            )
        else:
            db.cursor.execute(
                """
                SELECT r.id, r.farmer_phone, u.fname, u.lname, r.vet_name,
                       r.animal_type, r.problem_summary, r.location_text,
                       r.preferred_date, r.preferred_time, r.status, r.created_at
                FROM service_requests r
                JOIN users u ON u.phone = r.farmer_phone
                ORDER BY r.created_at DESC
                """
            )
        rows = db.cursor.fetchall()
    finally:
        db.close()

    vet_name_prefill = request.args.get("vet_name", "")
    return render_template(
        "appointments.html",
        phone=phone,
        role=role,
        fname=fname,
        requests=rows,
        vet_name_prefill=vet_name_prefill,
    )


@api_v1.route("/requests/<int:request_id>/confirm", methods=["POST"])
@_login_required_page
def confirm_request(user, request_id):
    if user[3] != "vet":
        flash("Only vets can confirm requests.", "danger")
        return redirect(url_for("api_v1.appointments"))

    db = _get_db()
    try:
        db.cursor.execute(
            "UPDATE service_requests SET status = 'confirmed' WHERE id = %s AND status = 'pending'",
            (request_id,),
        )
        db.conn.commit()
        flash("Request confirmed.", "success")
    except Exception:
        db.conn.rollback()
        flash("Could not update request.", "danger")
    finally:
        db.close()
    return redirect(url_for("api_v1.appointments"))


@api_v1.route("/requests/<int:request_id>/decline", methods=["POST"])
@_login_required_page
def decline_request(user, request_id):
    if user[3] != "vet":
        flash("Only vets can decline requests.", "danger")
        return redirect(url_for("api_v1.appointments"))

    db = _get_db()
    try:
        db.cursor.execute(
            "UPDATE service_requests SET status = 'declined' WHERE id = %s AND status = 'pending'",
            (request_id,),
        )
        db.conn.commit()
        flash("Request declined.", "warning")
    except Exception:
        db.conn.rollback()
        flash("Could not update request.", "danger")
    finally:
        db.close()
    return redirect(url_for("api_v1.appointments"))


@api_v1.route("/register", methods=["GET", "POST"])
def addusers():
    if request.method == "GET":
        return render_template("register.html")

    fname = request.form.get("fname", "").strip()
    lname = request.form.get("lname", "").strip()
    phone = request.form.get("phone", "").strip()
    pword = request.form.get("pword", "")
    role = request.form.get("role", "farmer")
    if role not in ("farmer", "vet"):
        role = "farmer"

    if not all([fname, lname, phone, pword]):
        return render_template("register.html", error="All fields are required.")

    password_hash = pbkdf2_sha256.hash(pword)
    db = _get_db()
    try:
        db.cursor.execute(
            """
            INSERT INTO users (phone, fname, lname, password, role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (phone, fname, lname, password_hash, role),
        )
        db.conn.commit()
    except Exception:
        db.conn.rollback()
        return render_template(
            "register.html",
            error="Could not create account. Phone may already be registered, or database is not running.",
        )
    finally:
        db.close()

    resp = make_response(redirect(url_for("api_v1.index")))
    return _set_login_cookie(resp, phone)


@api_v1.route("/login", methods=["GET", "POST"])
def users():
    if request.method == "GET":
        return render_template("login.html", next_url=request.args.get("next"))

    phone = request.form.get("phone", "").strip()
    pword = request.form.get("pword", "")

    db = _get_db()
    try:
        db.cursor.execute(
            "SELECT password, role FROM users WHERE phone = %s",
            (phone,),
        )
        row = db.cursor.fetchone()
    except Exception:
        return render_template(
            "login.html",
            error="Database connection failed. Is Postgres running?",
        )
    finally:
        db.close()

    if not row or not pbkdf2_sha256.verify(pword, row[0]):
        return render_template("login.html", error="Invalid phone or password.")

    next_url = request.args.get("next") or url_for("api_v1.index")
    resp = make_response(redirect(next_url))
    return _set_login_cookie(resp, phone)


@api_v1.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    resp = make_response(redirect(url_for("api_v1.index")))
    unset_jwt_cookies(resp)
    return resp


@api_v1.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200
