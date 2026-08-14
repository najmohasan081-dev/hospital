import datetime
import os
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for
)
from werkzeug.security import check_password_hash

import db

app = Flask(__name__)
app.secret_key = os.getenv(
    "SECRET_KEY",
    "careplus-hospital-secret-key"
)

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def patient_name(patient_id):
    if not patient_id:
        return "Unknown Patient"

    cache = getattr(g, "_patient_cache", None)

    if cache is None:
        cache = g._patient_cache = {}

    if patient_id not in cache:
        patient = db.get_row("patients", patient_id)
        cache[patient_id] = (
            patient["name"]
            if patient
            else "Unknown Patient"
        )

    return cache[patient_id]


def doctor_name(doctor_id):
    if not doctor_id:
        return "Unknown Doctor"

    cache = getattr(g, "_doctor_cache", None)

    if cache is None:
        cache = g._doctor_cache = {}

    if doctor_id not in cache:
        doctor = db.get_row("doctors", doctor_id)
        cache[doctor_id] = (
            doctor["name"]
            if doctor
            else "Unknown Doctor"
        )

    return cache[doctor_id]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):

        if not session.get("logged_in"):
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(db.DatabaseError)
def handle_database_error(error):

    return render_template(
        "db_error.html",
        error_message=str(error)
    ), 503


# ============================================================
# GLOBAL TEMPLATE DATA
# ============================================================

@app.context_processor
def utility_processor():

    def safe_count(table):
        try:
            return db.count_rows(table)
        except db.DatabaseError:
            return 0

    return dict(
        patient_name=patient_name,
        doctor_name=doctor_name,
        appointment_count=safe_count("appointments"),
        laboratory_count=safe_count("laboratory_tests"),
        prescription_count=safe_count("prescriptions"),
        payment_count=safe_count("payments"),
        department_count=safe_count("departments"),
        service_count=safe_count("services"),
    )


# ============================================================
# LOGIN
# ============================================================

@app.route("/")
def home():
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        user = db.find_user_by_username(username)

        if (
            user
            and check_password_hash(
                user["password_hash"],
                password
            )
        ):

            session["logged_in"] = True
            session["username"] = username

            flash(
                "Welcome back, Admin!",
                "success"
            )

            return redirect(
                url_for("dashboard")
            )

        flash(
            "Invalid username or password.",
            "error"
        )

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "info"
    )

    return redirect(
        url_for("login")
    )


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dashboard")
@login_required
def dashboard():

    today = datetime.date.today().isoformat()

    patients = db.list_all("patients")
    doctors = db.list_all("doctors")
    appointments = db.list_all("appointments")
    laboratory_tests = db.list_all("laboratory_tests")
    prescriptions = db.list_all("prescriptions")
    payments = db.list_all("payments")

    stats = {

        "total_patients":
            len(patients),

        "total_doctors":
            len(doctors),

        "todays_appointments":
            sum(
                1
                for appointment in appointments
                if appointment["date"] == today
            ),

        "completed_appointments":
            sum(
                1
                for appointment in appointments
                if appointment["status"] == "Completed"
            ),

        "pending_appointments":
            sum(
                1
                for appointment in appointments
                if appointment["status"] == "Scheduled"
            ),

        "laboratory_tests":
            len(laboratory_tests),

        "prescriptions":
            len(prescriptions),

        "total_payments":
            sum(
                float(payment["amount"])
                for payment in payments
            ),
    }

    recent_appointments = list(
        reversed(appointments[-5:])
    )

    recent_patients = list(
        reversed(patients[-5:])
    )

    recent_tests = list(
        reversed(laboratory_tests[-5:])
    )

    return render_template(
        "dashboard.html",
        stats=stats,
        recent_appointments=recent_appointments,
        recent_patients=recent_patients,
        recent_tests=recent_tests,
    )


# ============================================================
# PATIENTS
# ============================================================

@app.route("/patients")
@login_required
def patients_index():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    items = db.list_all("patients")

    if query:

        items = [
            patient
            for patient in items

            if query in patient["name"].lower()
            or query in patient["phone"].lower()
            or query in patient["email"].lower()
        ]

    return render_template(
        "patients/index.html",
        patients=items,
        query=query
    )


