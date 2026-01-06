import random
from django.core.mail import send_mail
from django.conf import settings

def generate_otp():
    return str(random.randint(100000, 999999))

def send_otp_email(email, otp):
    send_mail(
        'Your OTP for MedAI Chatbot',
        f'Your OTP is: {otp}\nValid for 10 minutes.',
        settings.EMAIL_HOST_USER,
        [email],
        fail_silently=False,
    )