from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from bson import ObjectId

app = Flask(__name__)
app.secret_key = 'sksecret'  # Change this to a random secret key
CORS(app)

# MongoDB connection - replace with your actual password
MONGODB_URI = "mongodb+srv://skaction:skvision@action.f653rka.mongodb.net/?retryWrites=true&w=majority"

try:
    client = MongoClient(MONGODB_URI)
    db = client['biomotion_db']
    users_collection = db['users']
    print("✅ MongoDB connected successfully!")
except Exception as e:
    print(f"❌ MongoDB connection failed: {e}")
    client = None
    db = None
    users_collection = None

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    # Check if user is logged in
    if 'user_id' not in session:
        return render_template('index.html')  # Redirect to home if not logged in
    return render_template('dashboard.html')

@app.route('/gait')
def gait():
    if 'user_id' not in session:
        return render_template('index.html')
    return render_template('gait.html')

@app.route('/fitness')
def fitness():
    if 'user_id' not in session:
        return render_template('index.html')
    return render_template('fitness.html')

@app.route('/movement')
def movement():
    if 'user_id' not in session:
        return render_template('index.html')
    return render_template('movement.html')

@app.route('/violence')
def violence():
    if 'user_id' not in session:
        return render_template('index.html')
    return render_template('violence.html')

@app.route('/api/signup', methods=['POST'])
def signup():
    if not client:
        return jsonify({'error': 'Database connection failed'}), 500
        
    try:
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'All fields are required'}), 400
        
        username = data['username'].strip()
        email = data['email'].strip().lower()
        password = data['password']
        
        # Check if username already exists
        if users_collection.find_one({'username': username}):
            return jsonify({'error': 'Username already exists'}), 400
        
        # Check if email already exists
        if users_collection.find_one({'email': email}):
            return jsonify({'error': 'Email already registered'}), 400
        
        # Hash password
        hashed_password = generate_password_hash(password)
        
        # Create user document
        user_data = {
            'username': username,
            'email': email,
            'password': hashed_password,
            'created_at': datetime.utcnow(),
            'reports': []  # Initialize empty reports array
        }
        
        # Insert user into database
        result = users_collection.insert_one(user_data)
        
        # Store user ID in session
        session['user_id'] = str(result.inserted_id)
        session['username'] = username
        session['email'] = email
        
        return jsonify({
            'message': 'User created successfully',
            'user': {
                'id': str(result.inserted_id),
                'username': username,
                'email': email
            }
        }), 201
        
    except Exception as e:
        print("Signup error:", e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/login', methods=['POST'])
def login():
    if not client:
        return jsonify({'error': 'Database connection failed'}), 500
        
    try:
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password are required'}), 400
        
        username = data['username'].strip()
        password = data['password']
        
        # Find user by username
        user = users_collection.find_one({'username': username})
        
        if user and check_password_hash(user['password'], password):
            # Store user ID in session
            session['user_id'] = str(user['_id'])
            session['username'] = user['username']
            session['email'] = user['email']
            
            return jsonify({
                'message': 'Login successful',
                'user': {
                    'id': str(user['_id']),
                    'username': user['username'],
                    'email': user['email']
                }
            })
        else:
            return jsonify({'error': 'Invalid username or password'}), 401
            
    except Exception as e:
        print("Login error:", e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logout successful'})

@app.route('/api/current_user')
def get_current_user():
    if 'user_id' in session:
        return jsonify({
            'user': {
                'id': session['user_id'],
                'username': session['username'],
                'email': session['email']
            }
        })
    else:
        return jsonify({'user': None})

# API endpoint to save report data for a user
@app.route('/api/save_report', methods=['POST'])
def save_report():
    if 'user_id' not in session:
        return jsonify({'error': 'User not authenticated'}), 401
        
    try:
        data = request.get_json()
        report_type = data.get('type')
        content = data.get('content')
        uploaded_at = data.get('uploaded_at')
        
        if not report_type or not content or not uploaded_at:
            return jsonify({'error': 'Missing required fields'}), 400

        # Prepare report object with only the required fields
        report_obj = {
            'type': report_type,
            'content': content,
            'uploaded_at': uploaded_at,
            'created_at': datetime.utcnow()
        }

        # Add report to user's document (array 'reports')
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$push': {'reports': report_obj}}
        )

        return jsonify({'message': 'Report saved successfully'}), 200
        
    except Exception as e:
        print('Save report error:', e)
        return jsonify({'error': 'Internal server error'}), 500
    

@app.route('/api/user_reports')
def get_user_reports():
    if not client:
        return jsonify({'error': 'Database connection failed'}), 500
        
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        user = users_collection.find_one({'_id': ObjectId(user_id)})
        if not user:
            return jsonify({'error': 'User not found'}), 404

        reports = user.get('reports', [])
        return jsonify({'reports': reports}), 200
        
    except Exception as e:
        print('Get reports error:', e)
        return jsonify({'error': 'Internal server error'}), 500
    
@app.route('/api/user_data')
def get_user_data():
    if 'user_id' not in session:
        return jsonify({'error': 'User not authenticated'}), 401
        
    try:
        user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
        if not user:
            return jsonify({'error': 'User not found'}), 404

        return jsonify({
            'profile': user.get('profile'),
            'plan': user.get('plan'),
            'demoCount': user.get('demo_count', 3)
        }), 200
    except Exception as e:
        print('Get user data error:', e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/save_profile', methods=['POST'])
def save_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'User not authenticated'}), 401
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        # Update user profile in database
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'profile': data}}
        )

        return jsonify({'message': 'Profile saved successfully'}), 200
    except Exception as e:
        print('Save profile error:', e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/save_plan', methods=['POST'])
def save_plan():
    if 'user_id' not in session:
        return jsonify({'error': 'User not authenticated'}), 401
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        # Update user plan in database
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'plan': data}}
        )

        return jsonify({'message': 'Plan saved successfully'}), 200
    except Exception as e:
        print('Save plan error:', e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/use_demo', methods=['POST'])
def use_demo():
    if 'user_id' not in session:
        return jsonify({'error': 'User not authenticated'}), 401
        
    try:
        user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
        if not user:
            return jsonify({'error': 'User not found'}), 404

        demo_count = user.get('demo_count', 3)
        if demo_count <= 0:
            return jsonify({'error': 'No demo credits remaining'}), 400

        # Decrement demo count
        new_demo_count = demo_count - 1
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'demo_count': new_demo_count}}
        )

        return jsonify({
            'message': 'Demo used successfully',
            'demoCount': new_demo_count
        }), 200
    except Exception as e:
        print('Use demo error:', e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/delete_report', methods=['POST'])
def delete_report():
    if 'user_id' not in session:
        return jsonify({'error': 'User not authenticated'}), 401
        
    try:
        data = request.get_json()
        upload_date_time = data.get('uploadDateTime')
        
        if not upload_date_time:
            return jsonify({'error': 'Upload date/time required'}), 400

        print(f"Deleting report with upload time: {upload_date_time} for user: {session['user_id']}")

        # Delete report by matching upload date/time
        result = users_collection.update_one(
            {
                '_id': ObjectId(session['user_id']),
                'reports.uploaded_at': upload_date_time
            },
            {
                '$pull': {'reports': {'uploaded_at': upload_date_time}}
            }
        )

        if result.modified_count > 0:
            return jsonify({'message': 'Report deleted successfully'}), 200
        else:
            return jsonify({'error': 'Report not found'}), 404

    except Exception as e:
        print('Delete report error:', str(e))
        return jsonify({'error': 'Internal server error'}), 500
    
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)