"""
Authentication Module for AI Study Buddy
Handles user registration, login, session management, and password operations
"""

import hashlib
import secrets
import string
import re
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import mysql.connector
from mysql.connector import Error
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class AuthManager:
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize the authentication manager
        
        Args:
            db_config: Database configuration dictionary
        """
        self.db_config = db_config
        self.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this')
        
    def get_db_connection(self):
        """Get database connection"""
        try:
            connection = mysql.connector.connect(**self.db_config)
            return connection
        except Error as e:
            print(f"Database connection error: {e}")
            return None
    
    def hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    def verify_password(self, password: str, stored_hash: str) -> bool:
        """Verify password against stored hash"""
        try:
            salt, password_hash = stored_hash.split(':')
            return hashlib.sha256((password + salt).encode()).hexdigest() == password_hash
        except ValueError:
            return False
    
    def generate_token(self, length: int = 32) -> str:
        """Generate a random token"""
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    
    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def validate_password(self, password: str) -> Dict[str, Any]:
        """
        Validate password strength
        
        Returns:
            Dict with 'valid' boolean and 'message' string
        """
        if len(password) < 8:
            return {'valid': False, 'message': 'Password must be at least 8 characters long'}
        
        if not re.search(r'[A-Z]', password):
            return {'valid': False, 'message': 'Password must contain at least one uppercase letter'}
        
        if not re.search(r'[a-z]', password):
            return {'valid': False, 'message': 'Password must contain at least one lowercase letter'}
        
        if not re.search(r'\d', password):
            return {'valid': False, 'message': 'Password must contain at least one number'}
        
        return {'valid': True, 'message': 'Password is valid'}
    
    def register_user(self, username: str, email: str, password: str, 
                     first_name: str = None, last_name: str = None) -> Dict[str, Any]:
        """
        Register a new user
        
        Returns:
            Dict with 'success' boolean and 'message' string
        """
        # Validate inputs
        if not username or not email or not password:
            return {'success': False, 'message': 'All fields are required'}
        
        if not self.validate_email(email):
            return {'success': False, 'message': 'Invalid email format'}
        
        password_validation = self.validate_password(password)
        if not password_validation['valid']:
            return {'success': False, 'message': password_validation['message']}
        
        # Check if user already exists
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor()
            
            # Check if username or email already exists
            cursor.execute(
                "SELECT id FROM users WHERE username = %s OR email = %s",
                (username, email)
            )
            if cursor.fetchone():
                return {'success': False, 'message': 'Username or email already exists'}
            
            # Hash password
            password_hash = self.hash_password(password)
            
            # Generate verification token
            verification_token = self.generate_token()
            
            # Insert new user
            cursor.execute(
                """INSERT INTO users (username, email, password_hash, first_name, last_name, verification_token)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (username, email, password_hash, first_name, last_name, verification_token)
            )
            
            user_id = cursor.lastrowid
            connection.commit()
            
            # Send verification email (optional)
            # self.send_verification_email(email, verification_token)
            
            return {
                'success': True, 
                'message': 'User registered successfully',
                'user_id': user_id,
                'verification_token': verification_token
            }
            
        except Error as e:
            return {'success': False, 'message': f'Registration failed: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def login_user(self, username_or_email: str, password: str) -> Dict[str, Any]:
        """
        Login a user
        
        Returns:
            Dict with 'success' boolean, 'message' string, and 'session_token' if successful
        """
        if not username_or_email or not password:
            return {'success': False, 'message': 'Username/email and password are required'}
        
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Find user by username or email
            cursor.execute(
                """SELECT id, username, email, password_hash, is_verified, subscription_tier
                   FROM users WHERE username = %s OR email = %s""",
                (username_or_email, username_or_email)
            )
            
            user = cursor.fetchone()
            if not user:
                return {'success': False, 'message': 'Invalid credentials'}
            
            # Verify password
            if not self.verify_password(password, user['password_hash']):
                return {'success': False, 'message': 'Invalid credentials'}
            
            # Check if user is verified
            if not user['is_verified']:
                return {'success': False, 'message': 'Please verify your email before logging in'}
            
            # Generate session token
            session_token = self.generate_token(64)
            expires_at = datetime.now() + timedelta(days=30)  # 30-day session
            
            # Store session
            cursor.execute(
                """INSERT INTO user_sessions (user_id, session_token, expires_at)
                   VALUES (%s, %s, %s)""",
                (user['id'], session_token, expires_at)
            )
            
            connection.commit()
            
            return {
                'success': True,
                'message': 'Login successful',
                'session_token': session_token,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'subscription_tier': user['subscription_tier']
                }
            }
            
        except Error as e:
            return {'success': False, 'message': f'Login failed: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def verify_session(self, session_token: str) -> Dict[str, Any]:
        """
        Verify user session token
        
        Returns:
            Dict with 'valid' boolean and 'user' data if valid
        """
        if not session_token:
            return {'valid': False, 'message': 'No session token provided'}
        
        connection = self.get_db_connection()
        if not connection:
            return {'valid': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Check session validity
            cursor.execute(
                """SELECT u.id, u.username, u.email, u.subscription_tier, s.expires_at
                   FROM users u
                   JOIN user_sessions s ON u.id = s.user_id
                   WHERE s.session_token = %s AND s.expires_at > NOW()""",
                (session_token,)
            )
            
            result = cursor.fetchone()
            if not result:
                return {'valid': False, 'message': 'Invalid or expired session'}
            
            return {
                'valid': True,
                'user': {
                    'id': result['id'],
                    'username': result['username'],
                    'email': result['email'],
                    'subscription_tier': result['subscription_tier']
                }
            }
            
        except Error as e:
            return {'valid': False, 'message': f'Session verification failed: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def logout_user(self, session_token: str) -> Dict[str, Any]:
        """
        Logout user by invalidating session
        
        Returns:
            Dict with 'success' boolean and 'message' string
        """
        if not session_token:
            return {'success': False, 'message': 'No session token provided'}
        
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor()
            
            # Delete session
            cursor.execute(
                "DELETE FROM user_sessions WHERE session_token = %s",
                (session_token,)
            )
            
            connection.commit()
            
            return {'success': True, 'message': 'Logged out successfully'}
            
        except Error as e:
            return {'success': False, 'message': f'Logout failed: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def verify_email(self, verification_token: str) -> Dict[str, Any]:
        """
        Verify user email with token
        
        Returns:
            Dict with 'success' boolean and 'message' string
        """
        if not verification_token:
            return {'success': False, 'message': 'No verification token provided'}
        
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor()
            
            # Update user verification status
            cursor.execute(
                "UPDATE users SET is_verified = TRUE, verification_token = NULL WHERE verification_token = %s",
                (verification_token,)
            )
            
            if cursor.rowcount == 0:
                return {'success': False, 'message': 'Invalid verification token'}
            
            connection.commit()
            
            return {'success': True, 'message': 'Email verified successfully'}
            
        except Error as e:
            return {'success': False, 'message': f'Email verification failed: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def send_verification_email(self, email: str, verification_token: str) -> bool:
        """
        Send verification email (placeholder implementation)
        
        In a real application, you would integrate with an email service
        like SendGrid, AWS SES, or similar.
        """
        try:
            # This is a placeholder - implement actual email sending
            print(f"Verification email would be sent to {email}")
            print(f"Verification link: http://localhost:5000/verify-email?token={verification_token}")
            return True
        except Exception as e:
            print(f"Email sending failed: {e}")
            return False
    
    def get_user_profile(self, user_id: int) -> Dict[str, Any]:
        """
        Get user profile information
        
        Returns:
            Dict with user profile data
        """
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor(dictionary=True)
            
            cursor.execute(
                """SELECT id, username, email, first_name, last_name, 
                          subscription_tier, subscription_expires, created_at
                   FROM users WHERE id = %s""",
                (user_id,)
            )
            
            user = cursor.fetchone()
            if not user:
                return {'success': False, 'message': 'User not found'}
            
            return {'success': True, 'user': user}
            
        except Error as e:
            return {'success': False, 'message': f'Failed to get user profile: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def update_user_profile(self, user_id: int, **kwargs) -> Dict[str, Any]:
        """
        Update user profile information
        
        Returns:
            Dict with 'success' boolean and 'message' string
        """
        allowed_fields = ['first_name', 'last_name', 'email']
        update_fields = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}
        
        if not update_fields:
            return {'success': False, 'message': 'No valid fields to update'}
        
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor()
            
            # Build dynamic update query
            set_clause = ', '.join([f"{field} = %s" for field in update_fields.keys()])
            values = list(update_fields.values()) + [user_id]
            
            cursor.execute(
                f"UPDATE users SET {set_clause} WHERE id = %s",
                values
            )
            
            if cursor.rowcount == 0:
                return {'success': False, 'message': 'User not found'}
            
            connection.commit()
            
            return {'success': True, 'message': 'Profile updated successfully'}
            
        except Error as e:
            return {'success': False, 'message': f'Profile update failed: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

# Example usage
if __name__ == "__main__":
    # Test the authentication system
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': 'your_password',
        'database': 'study_buddy'
    }
    
    auth = AuthManager(db_config)
    
    # Test user registration
    result = auth.register_user(
        username='testuser',
        email='test@example.com',
        password='TestPassword123',
        first_name='Test',
        last_name='User'
    )
    
    print("Registration result:", result)