@app.route(
    "/patients/add",
    methods=["GET", "POST"]
)
@login_required
def patients_add():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Patient name is required.",
                "error"
            )

            return render_template(
                "patients/add.html",
                patient=None
            )

        db.insert_row("patients", {

            "name":
                name,

            "gender":
                request.form.get(
                    "gender",
                    ""
                ).strip(),

            "age":
                request.form.get(
                    "age",
                    ""
                ).strip(),

            "phone":
                request.form.get(
                    "phone",
                    ""
                ).strip(),

            "email":
                request.form.get(
                    "email",
                    ""
                ).strip(),

            "address":
                request.form.get(
                    "address",
                    ""
                ).strip(),
        })

        flash(
            "Patient added successfully.",
            "success"
        )

        return redirect(
            url_for("patients_index")
        )

    return render_template(
        "patients/add.html",
        patient=None
    )


@app.route(
    "/patients/edit/<int:patient_id>",
    methods=["GET", "POST"]
)
@login_required
def patients_edit(patient_id):

    patient = db.get_row(
        "patients",
        patient_id
    )

    if not patient:

        flash(
            "Patient not found.",
            "error"
        )

        return redirect(
            url_for("patients_index")
        )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Patient name is required.",
                "error"
            )

            return render_template(
                "patients/edit.html",
                patient=patient
            )

        db.update_row("patients", patient_id, {

            "name":
                name,

            "gender":
                request.form.get(
                    "gender",
                    ""
                ).strip(),

            "age":
                request.form.get(
                    "age",
                    ""
                ).strip(),

            "phone":
                request.form.get(
                    "phone",
                    ""
                ).strip(),

            "email":
                request.form.get(
                    "email",
                    ""
                ).strip(),

            "address":
                request.form.get(
                    "address",
                    ""
                ).strip(),
        })

        flash(
            "Patient updated successfully.",
            "success"
        )

        return redirect(
            url_for("patients_index")
        )

    return render_template(
        "patients/edit.html",
        patient=patient
    )


@app.route(
    "/patients/delete/<int:patient_id>",
    methods=["POST"]
)
@login_required
def patients_delete(patient_id):

    db.delete_row(
        "patients",
        patient_id
    )

    flash(
        "Patient deleted successfully.",
        "success"
    )

    return redirect(
        url_for("patients_index")
    )


# ============================================================
# DOCTORS
# ============================================================

@app.route("/doctors")
@login_required
def doctors_index():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    items = db.list_all("doctors")

    if query:

        items = [
            doctor
            for doctor in items

            if query in doctor["name"].lower()
            or query in doctor["specialization"].lower()
            or query in doctor["email"].lower()
        ]

    return render_template(
        "doctors/index.html",
        doctors=items,
        query=query
    )


@app.route(
    "/doctors/add",
    methods=["GET", "POST"]
)
@login_required
def doctors_add():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Doctor name is required.",
                "error"
            )

            return render_template(
                "doctors/add.html",
                doctor=None
            )

        db.insert_row("doctors", {

            "name":
                name,

            "specialization":
                request.form.get(
                    "specialization",
                    ""
                ).strip(),

            "phone":
                request.form.get(
                    "phone",
                    ""
                ).strip(),

            "email":
                request.form.get(
                    "email",
                    ""
                ).strip(),
        })

        flash(
            "Doctor added successfully.",
            "success"
        )

        return redirect(
            url_for("doctors_index")
        )

    return render_template(
        "doctors/add.html",
        doctor=None
    )


@app.route(
    "/doctors/edit/<int:doctor_id>",
    methods=["GET", "POST"]
)
@login_required
def doctors_edit(doctor_id):

    doctor = db.get_row(
        "doctors",
        doctor_id
    )

    if not doctor:

        flash(
            "Doctor not found.",
            "error"
        )

        return redirect(
            url_for("doctors_index")
        )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Doctor name is required.",
                "error"
            )

            return render_template(
                "doctors/edit.html",
                doctor=doctor
            )

        db.update_row("doctors", doctor_id, {

            "name":
                name,

            "specialization":
                request.form.get(
                    "specialization",
                    ""
                ).strip(),

            "phone":
                request.form.get(
                    "phone",
                    ""
                ).strip(),

            "email":
                request.form.get(
                    "email",
                    ""
                ).strip(),
        })

        flash(
            "Doctor updated successfully.",
            "success"
        )

        return redirect(
            url_for("doctors_index")
        )

    return render_template(
        "doctors/edit.html",
        doctor=doctor
    )


