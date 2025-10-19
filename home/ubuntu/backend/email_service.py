import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        # Email configuration - can be set via environment variables
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.from_email = os.getenv("FROM_EMAIL", self.smtp_username)
        
        # For development/testing, we'll use a mock email service
        self.use_mock = os.getenv("USE_MOCK_EMAIL", "true").lower() == "true"
    
    def send_otp_email(self, to_email: str, otp_code: str) -> bool:
        """
        Send OTP code via email
        
        Args:
            to_email: Recipient email address
            otp_code: 6-digit OTP code
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if self.use_mock:
            return self._send_mock_email(to_email, otp_code)
        else:
            return self._send_real_email(to_email, otp_code)
    
    def _send_mock_email(self, to_email: str, otp_code: str) -> bool:
        """
        Mock email service for development/testing
        """
        logger.info(f"[MOCK EMAIL] Sending OTP to {to_email}")
        logger.info(f"[MOCK EMAIL] OTP Code: {otp_code}")
        logger.info(f"[MOCK EMAIL] Subject: Your OTP Code for AI Query Application")
        logger.info(f"[MOCK EMAIL] Body: Your OTP code is: {otp_code}. This code will expire in 10 minutes.")
        return True
    
    def _send_real_email(self, to_email: str, otp_code: str) -> bool:
        """
        Send real email via SMTP
        """
        try:
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = "Your OTP Code for AI Query Application"
            message["From"] = self.from_email
            message["To"] = to_email
            
            # Create HTML and text versions
            text_content = f"""
            Hello,
            
            Your OTP code for the AI Query Application is: {otp_code}
            
            This code will expire in 10 minutes. Please use it to verify your email address.
            
            If you didn't request this code, please ignore this email.
            
            Best regards,
            AI Query Application Team
            """
            
            html_content = f"""
            <html>
              <body>
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                  <h2 style="color: #333;">AI Query Application</h2>
                  <p>Hello,</p>
                  <p>Your OTP code for the AI Query Application is:</p>
                  <div style="background-color: #f0f0f0; padding: 20px; text-align: center; margin: 20px 0;">
                    <h1 style="color: #007bff; font-size: 32px; margin: 0; letter-spacing: 5px;">{otp_code}</h1>
                  </div>
                  <p>This code will expire in <strong>10 minutes</strong>. Please use it to verify your email address.</p>
                  <p>If you didn't request this code, please ignore this email.</p>
                  <hr style="margin: 30px 0;">
                  <p style="color: #666; font-size: 12px;">
                    Best regards,<br>
                    AI Query Application Team
                  </p>
                </div>
              </body>
            </html>
            """
            
            # Create MIMEText objects
            text_part = MIMEText(text_content, "plain")
            html_part = MIMEText(html_content, "html")
            
            # Add parts to message
            message.attach(text_part)
            message.attach(html_part)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(message)
            
            logger.info(f"OTP email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send OTP email to {to_email}: {str(e)}")
            return False
    
    def send_welcome_email(self, to_email: str) -> bool:
        """
        Send welcome email after successful verification
        """
        if self.use_mock:
            logger.info(f"[MOCK EMAIL] Sending welcome email to {to_email}")
            return True
        
        try:
            message = MIMEMultipart("alternative")
            message["Subject"] = "Welcome to AI Query Application!"
            message["From"] = self.from_email
            message["To"] = to_email
            
            text_content = f"""
            Welcome to AI Query Application!
            
            Your email has been successfully verified. You can now log in and start using our AI-powered query system.
            
            Features available to you:
            - Submit text queries to our AI system
            - Get intelligent responses powered by advanced language models
            - Secure authentication and data protection
            
            Thank you for joining us!
            
            Best regards,
            AI Query Application Team
            """
            
            html_content = f"""
            <html>
              <body>
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                  <h2 style="color: #007bff;">Welcome to AI Query Application!</h2>
                  <p>Your email has been successfully verified. You can now log in and start using our AI-powered query system.</p>
                  
                  <h3 style="color: #333;">Features available to you:</h3>
                  <ul style="color: #555;">
                    <li>Submit text queries to our AI system</li>
                    <li>Get intelligent responses powered by advanced language models</li>
                    <li>Secure authentication and data protection</li>
                  </ul>
                  
                  <p>Thank you for joining us!</p>
                  
                  <hr style="margin: 30px 0;">
                  <p style="color: #666; font-size: 12px;">
                    Best regards,<br>
                    AI Query Application Team
                  </p>
                </div>
              </body>
            </html>
            """
            
            text_part = MIMEText(text_content, "plain")
            html_part = MIMEText(html_content, "html")
            
            message.attach(text_part)
            message.attach(html_part)
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(message)
            
            logger.info(f"Welcome email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send welcome email to {to_email}: {str(e)}")
            return False

# Global email service instance
email_service = EmailService()
