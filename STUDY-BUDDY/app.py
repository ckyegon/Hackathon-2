from flask import Flask, request, jsonify, render_template, session
import requests
import os
from datetime import datetime
import json
# Try to import AI integration, but make it optional
try:
    from ai_integration import AIQuestionGenerator
    ai_available = True
except ImportError:
    ai_available = False
    print("Warning: AI integration not available. Using fallback question generation.")

# Try to import CORS, but make it optional
try:
    from flask_cors import CORS
    cors_available = True
except ImportError:
    cors_available = False
    print("Warning: flask-cors not available. CORS will be disabled.")

# Import authentication and payment modules
try:
    from auth import AuthManager
    from payment import IntaSendPayment
    auth_available = True
except ImportError:
    auth_available = False
    print("Warning: Authentication and payment modules not available.")

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this')
if cors_available:
    CORS(app)  # Enable CORS for frontend-backend communication

# Configuration
HUGGING_FACE_API_URL = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium"
HUGGING_FACE_API_KEY = os.getenv('HUGGING_FACE_API_KEY', 'your-api-key-here')

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'study_buddy')
}

# Initialize AI Question Generator
if ai_available:
    ai_generator = AIQuestionGenerator(HUGGING_FACE_API_KEY)
else:
    ai_generator = None

# Initialize authentication and payment managers
if auth_available:
    auth_manager = AuthManager(DB_CONFIG)
    payment_manager = IntaSendPayment(DB_CONFIG)
else:
    auth_manager = None
    payment_manager = None

# In-memory storage for demo (replace with MySQL in production)
flashcard_sets = []
next_id = 1

# Usage tracking for free-tier limits (5 generations/day)
generation_tracker = {}

def _is_premium_user(user_id: int) -> bool:
    try:
        if not payment_manager or not auth_manager or not user_id:
            return False
        sub = payment_manager.get_user_subscription(user_id)
        if sub.get('success') and sub.get('subscription', {}).get('is_active'):
            return True
        return False
    except Exception:
        return False

def _can_generate(user_id: int) -> (bool, int):
    """Return (allowed, remaining) for today's quota."""
    DAILY_LIMIT = 5
    if _is_premium_user(user_id):
        return True, -1  # unlimited
    today = datetime.now().strftime('%Y-%m-%d')
    user_key = user_id or 0
    user_entry = generation_tracker.get(user_key, {})
    count = user_entry.get(today, 0)
    remaining = max(0, DAILY_LIMIT - count)
    return remaining > 0, remaining

def _increment_generation(user_id: int):
    today = datetime.now().strftime('%Y-%m-%d')
    user_key = user_id or 0
    if user_key not in generation_tracker:
        generation_tracker[user_key] = {}
    generation_tracker[user_key][today] = generation_tracker[user_key].get(today, 0) + 1

@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')