@app.route(
    "/doctors/delete/<int:doctor_id>",
    methods=["POST"]
)
@login_required
def doctors_delete(doctor_id):

    db.delete_row(
        "doctors",
        doctor_id
    )

    flash(
        "Doctor deleted successfully.",
        "success"
    )

    return redirect(
        url_for("doctors_index")
    )


# ============================================================
# APPOINTMENTS
# ============================================================

def validate_appointment_form():

    patient_id = request.form.get(
        "patient_id",
        ""
    )

    doctor_id = request.form.get(
        "doctor_id",
        ""
    )

    if not patient_id:
        return "Please select a patient."

    if not patient_id.isdigit():
        return "Invalid patient."

    if not db.get_row(
        "patients",
        int(patient_id)
    ):
        return "Please select a valid patient."

    if not doctor_id:
        return "Please select a doctor."

    if not doctor_id.isdigit():
        return "Invalid doctor."

    if not db.get_row(
        "doctors",
        int(doctor_id)
    ):
        return "Please select a valid doctor."

    if not request.form.get(
        "date",
        ""
    ).strip():

        return "Appointment date is required."

    if not request.form.get(
        "time",
        ""
    ).strip():

        return "Appointment time is required."

    return None


def appointment_form_data():

    return {

        "patient_id":
            int(
                request.form.get(
                    "patient_id"
                )
            ),

        "doctor_id":
            int(
                request.form.get(
                    "doctor_id"
                )
            ),

        "date":
            request.form.get(
                "date",
                ""
            ).strip(),

        "time":
            request.form.get(
                "time",
                ""
            ).strip(),

        "reason":
            request.form.get(
                "reason",
                ""
            ).strip(),

        "status":
            request.form.get(
                "status",
                "Scheduled"
            ).strip(),
    }


@app.route("/appointments")
@login_required
def appointments_index():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    items = db.list_all("appointments")

    if query:

        items = [

            appointment
            for appointment in items

            if query in appointment["date"]

            or query in appointment["time"]

            or query in appointment["reason"].lower()

            or query in patient_name(
                appointment["patient_id"]
            ).lower()

            or query in doctor_name(
                appointment["doctor_id"]
            ).lower()

            or query in appointment["status"].lower()
        ]

    return render_template(
        "appointments/index.html",
        appointments=items,
        query=query
    )


@app.route(
    "/appointments/add",
    methods=["GET", "POST"]
)
@login_required
def appointments_add():

    if request.method == "POST":

        error = validate_appointment_form()

        if error:

            flash(
                error,
                "error"
            )

            return render_template(
                "appointments/add.html",
                appointment=None,
                patients=db.list_all("patients"),
                doctors=db.list_all("doctors")
            )

        db.insert_row(
            "appointments",
            appointment_form_data()
        )

        flash(
            "Appointment saved successfully.",
            "success"
        )

        return redirect(
            url_for("appointments_index")
        )

    return render_template(
        "appointments/add.html",
        appointment=None,
        patients=db.list_all("patients"),
        doctors=db.list_all("doctors")
    )


@app.route(
    "/appointments/edit/<int:appointment_id>",
    methods=["GET", "POST"]
)
@login_required
def appointments_edit(appointment_id):

    appointment = db.get_row(
        "appointments",
        appointment_id
    )

    if not appointment:

        flash(
            "Appointment not found.",
            "error"
        )

        return redirect(
            url_for("appointments_index")
        )

    if request.method == "POST":

        error = validate_appointment_form()

        if error:

            flash(
                error,
                "error"
            )

            return render_template(
                "appointments/edit.html",
                appointment=appointment,
                patients=db.list_all("patients"),
                doctors=db.list_all("doctors")
            )

        db.update_row(
            "appointments",
            appointment_id,
            appointment_form_data()
        )

        flash(
            "Appointment updated successfully.",
            "success"
        )

        return redirect(
            url_for("appointments_index")
        )

    return render_template(
        "appointments/edit.html",
        appointment=appointment,
        patients=db.list_all("patients"),
        doctors=db.list_all("doctors")
    )


