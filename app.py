from flask import Flask, flash, redirect, render_template, request, url_for, session
from sqlalchemy import or_
from database import db
from models import Booking, User, Trek
from datetime import datetime, date

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///trekking.db'
app.config["SECRET_KEY"] = "my_secret_key"
db.init_app(app)
    

@app.route('/')
def home():
    return render_template("home.html")

@app.route("/register/user", methods=["GET", "POST"])
def register_user():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        mobile = request.form.get("mobile")
        password = request.form.get("password")
        confirm_password = request.form.get("cpassword")
        role = request.form.get("role") 

        if User.query.filter_by(email=email).first():
            flash("Email already exists. Please use a different email.")
            return redirect(url_for("register_user"))
        
        if password != confirm_password:
            flash("Passwords do not match. Please try again.")
            return redirect(url_for("register_user"))
        
        if role == "staff":
            flash("Wait until admin approves your account.")
            new_user = User(username=username, email=email, mobile=mobile, password=password, role=role, is_blacklist=False, is_approved=False)
            db.session.add(new_user)
            db.session.commit()
            return redirect(url_for("login"))

        new_user = User(username=username, email=email, mobile=mobile, password=password, role=role, is_blacklist=False, is_approved=True)

        db.session.add(new_user)
        db.session.commit()
        
        flash("User registered successfully!")
        return redirect(url_for("login"))
    return render_template("register_user.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and user.password == password:
            if user.is_blacklist:
                flash("Your account is blacklisted. Please contact support.")
                return redirect(url_for("login"))
            elif not user.is_approved:
                flash("Your account is not approved yet. Please wait for approval.")
                return redirect(url_for("login"))
            else:
                session["user_id"] = user.id
                session["email"] = user.email
                session["role"] = user.role
                flash("Login successful!")
                return redirect(url_for("dashboard"))
        else:
            flash("Invalid email or password. Please try again.")
            return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))

@app.route("/admin/create_trek", methods=["GET", "POST"])
def create_trek():
    if request.method == "POST":
        trek_name = request.form.get("trek_name")
        location = request.form.get("location")
        difficulty = request.form.get("difficulty")
        duration = request.form.get("duration")
        available_slots = request.form.get("available_slots")
        assigned_staff_id = request.form.get("assigned_staff_id")
        status = request.form.get("status")
        start_date = datetime.strptime(request.form.get("start_date"),"%Y-%m-%d").date()
        end_date = datetime.strptime(request.form.get("end_date"),"%Y-%m-%d").date()

        new_trek = Trek(
            trek_name=trek_name,
            location=location,
            difficulty=difficulty,
            duration=duration,
            available_slots=available_slots,
            assigned_staff_id=assigned_staff_id,
            status=status,
            start_date=start_date,
            end_date=end_date
        )

        db.session.add(new_trek)
        db.session.commit()

        flash("Trek created successfully!")
        return redirect(url_for("view_trek_list"))
    staff_members = User.query.filter_by(role="staff").all()
    return render_template("admin/create_trek.html", staff_members=staff_members)

@app.route("/dashboard")
def dashboard():
    if "email" not in session:
        flash("Please log in to access the dashboard.")
        return redirect(url_for("login"))

    user = User.query.filter_by(email=session["email"]).first()
    if not user:
        flash("User not found. Please log in again.")
        return redirect(url_for("login"))
    elif user.is_blacklist:
        flash("Your account is blacklisted. Please contact support.")
        return redirect(url_for("login"))
        
    if user.role == "trekker":
        return redirect(url_for("trekker_dashboard"))
    elif user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    elif user.role == "staff":
        return redirect(url_for("staff_dashboard"))
    else:
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))
    
@app.route("/trekker/trekker_dashboard")
def trekker_dashboard():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))
    
    user = User.query.filter_by(id=session["user_id"]).first()

    return render_template("trekker/trekker_dashboard.html", user=user)

@app.route("/admin/admin_dashboard")
def admin_dashboard():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "admin":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))
    return render_template("admin/admin_dashboard.html")

@app.route("/staff/staff_dashboard")
def staff_dashboard():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "staff":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))
    
    user = User.query.filter_by(id=session["user_id"]).first()

    return render_template("Staff/staff_dashboard.html", user=user)

@app.route("/admin/trek_list")
def view_trek_list():
    search = request.args.get("search")
    if search:
        treks = Trek.query.filter(
            or_(
                Trek.trek_name.ilike(f"%{search}%"),
                Trek.location.ilike(f"%{search}%"),
                Trek.difficulty.ilike(f"%{search}%")
            )
        ).all()
    else:
        treks = Trek.query.all()
    return render_template("admin/trek_list.html", treks=treks)

