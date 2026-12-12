import os
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, abort
)
from flask_login import (
    LoginManager, login_user, login_required,
    logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func
from pathlib import Path
from datetime import datetime
import pandas as pd
import math

from models import (
    db,
    User,
    CropListing,
    Booking,
    WasteListing,
    WasteRequest
)


# --------------------------------------------------
# FLASK APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "smartfarm-local-development-key"
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///smartfarm.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# --------------------------------------------------
# HTML TEMPLATE
# --------------------------------------------------


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("page.html", page="home")

# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")
        if role not in ("farmer", "buyer", "market_vendor"):
            flash("Please select Farmer, Buyer or Market Vendor.")
            return render_template("page.html", page="login")
        user = User.query.filter_by(
            email=email,
            role=role
        ).first()

        if user and check_password_hash(
            user.password_hash, password
        ):
            login_user(user)
            return redirect(url_for("dashboard"))

        flash("Invalid email, password or account type.")

    return render_template("page.html", page="login")


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not name or not email:
            flash("Please enter your name and email.")

        elif len(password) < 8:
            flash("Password must contain at least 8 characters.")
        elif role not in ("farmer", "buyer", "market_vendor"):
            flash("Select a valid account type.")

        elif User.query.filter_by(
            email=email,
            role=role
        ).first():
            flash(f"An account with this email already exists as {role}.")

        else:
            user = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
                role=role
            )

            db.session.add(user)
            db.session.commit()

            flash("Account created successfully. Please log in.")
            return redirect(url_for("login"))

    return render_template("page.html", page="register")

# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have logged out.")
    return redirect(url_for("home"))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    if request.method == "POST":
        print("WARNING: POST request received at dashboard")
        return redirect(url_for("dashboard"))

    return render_template("page.html", page="dashboard")
# --------------------------------------------------
# ADD CROP
# --------------------------------------------------

@app.route("/add-crop", methods=["GET", "POST"])
@login_required
def add_crop():
    if current_user.role != "farmer":
        abort(403)

    if request.method == "POST":
        crop_name = request.form.get("crop_name", "").strip()
        location = request.form.get("location", "").strip()

        try:
            quantity = float(request.form.get("quantity", ""))
            price = float(request.form.get("price", ""))
        except (ValueError, TypeError):
            flash("Enter valid numbers for quantity and price.")
            return redirect(url_for("add_crop"))

        if not crop_name or not location:
            flash("Crop name and location are required.")

        elif not math.isfinite(quantity) or quantity <= 0:
            flash("Quantity must be a positive number.")

        elif not math.isfinite(price) or price <= 0:
            flash("Price must be a positive number.")

        else:
            listing = CropListing(
                crop_name=crop_name,
                quantity_kg=quantity,
                price_per_kg=price,
                location=location,
                farmer_id=current_user.id
            )

            db.session.add(listing)
            db.session.commit()

            flash("Crop listing added successfully!")
            return redirect(url_for("crop_listings"))

    return render_template("page.html", page="add_crop")


# --------------------------------------------------
# FARMER CROP LISTINGS
# --------------------------------------------------

@app.route("/crops")
@login_required
def crop_listings():
    listings = CropListing.query.order_by(
        CropListing.id.desc()
    ).all()

    return render_template(
        "page.html",
        page="crops",
        listings=listings
    )


# --------------------------------------------------
# GOVERNMENT PRICE INTELLIGENCE
# --------------------------------------------------

