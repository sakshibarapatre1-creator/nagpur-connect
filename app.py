import os
from datetime import datetime
from functools import wraps
from urllib.parse import urlparse

from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-before-publishing")
database_url = os.environ.get("DATABASE_URL", "sqlite:///nagpur_connect.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to continue."
csrf = CSRFProtect(app)

CATEGORIES = [
    "Electrician", "Plumber", "Carpenter", "Painter", "Beautician",
    "AC Repair", "Appliance Repair", "Home Cleaning", "Pest Control",
    "Car Mechanic", "Bike Mechanic", "Tyre Repair", "Car Washing",
    "Mobile Repair", "Computer Repair", "Tailor", "Mehendi Artist",
    "Makeup Artist", "Photographer", "Tutor", "Laundry", "Packers & Movers",
    "Gardener", "RO / Water Purifier Repair", "Other"
]
AREAS = [
    "Dharampeth", "Sitabuldi", "Manish Nagar", "Wardhaman Nagar",
    "Sadar", "Mahal", "Pratap Nagar", "Besa", "Hingna", "Mihan",
    "Nandanvan", "Trimurti Nagar", "Civil Lines", "Other Nagpur"
]

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")
    is_approved = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    provider_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, nullable=False)
    area = db.Column(db.String(80), nullable=False)
    price = db.Column(db.String(80), nullable=True)
    availability = db.Column(db.String(120), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    provider = db.relationship("User", backref="services")

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(db.Integer, db.ForeignKey("service.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    preferred_date = db.Column(db.String(30), nullable=True)
    status = db.Column(db.String(20), default="Pending", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    service = db.relationship("Service", backref="bookings")
    customer = db.relationship("User", foreign_keys=[customer_id])

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(db.Integer, db.ForeignKey("service.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.String(600), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    service = db.relationship("Service", backref="reviews")
    customer = db.relationship("User")

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped

def provider_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "provider":
            abort(403)
        if not current_user.is_approved:
            flash("Your provider account is awaiting admin approval.", "warning")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_lists():
    return {"categories": CATEGORIES, "areas": AREAS, "now_year": datetime.utcnow().year}

@app.route("/")
def index():
    services = Service.query.filter_by(is_active=True).join(User).filter(User.is_approved.is_(True)).order_by(Service.created_at.desc()).limit(6).all()
    return render_template("index.html", services=services)

@app.route("/services")
def services():
    query = Service.query.join(User).filter(Service.is_active.is_(True), User.is_approved.is_(True))
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    area = request.args.get("area", "").strip()
    if search:
        term = f"%{search}%"
        query = query.filter(or_(Service.title.ilike(term), Service.description.ilike(term), Service.category.ilike(term), User.name.ilike(term), Service.area.ilike(term)))
    if category in CATEGORIES:
        query = query.filter(Service.category == category)
    if area in AREAS:
        query = query.filter(Service.area == area)
    results = query.order_by(Service.created_at.desc()).all()
    return render_template("services.html", services=results, q=search, selected_category=category, selected_area=area)

@app.route("/service/<int:service_id>")
def service_detail(service_id):
    service = db.get_or_404(Service, service_id)
    if not service.is_active or not service.provider.is_approved:
        abort(404)
    return render_template("service_detail.html", service=service)

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "customer")
        if not name or len(name) > 100 or not email or len(email) > 160 or not phone or len(phone) > 20:
            flash("Please complete all fields using valid lengths.", "danger")
        elif role not in ("customer", "provider"):
            flash("Please select a valid account type.", "danger")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
        else:
            user = User(name=name, email=email, phone=phone, role=role, is_approved=(role == "customer"))
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            if role == "provider":
                flash("Account created. Your provider profile needs admin approval before listings become public.", "success")
            else:
                flash("Welcome to Nagpur Connect!", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash("You are now logged in.", "success")
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin"))
    if current_user.role == "provider":
        return render_template("provider_dashboard.html",
                               services=Service.query.filter_by(provider_id=current_user.id).order_by(Service.created_at.desc()).all(),
                               bookings=Booking.query.join(Service).filter(Service.provider_id == current_user.id).order_by(Booking.created_at.desc()).all())
    bookings = Booking.query.filter_by(customer_id=current_user.id).order_by(Booking.created_at.desc()).all()
    return render_template("customer_dashboard.html", bookings=bookings)

@app.route("/provider/service/new", methods=["GET", "POST"])
@provider_required
def new_service():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()
        area = request.form.get("area", "")
        price = request.form.get("price", "").strip()[:80]
        availability = request.form.get("availability", "").strip()[:120]
        if not title or len(title) > 120 or category not in CATEGORIES or area not in AREAS or len(description) < 15:
            flash("Please complete the form. Description must be at least 15 characters.", "danger")
        else:
            service = Service(provider_id=current_user.id, title=title, category=category,
                              description=description, area=area, price=price, availability=availability)
            db.session.add(service)
            db.session.commit()
            flash("Your service listing has been added.", "success")
            return redirect(url_for("dashboard"))
    return render_template("service_form.html")

@app.route("/provider/service/<int:service_id>/toggle", methods=["POST"])
@provider_required
def toggle_service(service_id):
    service = db.get_or_404(Service, service_id)
    if service.provider_id != current_user.id:
        abort(403)
    service.is_active = not service.is_active
    db.session.commit()
    flash("Listing visibility updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/book/<int:service_id>", methods=["POST"])
@login_required
def book_service(service_id):
    if current_user.role != "customer":
        flash("Please use a customer account to request a booking.", "warning")
        return redirect(url_for("service_detail", service_id=service_id))
    service = db.get_or_404(Service, service_id)
    if not service.is_active or not service.provider.is_approved:
        abort(404)
    message = request.form.get("message", "").strip()
    preferred_date = request.form.get("preferred_date", "").strip()[:30]
    if len(message) < 10 or len(message) > 1000:
        flash("Please describe your requirement in at least 10 characters.", "danger")
    else:
        booking = Booking(service_id=service.id, customer_id=current_user.id,
                          message=message, preferred_date=preferred_date)
        db.session.add(booking)
        db.session.commit()
        flash("Booking request sent. The provider can see it in their dashboard.", "success")
    return redirect(url_for("service_detail", service_id=service_id))

@app.route("/booking/<int:booking_id>/status", methods=["POST"])
@provider_required
def update_booking(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    if booking.service.provider_id != current_user.id:
        abort(403)
    status = request.form.get("status")
    if status not in ("Accepted", "Completed", "Declined"):
        abort(400)
    booking.status = status
    db.session.commit()
    flash("Booking status updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/booking/<int:booking_id>/review", methods=["POST"])
@login_required
def add_review(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    if booking.customer_id != current_user.id or booking.status != "Completed":
        abort(403)
    if Review.query.filter_by(service_id=booking.service_id, customer_id=current_user.id).first():
        flash("You have already reviewed this service.", "warning")
    else:
        try:
            rating = int(request.form.get("rating", "5"))
        except ValueError:
            rating = 0
        comment = request.form.get("comment", "").strip()
        if rating not in range(1, 6) or len(comment) < 3 or len(comment) > 600:
            flash("Please enter a rating from 1 to 5 and a short comment.", "danger")
        else:
            db.session.add(Review(service_id=booking.service_id, customer_id=current_user.id, rating=rating, comment=comment))
            db.session.commit()
            flash("Thank you for your review.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin")
@admin_required
def admin():
    providers = User.query.filter_by(role="provider").order_by(User.created_at.desc()).all()
    listings = Service.query.order_by(Service.created_at.desc()).limit(100).all()
    return render_template("admin.html", providers=providers, listings=listings)

@app.route("/admin/provider/<int:user_id>/approve", methods=["POST"])
@admin_required
def approve_provider(user_id):
    user = db.get_or_404(User, user_id)
    if user.role != "provider":
        abort(400)
    user.is_approved = not user.is_approved
    db.session.commit()
    flash("Provider approval updated.", "success")
    return redirect(url_for("admin"))

@app.route("/admin/service/<int:service_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_service(service_id):
    service = db.get_or_404(Service, service_id)
    service.is_active = not service.is_active
    db.session.commit()
    flash("Listing status updated.", "success")
    return redirect(url_for("admin"))

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/privacy")
def privacy():
    return render_template("privacy.html")

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You don't have permission to view this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page or service could not be found."), 404

def initialize_database():
    with app.app_context():
        db.create_all()
        admin_email = os.environ.get("ADMIN_EMAIL")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_email and admin_password and not User.query.filter_by(email=admin_email.lower()).first():
            admin_user = User(name="Site Admin", email=admin_email.lower(), phone="Not public", role="admin", is_approved=True)
            admin_user.set_password(admin_password)
            db.session.add(admin_user)
            db.session.commit()

initialize_database()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