@app.route("/admin/edit_trek/<int:trek_id>", methods=["GET", "POST"])
def edit_trek(trek_id):
    
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "admin":
        flash("Access denied. You do not have permission to edit this trek.")
        return redirect(url_for("view_trek_list"))
    trek = Trek.query.get_or_404(trek_id)

    if request.method == "POST":
            trek.trek_name = request.form.get("trek_name")
            trek.location = request.form.get("location")
            trek.difficulty = request.form.get("difficulty")
            trek.duration = request.form.get("duration")
            trek.available_slots = request.form.get("available_slots")
            trek.assigned_staff_id = request.form.get("assigned_staff_id")
            trek.status = request.form.get("status")
            trek.start_date = datetime.strptime(request.form.get("start_date"), "%Y-%m-%d").date()
            trek.end_date = datetime.strptime(request.form.get("end_date"), "%Y-%m-%d").date()
            
            db.session.commit()
            flash("Trek updated successfully!")
            return redirect(url_for("view_trek_list"))

    staff_members = User.query.filter_by(role="staff").all()

    return render_template("admin/edit_trek.html",trek=trek, staff_members=staff_members)

@app.route("/admin/delete_trek/<int:trek_id>", methods=["POST"])
def delete_trek(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "admin":
        flash("Access denied. You do not have permission to delete this trek.")
        return redirect(url_for("view_trek_list"))

    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash("Trek deleted successfully!")
    return redirect(url_for("view_trek_list"))

@app.route("/admin/manage_staff")
def manage_staff():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))

    staff = User.query.filter_by(role="staff", is_approved=False).all()

    return render_template("admin/manage_staff.html", staff=staff)

@app.route("/admin/manage_users")
def manage_users():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))
    
    is_blacklisted = request.args.get("is_blacklisted")
    if is_blacklisted == "true":
        users = User.query.filter_by(is_blacklist=True).all()
    elif is_blacklisted == "false":
        users = User.query.filter_by(is_blacklist=False).all()
    else:
        users = User.query.all()

    return render_template("admin/manage_users.html", users=users)

@app.route("/admin/blacklist_user/<int:user_id>", methods=["POST"])
def blacklist_user(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))

    user = User.query.get_or_404(user_id)
    user.is_blacklist = True
    db.session.commit()
    flash("User has been blacklisted.")
    return redirect(url_for("manage_users"))

@app.route("/admin/unblacklist_user/<int:user_id>", methods=["POST"])
def unblacklist_user(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))

    user = User.query.get_or_404(user_id)
    user.is_blacklist = False
    db.session.commit()
    flash("User has been removed from the blacklist.")
    return redirect(url_for("manage_users"))

@app.route("/admin/delete_user/<int:user_id>", methods=["POST"])
def delete_user(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))

    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash("User has been deleted.")
    return redirect(url_for("manage_users"))

@app.route("/admin/approve_staff/<int:user_id>", methods=["POST"])
def approve_staff(user_id):
    if session.get("role") != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))

    user = User.query.get_or_404(user_id)
    user.is_approved = True
    db.session.commit()
    flash("Staff approved successfully.")
    return redirect(url_for("manage_staff"))

@app.route("/admin/reject_staff/<int:user_id>", methods=["POST"])
def reject_staff(user_id):
    if session.get("role") != "admin":
        flash("Access denied.")
        return redirect(url_for("dashboard"))

    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash("Staff rejected and deleted successfully.")
    return redirect(url_for("pending_staff"))

@app.route("/staff/my_treks")
def my_treks():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "staff":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))
    
    status = request.args.get("status")

    staff_id = session.get("user_id")
    treks = Trek.query.filter_by(assigned_staff_id=staff_id).all()
    if status == "all":
        treks = Trek.query.filter_by(assigned_staff_id=staff_id).all()
    elif status:
        treks = [trek for trek in treks if trek.status == status]

    return render_template("Staff/my_treks.html", treks=treks)

@app.route("/staff/manage_trek/<int:trek_id>")
def manage_trek(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "staff":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)
    bookings = Booking.query.filter_by(trek_id=trek_id).all()
    user_ids = [booking.user_id for booking in bookings]
    users = User.query.filter(User.id.in_(user_ids)).all()
    user_dict = {user.id: user for user in users}
    bookings_with_user_details = []
    for booking in bookings:
        user = user_dict.get(booking.user_id)
        if user:
            bookings_with_user_details.append({
                "booking": booking,
                "user": user
            })
    return render_template("Staff/trek_details.html", trek=trek, bookings=bookings_with_user_details)

@app.route("/staff/update_trek_details/<int:trek_id>", methods=["POST"])
def update_trek_details(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "staff":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    if request.method == "POST":
        trek = Trek.query.get_or_404(trek_id)
        trek.status = request.form.get("status")
        trek.available_slots = request.form.get("available_slots")
        db.session.commit()
        flash("Trek details updated successfully!")
        return redirect(url_for("my_treks"))

@app.route("/staff/start_bookings/<int:trek_id>", methods=["POST"])
def start_bookings(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))

    if session.get("role") != "staff":
        flash("Access denied.")
        return redirect(url_for("login"))

    bookings = Booking.query.filter_by(trek_id=trek_id).all()

    for booking in bookings:
        booking.status = "Started"

    db.session.commit()

    flash("All participants marked as Started.")
    return redirect(url_for("manage_trek", trek_id=trek_id))

