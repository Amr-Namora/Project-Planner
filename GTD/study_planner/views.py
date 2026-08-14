from rest_framework.generics import CreateAPIView
from django.contrib.auth import get_user_model
from rest_framework.response import Response          # ← added
from rest_framework.decorators import api_view
from .serializers import AddSubjectSerializer

User = get_user_model()  # ← define User once

def get_default_user():
    return User.objects.first()

class AddSubjectView(CreateAPIView):
    serializer_class = AddSubjectSerializer
    permission_classes = []

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else get_default_user()
        serializer.save(user=user)

@api_view(['GET'])
def read(request):
    first_user = get_default_user()
    if not first_user:
        return Response({'error': 'No users found'}, status=404)
    username = first_user.username
    print(username)
    return Response({'username': username})   # ← removed trailing comma