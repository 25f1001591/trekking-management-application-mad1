from flask import Flask, flash, redirect, render_template, request, url_for, session
from database import db
from models import User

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
        role = "trekker" 

        if User.query.filter_by(email=email).first():
            flash("Email already exists. Please use a different email.")
            return redirect(url_for("register_user"))
        
        if password != confirm_password:
            flash("Passwords do not match. Please try again.")
            return redirect(url_for("register_user"))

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

        user = User.query.get(session["user_id"])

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

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
