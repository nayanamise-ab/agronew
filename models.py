
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


# ==========================================
# USER MODEL
# ==========================================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.UniqueConstraint(
            "email",
            "role",
            name="unique_email_role"
        ),
    )

    def __repr__(self):
        return f"<User {self.name}>"


# ==========================================
# CROP LISTING MODEL
# ==========================================

class CropListing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    crop_name = db.Column(db.String(100), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    price_per_kg = db.Column(db.Float, nullable=False)
    location = db.Column(db.String(150), nullable=False)

    farmer_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    farmer = db.relationship(
        "User",
        backref="crop_listings"
    )


# ==========================================
# CROP BOOKING MODEL
# ==========================================

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    crop_listing_id = db.Column(
        db.Integer,
        db.ForeignKey("crop_listing.id"),
        nullable=False
    )

    buyer_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    quantity_kg = db.Column(db.Float, nullable=False)

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Pending"
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    crop = db.relationship(
        "CropListing",
        backref="bookings"
    )

    buyer = db.relationship(
        "User",
        foreign_keys=[buyer_id],
        backref="buyer_bookings"
    )


# ==========================================
# MARKET WASTE LISTING MODEL
# ==========================================

class WasteListing(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    waste_type = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    quantity_kg = db.Column(
        db.Float,
        nullable=False
    )

    location = db.Column(
        db.String(150),
        nullable=False
    )

    vendor_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Available"
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    vendor = db.relationship(
        "User",
        backref="market_waste_listings"
    )


# ==========================================
# FARMER WASTE REQUEST MODEL
# ==========================================

class WasteRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    waste_listing_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_listing.id"),
        nullable=False
    )

    farmer_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    quantity_kg = db.Column(
        db.Float,
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Pending"
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    compost_status = db.Column(
        db.String(30),
        nullable=False,
        default="Not Started"
    )

    compost_quantity_kg = db.Column(
        db.Float,
        nullable=True
    )

    compost_notes = db.Column(
        db.Text,
        nullable=True
    )

    waste_listing = db.relationship(
        "WasteListing",
        backref="requests"
    )

    farmer = db.relationship(
        "User",
        foreign_keys=[farmer_id],
        backref="waste_requests"
    )
