import os
import django
import sys

# Setup Django environment
sys.path.append('e:/ChatBot2/medai_chatbot')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'medai_chatbot.settings')
django.setup()

from users.models import CustomUser
from rest_framework.test import APIRequestFactory
from users.views import RegisterView 

# Test Registration
def test_registration():
    print("Testing Registration...")
    factory = APIRequestFactory()
    data = {"email": "testuser@example.com", "password": "testpassword123"}
    request = factory.post('/api/auth/register/', data, format='json')
    
    # We need to manually instantiate the view as if it were a request
    # However, testing via internal client or directly invoking view is better.
    # Since we want to test the full stack, let's use APIClient or just direct view invocation if possible.
    # But Views rely on URLs usually.
    # Let's clean up any existing user first
    if CustomUser.objects.filter(email=data['email']).exists():
        CustomUser.objects.filter(email=data['email']).delete()
        print("Existing user deleted.")

    # Let's try to call the serializer directly first to ensure logic is perferct
    from users.serializers import RegisterSerializer
    serializer = RegisterSerializer(data=data)
    if serializer.is_valid():
        user = serializer.save()
        print(f"User created successfully: {user.email}")
    else:
        print(f"Serializer failed: {serializer.errors}")

if __name__ == "__main__":
    try:
        test_registration()
    except Exception as e:
        print(f"Test failed with error: {e}")