@app.route("/price-intelligence")
@login_required
def price_intelligence():

    # Complete Karnataka district list
    districts = [
        "Bagalkote",
        "Ballari",
        "Belagavi",
        "Bengaluru Rural",
        "Bengaluru South",
        "Bengaluru Urban",
        "Bidar",
        "Chamarajanagar",
        "Chikkaballapura",
        "Chikkamagaluru",
        "Chitradurga",
        "Dakshina Kannada",
        "Davanagere",
        "Dharwad",
        "Gadag",
        "Hassan",
        "Haveri",
        "Kalaburagi",
        "Kodagu",
        "Kolar",
        "Koppal",
        "Mandya",
        "Mysuru",
        "Raichur",
        "Shivamogga",
        "Tumakuru",
        "Udupi",
        "Uttara Kannada",
        "Vijayanagara",
        "Vijayapura",
        "Yadgir"
    ]

    # Older names used in some government datasets
    district_aliases = {
        "bagalkot": "Bagalkote",
        "belgaum": "Belagavi",
        "bellary": "Ballari",
        "bangalore rural": "Bengaluru Rural",
        "bangalore urban": "Bengaluru Urban",
        "ramanagara": "Bengaluru South",
        "chikballapur": "Chikkaballapura",
        "chikmagalur": "Chikkamagaluru",
        "dakshin kannada": "Dakshina Kannada",
        "gulbarga": "Kalaburagi",
        "mysore": "Mysuru",
        "shimoga": "Shivamogga",
        "tumkur": "Tumakuru",
        "uttar kannada": "Uttara Kannada",
        "bijapur": "Vijayapura"
    }

    empty_data = {
        "records": [],
        "districts": districts,
        "commodities": [],
        "selected_district": "",
        "selected_crop": "",
        "latest_date": None,
        "data_error": None
    }

    csv_path = (
        Path(__file__).resolve().parent
        / "government_market_prices.csv"
    )

    if not csv_path.exists():
        empty_data["data_error"] = (
            "Government market-price CSV was not found. "
            "Place government_market_prices.csv in the same "
            "folder as app.py."
        )

        return render_template(
            "page.html",
            page="price_intelligence",
            **empty_data
        )

    try:
        df = pd.read_csv(csv_path)

        required_columns = [
            "State",
            "District",
            "Market",
            "Commodity",
            "Variety",
            "Grade",
            "Arrival_Date",
            "Min_x0020_Price",
            "Max_x0020_Price",
            "Modal_x0020_Price"
        ]

        missing_columns = [
            column for column in required_columns
            if column not in df.columns
        ]

        if missing_columns:
            empty_data["data_error"] = (
                "The CSV is missing these required columns: "
                + ", ".join(missing_columns)
            )

            return render_template(
                "page.html",
                page="price_intelligence",
                **empty_data
            )

        # Keep Karnataka records only
        df = df[
            df["State"].astype(str).str.strip().str.casefold()
            == "karnataka"
        ].copy()

        # Convert prices into numeric values
        df["Min_Price"] = pd.to_numeric(
            df["Min_x0020_Price"], errors="coerce"
        )

        df["Max_Price"] = pd.to_numeric(
            df["Max_x0020_Price"], errors="coerce"
        )

        df["Modal_Price"] = pd.to_numeric(
            df["Modal_x0020_Price"], errors="coerce"
        )

        df = df.dropna(
            subset=[
                "District",
                "Market",
                "Commodity",
                "Min_Price",
                "Max_Price",
                "Modal_Price"
            ]
        )

        # Standardize old and new district names
        def standardize_district(name):
            name = str(name).strip()
            old_name = name.casefold()

            if old_name in district_aliases:
                return district_aliases[old_name]

            return name

        df["District"] = df["District"].apply(
            standardize_district
        )

        df["Commodity"] = (
            df["Commodity"].astype(str).str.strip()
        )

        # Keep only the 31 recognized Karnataka districts
        df = df[df["District"].isin(districts)].copy()

        # Parse arrival dates
        df["_date"] = pd.to_datetime(
            df["Arrival_Date"],
            dayfirst=True,
            errors="coerce"
        )

        valid_dates = df["_date"].dropna()

        latest_date = (
            valid_dates.max().strftime("%d/%m/%Y")
            if not valid_dates.empty
            else None
        )

        commodities = sorted(
            df["Commodity"].unique().tolist()
        )

        selected_district = request.args.get(
            "district", ""
        ).strip()

        selected_crop = request.args.get(
            "crop", ""
        ).strip()

        filtered = df.copy()

        # District filter
        if selected_district in districts:
            filtered = filtered[
                filtered["District"] == selected_district
            ]
        else:
            selected_district = ""

        # Commodity filter
        if selected_crop in commodities:
            filtered = filtered[
                filtered["Commodity"] == selected_crop
            ]
        else:
            selected_crop = ""

        # Newest records first
        filtered = filtered.sort_values(
            by=["_date", "District", "Commodity"],
            ascending=[False, True, True],
            na_position="last"
        )

        records = []

        for _, row in filtered.iterrows():
            records.append({
                "District": str(row["District"]),
                "Market": str(row["Market"]),
                "Commodity": str(row["Commodity"]),
                "Variety": str(row["Variety"]),
                "Grade": str(row["Grade"]),
                "Arrival_Date": str(row["Arrival_Date"]),
                "Min_Price": float(row["Min_Price"]),
                "Max_Price": float(row["Max_Price"]),
                "Modal_Price": float(row["Modal_Price"])
            })

        return render_template(
            "page.html",
            page="price_intelligence",
            records=records,
            districts=districts,
            commodities=commodities,
            selected_district=selected_district,
            selected_crop=selected_crop,
            latest_date=latest_date,
            data_error=None
        )

    except (OSError, ValueError, pd.errors.ParserError) as error:

        empty_data["data_error"] = (
            "Could not read the government CSV. "
            "Check the file and its format. "
            + str(error)
        )

        app.logger.exception(
            "Unable to load government market-price CSV"
        )

        return render_template(
            "page.html",
            page="price_intelligence",
            **empty_data
        )