@app.route(
    "/appointments/delete/<int:appointment_id>",
    methods=["POST"]
)
@login_required
def appointments_delete(appointment_id):

    db.delete_row(
        "appointments",
        appointment_id
    )

    flash(
        "Appointment deleted successfully.",
        "success"
    )

    return redirect(
        url_for("appointments_index")
    )


# ============================================================
# LABORATORY
# ============================================================

@app.route("/laboratory")
@login_required
def laboratory_index():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    items = db.list_all("laboratory_tests")

    if query:

        items = [

            test
            for test in items

            if query in patient_name(
                test["patient_id"]
            ).lower()

            or query in test["test_name"].lower()

            or query in test["status"].lower()

            or query in test["result"].lower()
        ]

    return render_template(
        "laboratory/index.html",
        tests=items,
        query=query
    )


@app.route(
    "/laboratory/add",
    methods=["GET", "POST"]
)
@login_required
def laboratory_add():

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id",
            ""
        )

        test_name = request.form.get(
            "test_name",
            ""
        ).strip()

        if (
            not patient_id
            or not patient_id.isdigit()
            or not db.get_row(
                "patients",
                int(patient_id)
            )
        ):

            flash(
                "Please select a valid patient.",
                "error"
            )

            return render_template(
                "laboratory/add.html",
                patients=db.list_all("patients")
            )

        if not test_name:

            flash(
                "Test name is required.",
                "error"
            )

            return render_template(
                "laboratory/add.html",
                patients=db.list_all("patients")
            )

        db.insert_row("laboratory_tests", {

            "patient_id":
                int(patient_id),

            "doctor_id":
                int(
                    request.form.get(
                        "doctor_id",
                        0
                    ) or 0
                ),

            "test_name":
                test_name,

            "test_date":
                request.form.get(
                    "test_date",
                    ""
                ).strip(),

            "result":
                request.form.get(
                    "result",
                    ""
                ).strip(),

            "normal_range":
                request.form.get(
                    "normal_range",
                    ""
                ).strip(),

            "status":
                request.form.get(
                    "status",
                    "Pending"
                ).strip(),
        })

        flash(
            "Laboratory test added successfully.",
            "success"
        )

        return redirect(
            url_for("laboratory_index")
        )

    return render_template(
        "laboratory/add.html",
        patients=db.list_all("patients"),
        doctors=db.list_all("doctors")
    )


@app.route(
    "/laboratory/edit/<int:test_id>",
    methods=["GET", "POST"]
)
@login_required
def laboratory_edit(test_id):

    test = db.get_row(
        "laboratory_tests",
        test_id
    )

    if not test:

        flash(
            "Laboratory test not found.",
            "error"
        )

        return redirect(
            url_for("laboratory_index")
        )

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id",
            ""
        )

        if (
            not patient_id
            or not patient_id.isdigit()
            or not db.get_row(
                "patients",
                int(patient_id)
            )
        ):

            flash(
                "Please select a valid patient.",
                "error"
            )

            return render_template(
                "laboratory/edit.html",
                test=test,
                patients=db.list_all("patients"),
                doctors=db.list_all("doctors")
            )

        db.update_row("laboratory_tests", test_id, {

            "patient_id":
                int(patient_id),

            "doctor_id":
                int(
                    request.form.get(
                        "doctor_id",
                        0
                    ) or 0
                ),

            "test_name":
                request.form.get(
                    "test_name",
                    ""
                ).strip(),

            "test_date":
                request.form.get(
                    "test_date",
                    ""
                ).strip(),

            "result":
                request.form.get(
                    "result",
                    ""
                ).strip(),

            "normal_range":
                request.form.get(
                    "normal_range",
                    ""
                ).strip(),

            "status":
                request.form.get(
                    "status",
                    "Pending"
                ).strip(),
        })

        flash(
            "Laboratory test updated successfully.",
            "success"
        )

        return redirect(
            url_for("laboratory_index")
        )

    return render_template(
        "laboratory/edit.html",
        test=test,
        patients=db.list_all("patients"),
        doctors=db.list_all("doctors")
    )