@app.route("/staff/complete_bookings/<int:trek_id>", methods=["POST"])
def complete_bookings(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))

    if session.get("role") != "staff":
        flash("Access denied.")
        return redirect(url_for("login"))

    bookings = Booking.query.filter_by(trek_id=trek_id).all()

    for booking in bookings:
        booking.status = "Completed"

    db.session.commit()

    flash("All participants marked as Completed.")
    return redirect(url_for("manage_trek", trek_id=trek_id))

@app.route("/trekker/browse_treks")
def browse_treks():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    search = request.args.get("search")

    if search:
        treks = Trek.query.filter(
            or_(
                Trek.trek_name.ilike(f"%{search}%"),
                Trek.location.ilike(f"%{search}%"),
                Trek.difficulty.ilike(f"%{search}%")
            )
        ).all()
    else:
        treks = Trek.query.all()
    return render_template("trekker/browse_treks.html", treks=treks)

@app.route("/trekker/view_trek_details/<int:trek_id>")
def view_trek_details(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)
    return render_template("trekker/booking_trek_details.html", trek=trek)

@app.route("/trekker/book_trek/<int:trek_id>", methods=["POST"])
def book_trek(trek_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)
    if trek.available_slots <= 0:
        flash("No available slots for this trek.")
        return redirect(url_for("browse_treks"))
    
    if Booking.query.filter_by(trek_id=trek_id, user_id=session["user_id"]).first():
        flash("You have already booked this trek.")
        return redirect(url_for("browse_treks"))

    trek.available_slots -= 1
    new_booking = Booking(
        trek_id=trek.trek_id,
        user_id=session["user_id"],
        booking_date=datetime.now(),
        status="booked"
    )
    db.session.add(new_booking)
    db.session.commit()
    flash("Trek booked successfully!")
    return redirect(url_for("browse_treks"))

@app.route("/trekker/my_bookings")
def my_bookings():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    status = request.args.get("status")
    bookings = Booking.query.filter_by(user_id=session["user_id"]).all()
    if status:
        bookings = [booking for booking in bookings if booking.status == status]

    trek_ids = [booking.trek_id for booking in bookings]
    treks = Trek.query.filter(Trek.trek_id.in_(trek_ids)).all()
    trek_dict = {trek.trek_id: trek for trek in treks}
    bookings_with_trek_details = []
    for booking in bookings:
        trek = trek_dict.get(booking.trek_id)
        if trek:
            bookings_with_trek_details.append({
                "booking": booking,
                "trek": trek
            })
    return render_template("trekker/my_bookings.html", bookings=bookings_with_trek_details)

@app.route("/trekker/view_booking_details/<int:booking_id>")
def view_booking_details(booking_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    booking = Booking.query.get_or_404(booking_id)
    trek = Trek.query.get_or_404(booking.trek_id)
    return render_template("trekker/booked_details.html", booking=booking, trek=trek, today=date.today())

@app.route("/trekker/cancel_booking/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

    booking = Booking.query.filter_by(booking_id=booking_id, user_id=session["user_id"]).first_or_404()
    trek = Trek.query.get_or_404(booking.trek_id)

    if trek.start_date <= date.today():
        flash("Cannot cancel booking for a trek that has already started or completed.")
        return redirect(url_for("my_bookings"))
    
    booking.status = "cancelled"
    trek.available_slots += 1

    db.session.commit()
    flash("Booking cancelled successfully!")
    return redirect(url_for("my_bookings"))

@app.route("/trekker/trekker_history")
def trekker_history():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if session.get("role") != "trekker":
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))
    
    bookings = Booking.query.filter_by(user_id=session["user_id"]).all()
    trek_ids = [booking.trek_id for booking in bookings]
    treks = Trek.query.filter(Trek.trek_id.in_(trek_ids)).all()
    trek_dict = {trek.trek_id: trek for trek in treks}
    bookings_with_trek_details = []
    for booking in bookings:
        trek = trek_dict.get(booking.trek_id)
        if trek:
            bookings_with_trek_details.append({
                "booking": booking,
                "trek": trek
            })
    return render_template("trekker/trekker_history.html", bookings=bookings_with_trek_details)

@app.route("/trekker/profile")
def view_profile():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    
    user = User.query.filter_by(id = session["user_id"]).first()
    return render_template("profile.html", user = user)

@app.route("/trekker/edit_profile", methods=["GET", "POST"])
def edit_profile():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    
    user = User.query.filter_by(id = session["user_id"]).first()

    if request.method == "POST":
        user.username = request.form.get("username")
        user.email = request.form.get("email")
        user.mobile = request.form.get("mobile")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if password:
            if password != confirm_password:
                flash("Passwords do not match. Please try again.")
                return redirect(url_for("edit_profile"))
            user.password = password
        
        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for("view_profile"))

    return render_template("edit_profile.html", user=user)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
