"""The development server must let video and sound players jump around in a file."""
from pathlib import Path

from django.http import Http404
from django.test import RequestFactory, SimpleTestCase

from UBUMENYI.media import serve

ROOT = "/tmp/ubumenyi-range-test"


class RangeTests(SimpleTestCase):
    def setUp(self):
        Path(ROOT).mkdir(exist_ok=True)
        Path(ROOT, "clip.mp4").write_bytes(b"0123456789")

    def get(self, value=None):
        headers = {"HTTP_RANGE": value} if value else {}
        response = serve(RequestFactory().get("/media/clip.mp4", **headers), "clip.mp4", ROOT)
        body = b"".join(response.streaming_content) if response.streaming else response.content
        return response, body

    def test_the_whole_file(self):
        response, body = self.get()
        self.assertEqual((response.status_code, body), (200, b"0123456789"))
        self.assertEqual(response["Accept-Ranges"], "bytes")

    def test_a_part_from_the_middle(self):
        response, body = self.get("bytes=2-5")
        self.assertEqual((response.status_code, body), (206, b"2345"))
        self.assertEqual(response["Content-Range"], "bytes 2-5/10")
        self.assertEqual(response["Content-Length"], "4")

    def test_from_a_point_to_the_end_and_the_last_bytes(self):
        self.assertEqual(self.get("bytes=7-")[1], b"789")
        self.assertEqual(self.get("bytes=-3")[1], b"789")
        self.assertEqual(self.get("bytes=8-100")[1], b"89")

    def test_a_part_that_does_not_exist(self):
        response, _ = self.get("bytes=40-")
        self.assertEqual(response.status_code, 416)
        self.assertEqual(response["Content-Range"], "bytes */10")

    def test_nonsense_gets_the_whole_file(self):
        self.assertEqual(self.get("bytes=abc")[0].status_code, 200)

    def test_asking_for_part_of_a_missing_file_gives_not_found(self):
        request = RequestFactory().get("/media/none.mp4", HTTP_RANGE="bytes=0-3")
        with self.assertRaises(Http404):
            serve(request, "none.mp4", ROOT)
