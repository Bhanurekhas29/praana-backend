import io
import tempfile
import urllib.error
from unittest import mock

from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from PIL import Image

from . import thumbnails
from .models import Video
from .tests import BASE, CatalogTestCase


def jpeg(width, height, colour=(200, 120, 40)):
    out = io.BytesIO()
    Image.new("RGB", (width, height), colour).save(out, "JPEG")
    return out.getvalue()


class YoutubeIdTests(TestCase):
    def test_ids_come_out_of_every_normal_link_shape(self):
        vid = "o3kA7G3hZbg"
        for link in (f"https://www.youtube.com/watch?v={vid}", f"https://youtu.be/{vid}", f"https://youtube.com/embed/{vid}",
                     f"https://www.youtube.com/shorts/{vid}", f"https://m.youtube.com/watch?v={vid}&t=30s"):
            self.assertEqual(thumbnails.youtube_id(link), vid, link)

    def test_other_links_give_nothing(self):
        for link in ("https://vimeo.com/123456", "https://notyoutube.com/watch?v=o3kA7G3hZbg", "https://youtu.be/short", "", "https://youtu.be/REPLACE_ME_01"):
            self.assertIsNone(thumbnails.youtube_id(link), link)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="praana-test-media-"))
class ThumbnailTests(CatalogTestCase):
    def video(self, **kw):
        return Video.objects.create(title="T", category=self.yoga, access="free", duration_seconds=60, **kw)

    def test_a_4_by_3_picture_is_cut_to_a_clean_16_by_9(self):
        v = self.video(video_url="https://www.youtube.com/watch?v=o3kA7G3hZbg")
        def fake(vid, name):
            if name == "maxresdefault":
                raise urllib.error.HTTPError("u", 404, "no", {}, None)
            return jpeg(480, 360)  # hqdefault: black bars above and below
        with mock.patch("catalog.thumbnails._download", fake):
            self.assertTrue(thumbnails.fetch_youtube_thumbnail(v))
        v.refresh_from_db()
        self.assertTrue(v.thumbnail.name.endswith("yt-o3kA7G3hZbg.jpg"))
        with default_storage.open(v.thumbnail.name) as f:
            size = Image.open(f).size
        self.assertEqual(size, (480, 270))
        default_storage.delete(v.thumbnail.name)

    def test_a_video_that_already_has_a_picture_or_is_not_youtube_is_left_alone(self):
        with mock.patch("catalog.thumbnails._download") as download:
            v = self.video(video_url="https://vimeo.com/123456")
            self.assertFalse(thumbnails.fetch_youtube_thumbnail(v))
            w = self.video(video_url="https://youtu.be/o3kA7G3hZbg", thumbnail="videos/mine.jpg")
            self.assertFalse(thumbnails.fetch_youtube_thumbnail(w))
            download.assert_not_called()

    def test_a_network_failure_changes_nothing(self):
        v = self.video(video_url="https://youtu.be/o3kA7G3hZbg")
        with mock.patch("catalog.thumbnails._download", side_effect=urllib.error.URLError("offline")):
            self.assertFalse(thumbnails.fetch_youtube_thumbnail(v))
        v.refresh_from_db()
        self.assertFalse(v.thumbnail)

    def test_the_credit_is_shown_on_the_video_but_the_link_stays_hidden_while_locked(self):
        v = self.video(video_url="https://youtu.be/o3kA7G3hZbg", credit="Video by Relax24 · CC BY")
        self.as_free()
        res = self.client.get(f"{BASE}/videos/{v.pk}/")
        self.assertEqual(res.data["credit"], "Video by Relax24 · CC BY")
        pro = Video.objects.create(title="P", category=self.yoga, access="pro", duration_seconds=60, video_url="https://youtu.be/SECRETSECRE", credit="Video by X · CC BY")
        listing = self.client.get(f"{BASE}/videos/").content.decode()
        self.assertNotIn("SECRETSECRE", listing)  # the lists never carry a link, so a locked video's id cannot leak
