
import os
import re
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from supabase import create_client

# Load environment variables from backend/.env or backend/en/.env
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "en" / ".env")

# Supabase credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Supabase credentials are missing! Set SUPABASE_URL and SUPABASE_KEY in .env.")

# Connect to Supabase
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Initialize Flask
app = Flask(__name__)

# Configure CORS
raw_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000,http://127.0.0.1:5500,http://localhost:5500,https://my-portfolio-api-kpq5.onrender.com"
)
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

CORS(app, resources={
    r"/api/*": {"origins": allowed_origins}
})


# Home API
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Portfolio Backend is Running!"
    })


# Health check
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy"
    })


# Contact form API
@app.route("/api/contact", methods=["POST"])
def contact():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request data"
        }), 400

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    subject = str(data.get("subject", "")).strip()
    message = str(data.get("message", "")).strip()

    # Validate fields
    if not all([name, email, subject, message]):
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    if len(name) > 100 or len(email) > 254:
        return jsonify({
            "success": False,
            "message": "Name or email is too long"
        }), 400

    if len(subject) > 200 or len(message) > 5000:
        return jsonify({
            "success": False,
            "message": "Subject or message is too long"
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({
            "success": False,
            "message": "Invalid email address"
        }), 400

    # Prepare database record
    record = {
        "name": name,
        "email": email,
        "subject": subject,
        "message": message
    }

    try:
        # Insert into Supabase
        result = (
            supabase
            .table("contact_messages")
            .insert(record)
            .execute()
        )

        return jsonify({
            "success": True,
            "message": "Your message was received successfully!"
        }), 201

    except Exception:
        app.logger.exception("Contact submission failed")

        return jsonify({
            "success": False,
            "message": "Unable to save your message. Please try again."
        }), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
