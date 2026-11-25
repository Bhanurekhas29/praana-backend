from django.db.models import Count
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.pagination import ApiPagination

from .models import Album, Photo
from .serializers import AlbumSerializer, PhotoSerializer


class AlbumListView(APIView):
    """GET /albums/  ->  the album tabs with how many photos each holds. Free and Pro members see the same."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = Album.objects.annotate(count=Count("photos")).values("id", "name", "count")
        return Response({"data": AlbumSerializer(rows, many=True).data})


class PhotoListView(generics.ListAPIView):
    """GET /photos/?album=&limit=&offset=   (album is an id or a name)"""
    permission_classes = [IsAuthenticated]
    serializer_class = PhotoSerializer
    pagination_class = ApiPagination

    def get_queryset(self):
        qs = Photo.objects.select_related("album")
        album = self.request.query_params.get("album", "").strip()
        if album:
            qs = qs.filter(album_id=int(album)) if album.isdigit() else qs.filter(album__name__iexact=album)
        return qs