@app.route(
    "/laboratory/delete/<int:test_id>",
    methods=["POST"]
)
@login_required
def laboratory_delete(test_id):

    db.delete_row(
        "laboratory_tests",
        test_id
    )

    flash(
        "Laboratory test deleted successfully.",
        "success"
    )

    return redirect(
        url_for("laboratory_index")
    )


# ============================================================
# PRESCRIPTIONS
# ============================================================

@app.route("/prescriptions")
@login_required
def prescriptions_index():

    return render_template(
        "prescriptions/index.html",
        prescriptions=db.list_all("prescriptions")
    )


@app.route(
    "/prescriptions/add",
    methods=["GET", "POST"]
)
@login_required
def prescriptions_add():

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id",
            ""
        )

        doctor_id = request.form.get(
            "doctor_id",
            ""
        )

        medicine = request.form.get(
            "medicine",
            ""
        ).strip()

        if (
            not patient_id
            or not patient_id.isdigit()
            or not db.get_row(
                "patients",
                int(patient_id)
            )
        ):

            flash(
                "Please select a valid patient.",
                "error"
            )

            return render_template(
                "prescriptions/add.html",
                patients=db.list_all("patients"),
                doctors=db.list_all("doctors")
            )

        if not medicine:

            flash(
                "Medicine name is required.",
                "error"
            )

            return render_template(
                "prescriptions/add.html",
                patients=db.list_all("patients"),
                doctors=db.list_all("doctors")
            )

        db.insert_row("prescriptions", {

            "patient_id":
                int(patient_id),

            "doctor_id":
                int(doctor_id)
                if doctor_id.isdigit()
                else 0,

            "medicine":
                medicine,

            "dosage":
                request.form.get(
                    "dosage",
                    ""
                ).strip(),

            "duration":
                request.form.get(
                    "duration",
                    ""
                ).strip(),

            "instructions":
                request.form.get(
                    "instructions",
                    ""
                ).strip(),

            "date":
                request.form.get(
                    "date",
                    ""
                ).strip(),
        })

        flash(
            "Prescription created successfully.",
            "success"
        )

        return redirect(
            url_for("prescriptions_index")
        )

    return render_template(
        "prescriptions/add.html",
        patients=db.list_all("patients"),
        doctors=db.list_all("doctors")
    )


# ============================================================
# MEDICAL RECORDS
# ============================================================

@app.route("/medical-records")
@login_required
def medical_records_index():

    return render_template(
        "medical_records/index.html",
        records=db.list_all("medical_records")
    )


@app.route(
    "/medical-records/add",
    methods=["GET", "POST"]
)
@login_required
def medical_records_add():

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id",
            ""
        )

        if (
            not patient_id
            or not patient_id.isdigit()
            or not db.get_row(
                "patients",
                int(patient_id)
            )
        ):

            flash(
                "Please select a valid patient.",
                "error"
            )

            return render_template(
                "medical_records/add.html",
                patients=db.list_all("patients"),
                doctors=db.list_all("doctors")
            )

        db.insert_row("medical_records", {

            "patient_id":
                int(patient_id),

            "doctor_id":
                int(
                    request.form.get(
                        "doctor_id",
                        0
                    ) or 0
                ),

            "diagnosis":
                request.form.get(
                    "diagnosis",
                    ""
                ).strip(),

            "symptoms":
                request.form.get(
                    "symptoms",
                    ""
                ).strip(),

            "treatment":
                request.form.get(
                    "treatment",
                    ""
                ).strip(),

            "notes":
                request.form.get(
                    "notes",
                    ""
                ).strip(),

            "date":
                request.form.get(
                    "date",
                    ""
                ).strip(),
        })

        flash(
            "Medical record added successfully.",
            "success"
        )

        return redirect(
            url_for("medical_records_index")
        )

    return render_template(
        "medical_records/add.html",
        patients=db.list_all("patients"),
        doctors=db.list_all("doctors")
    )


