from rest_framework import serializers

from .models import Photo


class AlbumSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    count = serializers.IntegerField()


class PhotoSerializer(serializers.ModelSerializer):
    album = serializers.CharField(source="album.name")
    album_id = serializers.IntegerField()
    image = serializers.ImageField(read_only=True)

    class Meta:
        model = Photo
        fields = ("id", "caption", "album", "album_id", "image", "created_at")
