"""A small health endpoint used by the hosting platform."""
from django.db import connection
from django.http import JsonResponse


def health(request):
    """Return healthy only when Django can also reach its configured database."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"status": "ok"})
