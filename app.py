# app.py
from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit
from pymongo import MongoClient
import spacy
from ctparse import ctparse
from datetime import datetime, timedelta
import aiosmtplib
from email.message import EmailMessage
import asyncio
import os

# Initialize Flask and SocketIO
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-goes-here'
socketio = SocketIO(app, cors_allowed_origins="*")

# Database Configuration (MongoDB)
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client.scheduling_app
chats_collection = db.chats
meetings_collection = db.meetings

# NLP Model Initialization
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model 'en_core_web_sm'...")
    from spacy.cli import download
    download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

# --- API Endpoints ---

# Endpoint to fetch chat history
@app.route('/api/chat/history', methods=['GET'])
def get_chat_history():
    # Fetch all messages from the database
    chat_history = list(chats_collection.find({}, {'_id': 0}).sort('timestamp'))
    return jsonify(chat_history), 200

# Endpoint to post a new message (used for preloaded chats or a simple POST)
@app.route('/api/chat/message', methods=['POST'])
def post_message():
    data = request.get_json()
    if not all(key in data for key in ['user_id', 'username', 'message']):
        return jsonify({"error": "Missing required fields"}), 400

    new_message = {
        'user_id': data['user_id'],
        'username': data['username'],
        'message': data['message'],
        'timestamp': datetime.utcnow()
    }
    chats_collection.insert_one(new_message)
    # emit the new message to all connected clients
    socketio.emit('new_message', new_message, namespace='/')
    return jsonify({"status": "success"}), 201

# Endpoint to schedule a meeting based on chat history
@app.route('/api/schedule', methods=['POST'])
def schedule_meeting():
    # This is a placeholder for the NLP and scheduling logic.
    # We will expand on this in the next steps.
    chat_history = list(chats_collection.find().sort('timestamp'))
    
    # NLP logic to extract meeting details will go here
    # Placeholder for a proposed meeting time
    proposed_time = datetime.now() + timedelta(days=1)
    
    # Store and notify participants
    meeting_details = {
        "date": proposed_time.date().isoformat(),
        "time": proposed_time.time().isoformat(),
        "participants": ["user1@example.com", "user2@example.com"], # This will be extracted from chat
        "number_of_participants": 2
    }
    meetings_collection.insert_one(meeting_details)

    # In a real app, you'd extract emails from user details
    # For now, we'll hardcode
    emails = ["user1@example.com", "user2@example.com"]
    asyncio.run(send_meeting_confirmation_emails(emails, meeting_details))

    return jsonify({"status": "Meeting scheduled", "details": meeting_details}), 200

# --- SocketIO Events ---

@socketio.on('connect')
def handle_connect():
    print('Client connected:', request.sid)

@socketio.on('new_message')
def handle_new_message(data):
    # This handles real-time messages from the frontend
    message = {
        'user_id': data.get('user_id'),
        'username': data.get('username'),
        'message': data.get('message'),
        'timestamp': datetime.utcnow()
    }
    chats_collection.insert_one(message)
    emit('new_message', message, broadcast=True)

# --- Email Functionality ---

async def send_meeting_confirmation_emails(recipients, meeting_details):
    # This is a placeholder for email configuration.
    # You'll need to set up your SMTP server details.
    smtp_server = os.environ.get('SMTP_SERVER', 'smtp.example.com')
    smtp_port = int(os.environ.get('SMTP_PORT', 587))
    smtp_user = os.environ.get('SMTP_USER', 'your-email@example.com')
    smtp_password = os.environ.get('SMTP_PASSWORD', 'your-password')

    for recipient in recipients:
        msg = EmailMessage()
        msg['From'] = smtp_user
        msg['To'] = recipient
        msg['Subject'] = "Meeting Scheduled"
        
        # Build the email body
        email_body = f"""
        Hello,

        A meeting has been scheduled for you.

        Date: {meeting_details['date']}
        Time: {meeting_details['time']}
        Participants: {', '.join(meeting_details['participants'])}

        Thank you.
        """
        msg.set_content(email_body)

        try:
            async with aiosmtplib.SMTP(hostname=smtp_server, port=smtp_port, start_tls=True) as smtp:
                await smtp.login(smtp_user, smtp_password)
                await smtp.send_message(msg)
            print(f"Email sent to {recipient}")
        except Exception as e:
            print(f"Failed to send email to {recipient}: {e}")

# --- Main Entry Point ---

if __name__ == '__main__':
    # Use eventlet for asynchronous operations
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)