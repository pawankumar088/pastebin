"""
Flask application for Pastebin-Lite.
"""
from flask import Flask, request, jsonify, render_template, abort
from datetime import datetime, timedelta
from database import init_db, get_db, check_db_connectivity
from models import Paste
import os
import secrets

app = Flask(__name__)

# Initialize database on startup
init_db()


def get_current_time() -> datetime:
    """
    Get current time, respecting TEST_MODE for deterministic testing.
    
    Returns:
        Current datetime (either from header or system time)
    """
    if os.getenv('TEST_MODE') == '1':
        # Get test time from request header
        test_now_ms = request.headers.get('x-test-now-ms')
        if test_now_ms:
            try:
                # Convert milliseconds to datetime
                timestamp = int(test_now_ms) / 1000.0
                return datetime.utcfromtimestamp(timestamp)
            except (ValueError, TypeError):
                pass
    # Default to system time
    return datetime.utcnow()


def generate_paste_id() -> str:
    """
    Generate a unique paste ID.
    
    Returns:
        Unique string identifier
    """
    return secrets.token_urlsafe(16)


@app.route('/api/healthz', methods=['GET'])
def health_check():
    """
    Health check endpoint with database connectivity check.
    
    Returns:
        JSON response with ok status
    """
    db_ok = check_db_connectivity()
    return jsonify({"ok": db_ok}), 200 if db_ok else 503


@app.route('/api/pastes', methods=['POST'])
def create_paste():
    """
    Create a new paste.
    
    Request JSON:
        - content (required): string, non-empty
        - ttl_seconds (optional): integer >= 1
        - max_views (optional): integer >= 1
    
    Returns:
        JSON with id and url on success, error on failure
    """
    data = request.get_json()
    
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    
    # Validate content
    content = data.get('content')
    if not content or not isinstance(content, str) or not content.strip():
        return jsonify({"error": "content is required and must be a non-empty string"}), 400
    
    # Validate ttl_seconds
    ttl_seconds = data.get('ttl_seconds')
    if ttl_seconds is not None:
        if not isinstance(ttl_seconds, int) or ttl_seconds < 1:
            return jsonify({"error": "ttl_seconds must be an integer >= 1"}), 400
    
    # Validate max_views
    max_views = data.get('max_views')
    if max_views is not None:
        if not isinstance(max_views, int) or max_views < 1:
            return jsonify({"error": "max_views must be an integer >= 1"}), 400
    
    # Calculate expiry time if TTL provided
    current_time = get_current_time()
    expires_at = None
    if ttl_seconds:
        expires_at = current_time + timedelta(seconds=ttl_seconds)
    
    # Generate paste ID
    paste_id = generate_paste_id()
    
    # Create paste in database
    db = next(get_db())
    try:
        paste = Paste(
            id=paste_id,
            content=content,
            created_at=current_time,
            expires_at=expires_at,
            max_views=max_views,
            view_count=0
        )
        db.add(paste)
        db.commit()
        
        # Generate URL (use request host for base URL)
        base_url = request.host_url.rstrip('/')
        url = f"{base_url}/p/{paste_id}"
        
        return jsonify({
            "id": paste_id,
            "url": url
        }), 201
    except Exception as e:
        db.rollback()
        return jsonify({"error": "Failed to create paste"}), 500
    finally:
        db.close()


@app.route('/api/pastes/<paste_id>', methods=['GET'])
def get_paste_api(paste_id):
    """
    Fetch paste via API.
    
    Args:
        paste_id: Paste identifier
    
    Returns:
        JSON with paste content and metadata on success, 404 on failure
    """
    current_time = get_current_time()
    db = next(get_db())
    
    try:
        # Fetch paste with row-level lock for concurrent-safe updates
        paste = db.query(Paste).filter(Paste.id == paste_id).with_for_update().first()
        
        if not paste:
            return jsonify({"error": "Paste not found"}), 404
        
        # Check availability before serving
        if not paste.is_available(current_time):
            return jsonify({"error": "Paste not found"}), 404
        
        # Increment view count (concurrent-safe due to row lock)
        paste.view_count += 1
        db.commit()
        
        # Check again after increment (in case we just hit the limit)
        if not paste.is_available(current_time):
            return jsonify({"error": "Paste not found"}), 404
        
        # Return paste data
        return jsonify(paste.to_dict(current_time)), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": "Internal server error"}), 500
    finally:
        db.close()


@app.route('/p/<paste_id>', methods=['GET'])
def view_paste_html(paste_id):
    """
    View paste as HTML page.
    
    Args:
        paste_id: Paste identifier
    
    Returns:
        HTML page with paste content, or 404 if unavailable
    """
    current_time = get_current_time()
    db = next(get_db())
    
    try:
        # Fetch paste with row-level lock for concurrent-safe updates
        paste = db.query(Paste).filter(Paste.id == paste_id).with_for_update().first()
        
        if not paste:
            abort(404)
        
        # Check availability
        if not paste.is_available(current_time):
            abort(404)
        
        # Increment view count (concurrent-safe due to row lock)
        paste.view_count += 1
        db.commit()
        
        # Check again after increment (in case we just hit the limit)
        if not paste.is_available(current_time):
            abort(404)
        
        # Render HTML template with escaped content
        return render_template('view_paste.html', paste=paste), 200
    except Exception as e:
        db.rollback()
        abort(404)
    finally:
        db.close()


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors with JSON response for API routes."""
    if request.path.startswith('/api/'):
        return jsonify({"error": "Paste not found"}), 404
    # For HTML routes, return simple 404 page
    return render_template('view_paste.html', error="Paste not found"), 404


if __name__ == '__main__':
    # Get port from environment or default to 5000
    port = int(os.getenv('PORT', 5000))
    # Run in production mode (disable debug for security)
    app.run(host='0.0.0.0', port=port, debug=False)