# --------------------------------------------------
# BOOK A CROP
# --------------------------------------------------

@app.route("/book/<int:crop_id>", methods=["GET", "POST"])
@login_required
def book_crop(crop_id):
    if current_user.role != "buyer":
        flash("Only buyers can request crop bookings.")
        return redirect(url_for("dashboard"))

    crop = db.session.get(CropListing, crop_id)

    if crop is None:
        abort(404)

    if crop.farmer_id == current_user.id:
        flash("You cannot book your own crop listing.")
        return redirect(url_for("crop_listings"))

    accepted_quantity = db.session.query(
        func.coalesce(func.sum(Booking.quantity_kg), 0)
    ).filter_by(
        crop_listing_id=crop.id,
        status="Accepted"
    ).scalar()

    available = max(
        0,
        crop.quantity_kg - accepted_quantity
    )

    if request.method == "POST":
        try:
            quantity = float(
                request.form.get("quantity", "")
            )
        except (ValueError, TypeError):
            flash("Enter a valid quantity.")
            return redirect(
                url_for("book_crop", crop_id=crop.id)
            )

        if not math.isfinite(quantity) or quantity <= 0:
            flash("Quantity must be a positive number.")

        elif quantity > available:
            flash(
                f"Only {available:g} kg is currently available."
            )

        else:
            booking = Booking(
                crop_listing_id=crop.id,
                buyer_id=current_user.id,
                quantity_kg=quantity,
                status="Pending"
            )

            db.session.add(booking)
            db.session.commit()

            flash(
                "Booking request submitted. "
                "Waiting for farmer approval."
            )

            return redirect(url_for("my_bookings"))

    return render_template(
        "page.html",
        page="book_crop",
        crop=crop,
        available=available
    )


# --------------------------------------------------
# BUYER BOOKINGS
# --------------------------------------------------


@app.route("/my-bookings")
@login_required
def my_bookings():
    if current_user.role != "buyer":
        abort(403)

    print("BUYER ID:", current_user.id)
    print("BUYER EMAIL:", current_user.email)

    all_bookings = Booking.query.all()
    print("TOTAL BOOKINGS:", len(all_bookings))

    bookings = Booking.query.filter_by(
        buyer_id=current_user.id
    ).order_by(
        Booking.id.desc()
    ).all()

    print("BUYER BOOKINGS:", len(bookings))

    return render_template(
        "page.html",
        page="my_bookings",
        bookings=bookings
    )

    return render_template(
        "page.html",
        page="my_bookings",
        bookings=bookings
    )