# ============================================================
# BILLING / PAYMENTS
# ============================================================

@app.route("/billing")
@login_required
def billing_index():

    payments = db.list_all("payments")

    total = sum(
        float(payment["amount"])
        for payment in payments
    )

    return render_template(
        "billing/index.html",
        payments=payments,
        total=total
    )


@app.route(
    "/billing/add",
    methods=["GET", "POST"]
)
@login_required
def billing_add():

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id",
            ""
        )

        amount = request.form.get(
            "amount",
            ""
        ).strip()

        if (
            not patient_id
            or not patient_id.isdigit()
            or not db.get_row(
                "patients",
                int(patient_id)
            )
        ):

            flash(
                "Please select a valid patient.",
                "error"
            )

            return render_template(
                "billing/add.html",
                patients=db.list_all("patients")
            )

        try:

            amount_value = float(amount)

            if amount_value < 0:
                raise ValueError

        except ValueError:

            flash(
                "Please enter a valid amount.",
                "error"
            )

            return render_template(
                "billing/add.html",
                patients=db.list_all("patients")
            )

        db.insert_row("payments", {

            "patient_id":
                int(patient_id),

            "service":
                request.form.get(
                    "service",
                    ""
                ).strip(),

            "amount":
                amount_value,

            "status":
                request.form.get(
                    "status",
                    "Unpaid"
                ).strip(),

            "date":
                request.form.get(
                    "date",
                    ""
                ).strip(),
        })

        flash(
            "Payment record added successfully.",
            "success"
        )

        return redirect(
            url_for("billing_index")
        )

    return render_template(
        "billing/add.html",
        patients=db.list_all("patients")
    )


# ============================================================
# REPORTS
# ============================================================

@app.route("/reports")
@login_required
def reports():

    appointments = db.list_all("appointments")
    laboratory_tests = db.list_all("laboratory_tests")
    payments = db.list_all("payments")

    completed = sum(
        1
        for appointment in appointments
        if appointment["status"] == "Completed"
    )

    scheduled = sum(
        1
        for appointment in appointments
        if appointment["status"] == "Scheduled"
    )

    cancelled = sum(
        1
        for appointment in appointments
        if appointment["status"] == "Cancelled"
    )

    laboratory_completed = sum(
        1
        for test in laboratory_tests
        if test["status"] == "Completed"
    )

    laboratory_pending = sum(
        1
        for test in laboratory_tests
        if test["status"] == "Pending"
    )

    total_income = sum(
        float(payment["amount"])
        for payment in payments
        if payment["status"] == "Paid"
    )

    total_unpaid = sum(
        float(payment["amount"])
        for payment in payments
        if payment["status"] == "Unpaid"
    )

    report = {

        "patients":
            db.count_rows("patients"),

        "doctors":
            db.count_rows("doctors"),

        "appointments":
            len(appointments),

        "completed_appointments":
            completed,

        "scheduled_appointments":
            scheduled,

        "cancelled_appointments":
            cancelled,

        "laboratory_tests":
            len(laboratory_tests),

        "laboratory_completed":
            laboratory_completed,

        "laboratory_pending":
            laboratory_pending,

        "prescriptions":
            db.count_rows("prescriptions"),

        "medical_records":
            db.count_rows("medical_records"),

        "total_income":
            total_income,

        "total_unpaid":
            total_unpaid,
    }

    return render_template(
        "reports/index.html",
        report=report
    )


# ============================================================
# COMPLETED APPOINTMENTS
# ============================================================

@app.route("/completed-appointments")
@login_required
def completed_appointments():

    items = [

        appointment
        for appointment in db.list_all("appointments")

        if appointment["status"]
        == "Completed"
    ]

    return render_template(
        "completed_appointments.html",
        appointments=items
    )


# ============================================================
# DEPARTMENT
# ============================================================

@app.route("/departments")
@login_required
def departments_index():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    items = db.list_all("departments")

    if query:

        items = [
            department
            for department in items
            if query in department["name"].lower()
            or query in department["description"].lower()
        ]

    return render_template(
        "departments/index.html",
        departments=items,
        query=query
    )


