"""
Attach the pictures committed in backend/media to the database: the gallery photos and the video thumbnails.
Safe to run on every deploy: it only fills what is empty and never touches pictures the admin changed.
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from catalog.models import Video
from catalog.thumbnails import youtube_id
from gallery.models import Album, Photo

PHOTOS = [
    ("Events", "Sunrise yoga on the terrace", "gallery/events-1.jpg"),
    ("Events", "Group meditation circle", "gallery/events-2.jpg"),
    ("Events", "Vinyasa class in the studio", "gallery/events-3.jpg"),
    ("Events", "Teacher training day", "gallery/events-4.jpg"),
    ("Retreats", "Mountain retreat day 1", "gallery/retreats-1.jpg"),
    ("Retreats", "Tree pose by the lake", "gallery/retreats-2.jpg"),
    ("Retreats", "Sunset breathwork", "gallery/retreats-3.jpg"),
    ("Stories", "Rest and recovery", "gallery/stories-1.jpg"),
    ("Stories", "Gentle back care", "gallery/stories-2.jpg"),
    ("Studio", "The Praana studio", "gallery/studio-1.jpg"),
    ("Studio", "Mats ready for class", "gallery/studio-2.jpg"),
    ("Studio", "Quiet studio corner", "gallery/studio-3.jpg"),
]


class Command(BaseCommand):
    help = "Attach the gallery photos and video thumbnails kept in backend/media."

    def handle(self, *args, **options):
        media = Path(settings.MEDIA_ROOT)
        photos = thumbs = 0
        for album_name, caption, name in PHOTOS:
            album = Album.objects.filter(name=album_name).first()
            if album is None or not (media / name).exists():
                continue
            photo, made = Photo.objects.get_or_create(album=album, caption=caption, defaults={"image": name})
            if not made and not photo.image:
                photo.image = name
                photo.save(update_fields=["image"])
                made = True
            photos += made
        for video in Video.objects.filter(thumbnail=""):
            vid = youtube_id(video.video_url)
            name = f"videos/yt-{vid}.jpg" if vid else ""
            if name and (media / name).exists():
                video.thumbnail = name
                video.save(update_fields=["thumbnail"])
                thumbs += 1
        self.stdout.write(f"Attached {photos} gallery photos and {thumbs} video thumbnails.")