# --------------------------------------------------
# FARMER BOOKING REQUESTS
# --------------------------------------------------

@app.route("/farmer-bookings")
@login_required
def farmer_bookings():
    if current_user.role != "farmer":
        abort(403)

    print("FARMER ID:", current_user.id)
    print("FARMER EMAIL:", current_user.email)

    print("TOTAL CROPS:", CropListing.query.count())
    print("TOTAL BOOKINGS:", Booking.query.count())

    bookings = (
        Booking.query
        .join(CropListing, Booking.crop_listing_id == CropListing.id)
        .filter(CropListing.farmer_id == current_user.id)
        .order_by(Booking.id.desc())
        .all()
    )

    print("FARMER BOOKINGS:", len(bookings))

    return render_template(
        "page.html",
        page="farmer_bookings",
        bookings=bookings
    )

# --------------------------------------------------
# ACCEPT OR REJECT A BOOKING
# --------------------------------------------------

@app.route(
    "/booking/<int:booking_id>/update",
    methods=["POST"]
)
@login_required
def update_booking(booking_id):
    if current_user.role != "farmer":
        abort(403)

    booking = db.session.get(Booking, booking_id)

    if booking is None:
        abort(404)

    # Only the farmer who owns the crop can manage the booking.
    if booking.crop.farmer_id != current_user.id:
        abort(403)

    if booking.status != "Pending":
        flash("This booking has already been processed.")
        return redirect(url_for("farmer_bookings"))

    decision = request.form.get("decision")

    if decision not in ("Accepted", "Rejected"):
        abort(400)

    if decision == "Accepted":
        accepted_quantity = db.session.query(
            func.coalesce(func.sum(Booking.quantity_kg), 0)
        ).filter(
            Booking.crop_listing_id == booking.crop_listing_id,
            Booking.status == "Accepted"
        ).scalar()

        available = (
            booking.crop.quantity_kg - accepted_quantity
        )

        if booking.quantity_kg > available:
            flash(
                f"Cannot accept: only {available:g} kg remains "
                "available. Please reject this request or "
                "review the listing."
            )

            return redirect(url_for("farmer_bookings"))

    booking.status = decision
    db.session.commit()

    flash(f"Booking {decision.lower()} successfully.")

    return redirect(url_for("farmer_bookings"))


# --------------------------------------------------
# MARKET WASTE MANAGEMENT
# --------------------------------------------------