@app.route('/api/generate-flashcards', methods=['POST'])
def generate_flashcards():
    """Generate flashcards from study notes using AI"""
    try:
        data = request.get_json()
        study_notes = data.get('study_notes', '').strip()
        
        if not study_notes:
            return jsonify({'error': 'Study notes are required'}), 400
        
        # Enforce free-tier limit unless premium
        user_id = session.get('user_id')
        allowed, remaining = _can_generate(user_id)
        if not allowed:
            return jsonify({
                'success': False,
                'error': 'Daily limit reached',
                'code': 'LIMIT_REACHED',
                'remaining': 0
            }), 429

        # Generate flashcards using AI
        if ai_generator:
            flashcards = ai_generator.generate_questions_from_text(study_notes, 5)
        else:
            flashcards = generate_questions_with_ai(study_notes)
        
        _increment_generation(user_id)

        return jsonify({
            'success': True,
            'flashcards': flashcards,
            'message': 'Flashcards generated successfully!'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/save-flashcards', methods=['POST'])
def save_flashcards():
    """Save a set of flashcards"""
    try:
        data = request.get_json()
        title = data.get('title', '').strip()
        cards = data.get('cards', [])
        
        if not title or not cards:
            return jsonify({'error': 'Title and cards are required'}), 400
        
        global next_id
        flashcard_set = {
            'id': next_id,
            'title': title,
            'cards': cards,
            'created_at': datetime.now().isoformat(),
            'card_count': len(cards)
        }
        
        flashcard_sets.append(flashcard_set)
        next_id += 1
        
        return jsonify({
            'success': True,
            'flashcard_set': flashcard_set,
            'message': 'Flashcards saved successfully!'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/get-flashcards', methods=['GET'])
def get_flashcards():
    """Get all saved flashcard sets"""
    try:
        return jsonify({
            'success': True,
            'flashcard_sets': flashcard_sets
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/get-flashcard-set/<int:set_id>', methods=['GET'])
def get_flashcard_set(set_id):
    """Get a specific flashcard set by ID"""
    try:
        flashcard_set = next((fs for fs in flashcard_sets if fs['id'] == set_id), None)
        
        if not flashcard_set:
            return jsonify({'error': 'Flashcard set not found'}), 404
        
        return jsonify({
            'success': True,
            'flashcard_set': flashcard_set
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/delete-flashcard-set/<int:set_id>', methods=['DELETE'])
def delete_flashcard_set(set_id):
    """Delete a flashcard set"""
    try:
        global flashcard_sets
        flashcard_sets = [fs for fs in flashcard_sets if fs['id'] != set_id]
        
        return jsonify({
            'success': True,
            'message': 'Flashcard set deleted successfully!'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Authentication Routes
@app.route('/api/auth/register', methods=['POST'])
def register_user():
    """Register a new user"""
    if not auth_manager:
        return jsonify({'error': 'Authentication not available'}), 500
    
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        
        result = auth_manager.register_user(username, email, password, first_name, last_name)
        
        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login_user():
    """Login user"""
    if not auth_manager:
        return jsonify({'error': 'Authentication not available'}), 500
    
    try:
        data = request.get_json()
        username_or_email = data.get('username_or_email', '').strip()
        password = data.get('password', '').strip()
        
        result = auth_manager.login_user(username_or_email, password)
        
        if result['success']:
            # Store session token in Flask session
            session['session_token'] = result['session_token']
            session['user_id'] = result['user']['id']
            return jsonify(result)
        else:
            return jsonify(result), 401
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/logout', methods=['POST'])
def logout_user():
    """Logout user"""
    if not auth_manager:
        return jsonify({'error': 'Authentication not available'}), 500
    
    try:
        session_token = session.get('session_token')
        if session_token:
            result = auth_manager.logout_user(session_token)
            session.clear()
            return jsonify(result)
        else:
            return jsonify({'success': True, 'message': 'Already logged out'})
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/verify-session', methods=['GET'])
def verify_session():
    """Verify user session"""
    if not auth_manager:
        return jsonify({'error': 'Authentication not available'}), 500
    
    try:
        session_token = session.get('session_token')
        if not session_token:
            return jsonify({'valid': False, 'message': 'No session'}), 401
        
        result = auth_manager.verify_session(session_token)
        
        if result['valid']:
            return jsonify(result)
        else:
            session.clear()
            return jsonify(result), 401
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/verify-email', methods=['POST'])
def verify_email():
    """Verify user email"""
    if not auth_manager:
        return jsonify({'error': 'Authentication not available'}), 500
    
    try:
        data = request.get_json()
        verification_token = data.get('verification_token', '').strip()
        
        result = auth_manager.verify_email(verification_token)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Payment Routes
@app.route('/api/payment/plans', methods=['GET'])
def get_subscription_plans():
    """Get available subscription plans"""
    if not payment_manager:
        return jsonify({'error': 'Payment system not available'}), 500
    
    try:
        result = payment_manager.get_subscription_plans()
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/payment/create-payment', methods=['POST'])
def create_payment():
    """Create a payment request"""
    if not payment_manager:
        return jsonify({'error': 'Payment system not available'}), 500
    
    try:
        # Verify user session
        session_token = session.get('session_token')
        if not session_token or not auth_manager:
            return jsonify({'error': 'Authentication required'}), 401
        
        session_result = auth_manager.verify_session(session_token)
        if not session_result['valid']:
            return jsonify({'error': 'Invalid session'}), 401
        
        user_id = session_result['user']['id']
        
        data = request.get_json()
        subscription_tier = data.get('subscription_tier', '').strip()
        payment_method = data.get('payment_method', 'mpesa')
        
        result = payment_manager.create_payment_request(user_id, subscription_tier, payment_method)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/payment/verify-payment', methods=['POST'])
def verify_payment():
    """Verify payment status"""
    if not payment_manager:
        return jsonify({'error': 'Payment system not available'}), 500
    
    try:
        data = request.get_json()
        transaction_id = data.get('transaction_id', '').strip()
        
        result = payment_manager.verify_payment(transaction_id)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/payment/webhook', methods=['POST'])
def payment_webhook():
    """Handle payment webhook from IntaSend"""
    if not payment_manager:
        return jsonify({'error': 'Payment system not available'}), 500
    
    try:
        payload = request.get_data(as_text=True)
        signature = request.headers.get('X-IntaSend-Signature', '')
        
        result = payment_manager.process_payment_webhook(payload, signature)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/payment/subscription', methods=['GET'])
def get_user_subscription():
    """Get user's subscription status"""
    if not payment_manager or not auth_manager:
        return jsonify({'error': 'Payment system not available'}), 500
    
    try:
        # Verify user session
        session_token = session.get('session_token')
        if not session_token:
            return jsonify({'error': 'Authentication required'}), 401
        
        session_result = auth_manager.verify_session(session_token)
        if not session_result['valid']:
            return jsonify({'error': 'Invalid session'}), 401
        
        user_id = session_result['user']['id']
        result = payment_manager.get_user_subscription(user_id)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/payment/cancel-subscription', methods=['POST'])
def cancel_subscription():
    """Cancel user subscription"""
    if not payment_manager or not auth_manager:
        return jsonify({'error': 'Payment system not available'}), 500
    
    try:
        # Verify user session
        session_token = session.get('session_token')
        if not session_token:
            return jsonify({'error': 'Authentication required'}), 401
        
        session_result = auth_manager.verify_session(session_token)
        if not session_result['valid']:
            return jsonify({'error': 'Invalid session'}), 401
        
        user_id = session_result['user']['id']
        result = payment_manager.cancel_subscription(user_id)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def generate_questions_with_ai(study_notes):
    """
    Generate quiz questions from study notes using AI
    This is a simplified version - in production, you'd use a more sophisticated approach
    """
    
    # For demo purposes, we'll generate questions based on content analysis
    # In a real implementation, you would call the Hugging Face API or another AI service
    
    questions = []
    
    # Simple content analysis to generate relevant questions
    words = study_notes.lower().split()
    key_terms = []
    
    # Extract potential key terms (longer words, capitalized words)
    for word in words:
        if len(word) > 5 and word.isalpha():
            key_terms.append(word)
    
    # Generate sample questions based on content
    sample_questions = [
        {
            "question": f"What is the main topic or concept discussed in these study notes?",
            "answer": f"The main topic appears to be related to the key concepts and information presented in the study material. The notes cover important details about the subject matter."
        },
        {
            "question": f"What are the key terms or important concepts mentioned?",
            "answer": f"Key terms include: {', '.join(key_terms[:5]) if key_terms else 'various important concepts'}. These terms are central to understanding the material."
        },
        {
            "question": f"How would you explain this concept to someone who is new to the topic?",
            "answer": f"This concept can be explained by breaking it down into its fundamental components and relating it to familiar examples or analogies."
        },
        {
            "question": f"What are the practical applications or implications of this information?",
            "answer": f"The practical applications include real-world scenarios where this knowledge can be applied, such as problem-solving, analysis, or decision-making situations."
        },
        {
            "question": f"What are the most important takeaways from this study material?",
            "answer": f"The most important takeaways are the core concepts, key relationships, and practical insights that provide a foundation for further learning and application."
        }
    ]
    
    return sample_questions

def call_hugging_face_api(prompt):
    """
    Call Hugging Face API to generate questions
    This is a placeholder for the actual API integration
    """
    headers = {
        "Authorization": f"Bearer {HUGGING_FACE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "inputs": f"Generate 5 quiz questions based on this study material: {prompt}",
        "parameters": {
            "max_length": 500,
            "temperature": 0.7
        }
    }
    
    try:
        response = requests.post(HUGGING_FACE_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error calling Hugging Face API: {e}")
        return None

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    # Move index.html to templates directory for Flask
    import shutil
    if os.path.exists('index.html') and not os.path.exists('templates/index.html'):
        shutil.copy('index.html', 'templates/index.html')
    
    print("🚀 AI Study Buddy Backend Starting...")
    print("📚 Flashcard Generator with AI Integration")
    print("🔗 Frontend: http://localhost:5000")
    print("🔧 API Endpoints:")
    print("   POST /api/generate-flashcards")
    print("   POST /api/save-flashcards")
    print("   GET  /api/get-flashcards")
    print("   GET  /api/get-flashcard-set/<id>")
    print("   DELETE /api/delete-flashcard-set/<id>")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
