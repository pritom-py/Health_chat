from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from core.rag import get_rag_chain

class ChatView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        message = request.data.get('message') or request.data.get('question')
        if not message:
            return Response({"error": "No message or question provided"}, status=400)

        chain = get_rag_chain()
        if not chain:
            return Response({"error": "Vector store not loaded. Run ingest_data first."}, status=500)

        try:
            response = chain.invoke(message)
            return Response({"response": response})
        except Exception as e:
            return Response({"error": str(e)}, status=500)