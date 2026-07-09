from flask import Flask, flash, redirect, render_template, request, url_for, session
from database import db
from models import User, Trek
from datetime import datetime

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
            new_user = User(username=username, email=email, password=password, role=role, is_blacklist=False, is_approved=False)
            db.session.add(new_user)
            db.session.commit()
            return redirect(url_for("login"))

        new_user = User(username=username, email=email, password=password, role=role, is_blacklist=False, is_approved=True)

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
            if user.role == "admin":
                session["user_id"] = user.id
                session["email"] = user.email
                session["role"] = user.role
                flash("Login successful!")
                return render_template("admin/admin_dashboard.html")
            
            if user.is_blacklist:
                flash("Your account is blacklisted. Please contact support.")
                return redirect(url_for("login"))
            elif not user.is_approved:
                flash("Your account is not approved yet. Please wait for approval.")
                return redirect(url_for("login"))
            elif user.role == "staff":
                session["user_id"] = user.id
                session["email"] = user.email
                session["role"] = user.role
                flash("Login successful!")
                return render_template("Staff/staff_dashboard.html")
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
        return render_template("trekker_dashboard.html")
    elif user.role == "admin":
        return render_template("admin_dashboard.html")
    elif user.role == "trekker_staff":
        return render_template("trekker_staff_dashboard.html")
    else:
        flash("Access denied. You do not have permission to view this page.")
        return redirect(url_for("login"))

@app.route("/admin/trek_list")
def view_trek_list():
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
    return redirect(url_for("pending_staff"))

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

    staff_id = session["user_id"]
    treks = Trek.query.filter_by(assigned_staff_id=staff_id).all()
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
    return render_template("Staff/trek_details.html", trek=trek)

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

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
