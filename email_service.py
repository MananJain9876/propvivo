# email_service.py
import asyncio
from email.message import EmailMessage
import aiosmtplib
import os

async def send_meeting_confirmation_email(
    recipient_emails: list[str],
    meeting_details: dict
):
    """
    Sends a meeting confirmation email to all participants asynchronously. [1]
    """
    if not recipient_emails:
        print("No recipients provided for email.")
        return

    msg = EmailMessage()
    msg["From"] = os.getenv("SMTP_SENDER_EMAIL", "propvivo@example.com")
    
    msg = ", ".join(recipient_emails)
    msg = f"Meeting Confirmation: {meeting_details.get('group_name', 'Your Meeting')}"

    body = f"""
    Dear Participants,

    This is a confirmation for your meeting:
    Group: {meeting_details.get('group_name', 'N/A')}
    Date: {meeting_details.get('meeting_date', 'N/A')}
    Time: {meeting_details.get('meeting_time', 'N/A')}

    We look forward to seeing you there!

    Best regards,
    PropVivo Scheduling Agent
    """
    msg.set_content(body)

    # SMTP server configuration (replace with your actual SMTP server details)
    # For testing, you can use a service like Mailtrap.io or a local SMTP server
    smtp_hostname = os.getenv("SMTP_HOST", "localhost")
    smtp_port = int(os.getenv("SMTP_PORT", 1025)) # Default for a local testing SMTP server
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    
    try:
        
        await aiosmtplib.send(
            msg,
            hostname=smtp_hostname,
            port=smtp_port,
            username=smtp_username,
            password=smtp_password,
            use_tls=False 
        )
        print(f"Confirmation email sent to {', '.join(recipient_emails)} for meeting {meeting_details.get('meeting_id')}.")
    except Exception as e:
        print(f"Failed to send email: {e}")