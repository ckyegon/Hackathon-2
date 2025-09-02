"""
Payment Integration Module for AI Study Buddy
Handles IntaSend payment processing and subscription management
"""

import requests
import json
import hashlib
import hmac
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import mysql.connector
from mysql.connector import Error
import os

class IntaSendPayment:
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize IntaSend payment processor
        
        Args:
            db_config: Database configuration dictionary
        """
        self.db_config = db_config
        self.api_key = os.getenv('INTASEND_API_KEY', 'your-intasend-api-key')
        self.public_key = os.getenv('INTASEND_PUBLIC_KEY', 'your-intasend-public-key')
        self.webhook_secret = os.getenv('INTASEND_WEBHOOK_SECRET', 'your-webhook-secret')
        
        # IntaSend API endpoints
        self.base_url = "https://sandbox.intasend.com"  # Use production URL for live
        self.endpoints = {
            'collections': '/api/v1/collections/',
            'payouts': '/api/v1/payouts/',
            'wallet': '/api/v1/wallet/',
            'transactions': '/api/v1/transactions/'
        }
        
        # Subscription pricing (in KES)
        self.subscription_plans = {
            'premium': {
                'name': 'Premium Plan',
                'price': 500,  # 500 KES
                'currency': 'KES',
                'duration_days': 30,
                'features': [
                    'Unlimited flashcard generation',
                    'Advanced AI models',
                    'Export to PDF',
                    'Priority support'
                ]
            },
            'pro': {
                'name': 'Pro Plan',
                'price': 1500,  # 1500 KES
                'currency': 'KES',
                'duration_days': 30,
                'features': [
                    'Everything in Premium',
                    'Custom AI models',
                    'Team collaboration',
                    'API access',
                    'Advanced analytics'
                ]
            }
        }
    
    def get_db_connection(self):
        """Get database connection"""
        try:
            connection = mysql.connector.connect(**self.db_config)
            return connection
        except Error as e:
            print(f"Database connection error: {e}")
            return None
    
    def generate_signature(self, payload: str, secret: str) -> str:
        """Generate HMAC signature for webhook verification"""
        return hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def create_payment_request(self, user_id: int, subscription_tier: str, 
                             payment_method: str = 'mpesa') -> Dict[str, Any]:
        """
        Create a payment request with IntaSend
        
        Args:
            user_id: User ID
            subscription_tier: 'premium' or 'pro'
            payment_method: Payment method ('mpesa', 'card', etc.)
        
        Returns:
            Dict with payment request details
        """
        if subscription_tier not in self.subscription_plans:
            return {'success': False, 'message': 'Invalid subscription tier'}
        
        plan = self.subscription_plans[subscription_tier]
        
        # Generate unique transaction ID
        transaction_id = f"SB_{user_id}_{int(time.time())}"
        
        # Prepare payment data
        payment_data = {
            'public_key': self.public_key,
            'amount': plan['price'],
            'currency': plan['currency'],
            'ref': transaction_id,
            'email': '',  # Will be filled from user data
            'first_name': '',
            'last_name': '',
            'phone_number': '',  # Required for M-Pesa
            'host': 'https://your-domain.com',  # Your domain
            'redirect_url': f'https://your-domain.com/payment/callback?ref={transaction_id}',
            'api_ref': transaction_id
        }
        
        # Get user details
        user_data = self.get_user_data(user_id)
        if not user_data:
            return {'success': False, 'message': 'User not found'}
        
        payment_data.update({
            'email': user_data['email'],
            'first_name': user_data.get('first_name', ''),
            'last_name': user_data.get('last_name', ''),
            'phone_number': user_data.get('phone_number', '')
        })
        
        try:
            # Make API request to IntaSend
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            response = requests.post(
                f"{self.base_url}{self.endpoints['collections']}",
                headers=headers,
                json=payment_data,
                timeout=30
            )
            
            response_data = response.json()
            
            if response.status_code == 200 and response_data.get('success'):
                # Store payment record in database
                self.store_payment_record(
                    user_id=user_id,
                    transaction_id=transaction_id,
                    amount=plan['price'],
                    currency=plan['currency'],
                    subscription_tier=subscription_tier,
                    status='pending',
                    intasend_reference=response_data.get('invoice', {}).get('id'),
                    payment_data=response_data
                )
                
                return {
                    'success': True,
                    'message': 'Payment request created successfully',
                    'transaction_id': transaction_id,
                    'payment_url': response_data.get('invoice', {}).get('url'),
                    'amount': plan['price'],
                    'currency': plan['currency']
                }
            else:
                return {
                    'success': False,
                    'message': response_data.get('message', 'Payment request failed')
                }
                
        except requests.exceptions.RequestException as e:
            return {'success': False, 'message': f'Payment request failed: {str(e)}'}
    
    def get_user_data(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user data from database"""
        connection = self.get_db_connection()
        if not connection:
            return None
        
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, email, first_name, last_name, phone_number FROM users WHERE id = %s",
                (user_id,)
            )
            return cursor.fetchone()
        except Error as e:
            print(f"Error getting user data: {e}")
            return None
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def store_payment_record(self, user_id: int, transaction_id: str, amount: float,
                           currency: str, subscription_tier: str, status: str,
                           intasend_reference: str = None, payment_data: Dict = None) -> bool:
        """Store payment record in database"""
        connection = self.get_db_connection()
        if not connection:
            return False
        
        try:
            cursor = connection.cursor()
            cursor.execute(
                """INSERT INTO payments (user_id, transaction_id, amount, currency, 
                                        subscription_tier, status, intasend_reference, payment_data)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (user_id, transaction_id, amount, currency, subscription_tier, 
                 status, intasend_reference, json.dumps(payment_data) if payment_data else None)
            )
            connection.commit()
            return True
        except Error as e:
            print(f"Error storing payment record: {e}")
            return False
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def verify_payment(self, transaction_id: str) -> Dict[str, Any]:
        """
        Verify payment status with IntaSend
        
        Returns:
            Dict with payment verification details
        """
        try:
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f"{self.base_url}{self.endpoints['transactions']}{transaction_id}/",
                headers=headers,
                timeout=30
            )
            
            response_data = response.json()
            
            if response.status_code == 200:
                return {
                    'success': True,
                    'status': response_data.get('state', 'unknown'),
                    'amount': response_data.get('amount'),
                    'currency': response_data.get('currency'),
                    'payment_data': response_data
                }
            else:
                return {
                    'success': False,
                    'message': 'Failed to verify payment'
                }
                
        except requests.exceptions.RequestException as e:
            return {'success': False, 'message': f'Payment verification failed: {str(e)}'}
    
    def process_payment_webhook(self, payload: str, signature: str) -> Dict[str, Any]:
        """
        Process payment webhook from IntaSend
        
        Args:
            payload: Raw webhook payload
            signature: Webhook signature for verification
        
        Returns:
            Dict with processing result
        """
        # Verify webhook signature
        expected_signature = self.generate_signature(payload, self.webhook_secret)
        if not hmac.compare_digest(signature, expected_signature):
            return {'success': False, 'message': 'Invalid webhook signature'}
        
        try:
            webhook_data = json.loads(payload)
            transaction_id = webhook_data.get('ref')
            status = webhook_data.get('state')
            
            if not transaction_id:
                return {'success': False, 'message': 'No transaction ID in webhook'}
            
            # Update payment status in database
            connection = self.get_db_connection()
            if not connection:
                return {'success': False, 'message': 'Database connection error'}
            
            try:
                cursor = connection.cursor()
                
                # Update payment status
                cursor.execute(
                    "UPDATE payments SET status = %s, payment_data = %s WHERE transaction_id = %s",
                    (status, payload, transaction_id)
                )
                
                if cursor.rowcount > 0 and status == 'COMPLETE':
                    # Get payment details
                    cursor.execute(
                        "SELECT user_id, subscription_tier FROM payments WHERE transaction_id = %s",
                        (transaction_id,)
                    )
                    payment = cursor.fetchone()
                    
                    if payment:
                        user_id, subscription_tier = payment
                        
                        # Update user subscription
                        expires_at = datetime.now() + timedelta(
                            days=self.subscription_plans[subscription_tier]['duration_days']
                        )
                        
                        cursor.execute(
                            """UPDATE users SET subscription_tier = %s, subscription_expires = %s 
                               WHERE id = %s""",
                            (subscription_tier, expires_at, user_id)
                        )
                
                connection.commit()
                
                return {'success': True, 'message': 'Webhook processed successfully'}
                
            except Error as e:
                return {'success': False, 'message': f'Database error: {str(e)}'}
            finally:
                if connection.is_connected():
                    cursor.close()
                    connection.close()
                    
        except json.JSONDecodeError:
            return {'success': False, 'message': 'Invalid JSON payload'}
    
    def get_subscription_plans(self) -> Dict[str, Any]:
        """Get available subscription plans"""
        return {
            'success': True,
            'plans': self.subscription_plans
        }
    
    def get_user_subscription(self, user_id: int) -> Dict[str, Any]:
        """Get user's current subscription status"""
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """SELECT subscription_tier, subscription_expires, created_at
                   FROM users WHERE id = %s""",
                (user_id,)
            )
            
            user = cursor.fetchone()
            if not user:
                return {'success': False, 'message': 'User not found'}
            
            is_active = False
            if user['subscription_tier'] != 'free':
                if user['subscription_expires'] and user['subscription_expires'] > datetime.now():
                    is_active = True
            
            return {
                'success': True,
                'subscription': {
                    'tier': user['subscription_tier'],
                    'expires_at': user['subscription_expires'],
                    'is_active': is_active,
                    'created_at': user['created_at']
                }
            }
            
        except Error as e:
            return {'success': False, 'message': f'Database error: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def cancel_subscription(self, user_id: int) -> Dict[str, Any]:
        """Cancel user subscription"""
        connection = self.get_db_connection()
        if not connection:
            return {'success': False, 'message': 'Database connection error'}
        
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE users SET subscription_tier = 'free', subscription_expires = NULL WHERE id = %s",
                (user_id,)
            )
            
            if cursor.rowcount > 0:
                connection.commit()
                return {'success': True, 'message': 'Subscription cancelled successfully'}
            else:
                return {'success': False, 'message': 'User not found'}
                
        except Error as e:
            return {'success': False, 'message': f'Database error: {str(e)}'}
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

# Example usage
if __name__ == "__main__":
    # Test the payment system
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': 'your_password',
        'database': 'study_buddy'
    }
    
    payment = IntaSendPayment(db_config)
    
    # Test getting subscription plans
    plans = payment.get_subscription_plans()
    print("Subscription plans:", plans)

