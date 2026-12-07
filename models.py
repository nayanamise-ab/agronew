
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.UniqueConstraint(
            "email", "role",
            name="unique_email_role"
        ),
    )

    def __repr__(self):
        return f"<User {self.name}>"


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