# ADD MARKET WASTE
@app.route("/add-market-waste", methods=["GET", "POST"])
@login_required
def add_market_waste():
    if current_user.role != "market_vendor":
        abort(403)

    if request.method == "POST":
        waste_type = request.form.get("waste_type", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()

        try:
            quantity = float(request.form.get("quantity", ""))
        except (ValueError, TypeError):
            flash("Enter a valid waste quantity.")
            return redirect(url_for("add_market_waste"))

        if not waste_type or not location:
            flash("Waste type and location are required.")

        elif not math.isfinite(quantity) or quantity <= 0:
            flash("Quantity must be greater than zero.")

        else:
            listing = WasteListing(
                waste_type=waste_type,
                description=description,
                quantity_kg=quantity,
                location=location,
                vendor_id=current_user.id,
                status="Available"
            )

            db.session.add(listing)
            db.session.commit()

            flash("Organic market waste listed successfully!")
            return redirect(url_for("manage_waste_listings"))

    return render_template("page.html", page="add_market_waste")


# MANAGE VENDOR WASTE LISTINGS
@app.route("/manage-waste-listings")
@login_required
def manage_waste_listings():
    if current_user.role != "market_vendor":
        abort(403)

    listings = WasteListing.query.filter_by(
        vendor_id=current_user.id
    ).order_by(WasteListing.id.desc()).all()

    return render_template(
        "page.html",
        page="manage_waste_listings",
        waste_listings=listings
    )


# VIEW FARMER WASTE REQUESTS
@app.route("/waste-requests")
@login_required
def waste_requests():
    if current_user.role != "market_vendor":
        abort(403)

    requests_list = (
        WasteRequest.query
        .join(WasteListing)
        .filter(WasteListing.vendor_id == current_user.id)
        .order_by(WasteRequest.id.desc())
        .all()
    )

    return render_template(
        "page.html",
        page="waste_requests",
        waste_requests=requests_list
    )


# ACCEPT OR REJECT WASTE REQUESTS
@app.route(
    "/waste-request/<int:request_id>/update",
    methods=["POST"]
)
@login_required
def update_waste_request(request_id):
    if current_user.role != "market_vendor":
        abort(403)

    waste_request = db.session.get(WasteRequest, request_id)

    if waste_request is None:
        abort(404)

    if waste_request.waste_listing.vendor_id != current_user.id:
        abort(403)

    if waste_request.status != "Pending":
        flash("This waste request has already been processed.")
        return redirect(url_for("waste_requests"))

    decision = request.form.get("decision")

    if decision not in ("Accepted", "Rejected"):
        abort(400)

    waste_request.status = decision

    if decision == "Accepted":
        waste_request.waste_listing.status = "Requested"

    db.session.commit()

    flash(f"Waste request {decision.lower()} successfully.")

    return redirect(url_for("waste_requests"))


# FARMER REQUESTS ORGANIC WASTE
@app.route("/request-waste/<int:waste_id>", methods=["POST"])
@login_required
def request_market_waste(waste_id):
    if current_user.role != "farmer":
        abort(403)

    listing = db.session.get(WasteListing, waste_id)

    if listing is None:
        abort(404)

    if listing.status != "Available":
        flash("This waste listing is no longer available.")
        return redirect(url_for("crop_listings"))

    try:
        quantity = float(request.form.get("quantity", ""))
    except (ValueError, TypeError):
        flash("Enter a valid quantity.")
        return redirect(url_for("crop_listings"))

    if not math.isfinite(quantity) or quantity <= 0:
        flash("Quantity must be greater than zero.")
        return redirect(url_for("crop_listings"))

    if quantity > listing.quantity_kg:
        flash("Requested quantity exceeds available waste.")
        return redirect(url_for("crop_listings"))

    existing = WasteRequest.query.filter_by(
        waste_listing_id=listing.id,
        farmer_id=current_user.id,
        status="Pending"
    ).first()

    if existing:
        flash("You already have a pending request for this listing.")
        return redirect(url_for("crop_listings"))

    new_request = WasteRequest(
        waste_listing_id=listing.id,
        farmer_id=current_user.id,
        quantity_kg=quantity,
        status="Pending"
    )

    db.session.add(new_request)
    db.session.commit()

    flash("Organic waste request sent successfully!")
    return redirect(url_for("crop_listings"))

# FARMER: BROWSE AVAILABLE MARKET WASTE
@app.route("/available-market-waste")
@login_required
def available_market_waste():
    if current_user.role != "farmer":
        abort(403)

    waste_listings = WasteListing.query.filter_by(
        status="Available"
    ).order_by(WasteListing.id.desc()).all()

    return render_template(
        "page.html",
        page="available_market_waste",
        waste_listings=waste_listings
    )

# FARMER VIEW WASTE REQUEST STATUS
@app.route("/my-waste-requests")
@login_required
def farmer_waste_requests():

    if current_user.role != "farmer":
        abort(403)

    requests_list = (
        WasteRequest.query
        .filter_by(farmer_id=current_user.id)
        .order_by(WasteRequest.id.desc())
        .all()
    )

    return render_template(
        "page.html",
        page="farmer_waste_requests",
        waste_requests=requests_list
    )

# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

with app.app_context():
    db.create_all()
    print("Database ready:", list(db.metadata.tables.keys()))


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=False)