@app.route(
    "/departments/add",
    methods=["GET", "POST"]
)
@login_required
def departments_add():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Department name is required.",
                "error"
            )

            return render_template(
                "departments/add.html",
                department=None
            )

        db.insert_row("departments", {
            "name":
                name,
            "description":
                request.form.get(
                    "description",
                    ""
                ).strip(),
        })

        flash(
            "Department added successfully.",
            "success"
        )

        return redirect(
            url_for("departments_index")
        )

    return render_template(
        "departments/add.html",
        department=None
    )


@app.route(
    "/departments/edit/<int:department_id>",
    methods=["GET", "POST"]
)
@login_required
def departments_edit(department_id):

    department = db.get_row(
        "departments",
        department_id
    )

    if not department:

        flash(
            "Department not found.",
            "error"
        )

        return redirect(
            url_for("departments_index")
        )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Department name is required.",
                "error"
            )

            return render_template(
                "departments/edit.html",
                department=department
            )

        db.update_row("departments", department_id, {
            "name":
                name,
            "description":
                request.form.get(
                    "description",
                    ""
                ).strip(),
        })

        flash(
            "Department updated successfully.",
            "success"
        )

        return redirect(
            url_for("departments_index")
        )

    return render_template(
        "departments/edit.html",
        department=department
    )


@app.route(
    "/departments/delete/<int:department_id>",
    methods=["POST"]
)
@login_required
def departments_delete(department_id):

    db.delete_row(
        "departments",
        department_id
    )

    flash(
        "Department deleted successfully.",
        "success"
    )

    return redirect(
        url_for("departments_index")
    )


# ============================================================
# SERVICE
# ============================================================

@app.route("/services")
@login_required
def services_index():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()

    items = db.list_all("services")

    if query:

        items = [
            service
            for service in items
            if query in service["name"].lower()
            or query in service["description"].lower()
        ]

    return render_template(
        "services/index.html",
        services=items,
        query=query
    )


@app.route(
    "/services/add",
    methods=["GET", "POST"]
)
@login_required
def services_add():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Service name is required.",
                "error"
            )

            return render_template(
                "services/add.html",
                service=None
            )

        price = request.form.get(
            "price",
            ""
        ).strip()

        try:

            price_value = float(price)

            if price_value < 0:
                raise ValueError

        except ValueError:

            flash(
                "Please enter a valid price.",
                "error"
            )

            return render_template(
                "services/add.html",
                service=None
            )

        db.insert_row("services", {
            "name":
                name,
            "description":
                request.form.get(
                    "description",
                    ""
                ).strip(),
            "price":
                price_value,
        })

        flash(
            "Service added successfully.",
            "success"
        )

        return redirect(
            url_for("services_index")
        )

    return render_template(
        "services/add.html",
        service=None
    )


@app.route(
    "/services/edit/<int:service_id>",
    methods=["GET", "POST"]
)
@login_required
def services_edit(service_id):

    service = db.get_row(
        "services",
        service_id
    )

    if not service:

        flash(
            "Service not found.",
            "error"
        )

        return redirect(
            url_for("services_index")
        )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:

            flash(
                "Service name is required.",
                "error"
            )

            return render_template(
                "services/edit.html",
                service=service
            )

        price = request.form.get(
            "price",
            ""
        ).strip()

        try:

            price_value = float(price)

            if price_value < 0:
                raise ValueError

        except ValueError:

            flash(
                "Please enter a valid price.",
                "error"
            )

            return render_template(
                "services/edit.html",
                service=service
            )

        db.update_row("services", service_id, {
            "name":
                name,
            "description":
                request.form.get(
                    "description",
                    ""
                ).strip(),
            "price":
                price_value,
        })

        flash(
            "Service updated successfully.",
            "success"
        )

        return redirect(
            url_for("services_index")
        )

    return render_template(
        "services/edit.html",
        service=service
    )


@app.route(
    "/services/delete/<int:service_id>",
    methods=["POST"]
)
@login_required
def services_delete(service_id):

    db.delete_row(
        "services",
        service_id
    )

    flash(
        "Service deleted successfully.",
        "success"
    )

    return redirect(
        url_for("services_index")
    )


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )
