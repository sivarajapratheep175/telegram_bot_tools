import json
import unittest
from unittest.mock import patch

from services.downloader import (
    extract_link_metadata,
    is_spotify_url,
    social_download_format_options,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size):
        return self.payload


class ExtractLinkMetadataTests(unittest.TestCase):
    @patch("services.downloader._extract_info")
    def test_normalizes_youtube_metadata(self, extract_info):
        extract_info.return_value = {
            "title": "A song",
            "channel": "An artist",
            "duration": 125,
            "thumbnail": "https://images.example/thumbnail.jpg",
            "webpage_url": "https://www.youtube.com/watch?v=abc",
        }

        result = extract_link_metadata("https://youtu.be/abc")

        self.assertEqual(result["title"], "A song")
        self.assertEqual(result["uploader"], "An artist")
        self.assertEqual(result["download_url"], "https://www.youtube.com/watch?v=abc")
        self.assertFalse(result["is_spotify"])

    @patch("services.downloader._extract_info")
    @patch("services.downloader.urlopen")
    def test_searches_youtube_for_a_spotify_track(self, urlopen, extract_info):
        spotify_payload = {
            "title": "A song - An artist",
            "thumbnail_url": "https://images.example/spotify.jpg",
            "author_name": "Spotify",
        }
        urlopen.return_value = FakeResponse(
            json.dumps(spotify_payload).encode("utf-8")
        )
        extract_info.return_value = {
            "title": "A song - An artist",
            "uploader": "An artist",
            "duration": 125,
            "webpage_url": "https://www.youtube.com/watch?v=abc",
        }

        result = extract_link_metadata("https://open.spotify.com/track/123")

        extract_info.assert_called_once_with("ytsearch1:A song - An artist")
        self.assertEqual(result["title"], "A song - An artist")
        self.assertEqual(result["uploader"], "An artist")
        self.assertEqual(result["download_url"], "https://www.youtube.com/watch?v=abc")
        self.assertTrue(result["is_spotify"])

    def test_recognizes_spotify_short_links(self):
        self.assertTrue(is_spotify_url("https://spotify.link/abc"))


class SocialDownloadFormatOptionsTests(unittest.TestCase):
    def test_selects_and_merges_video_and_audio_as_mp4(self):
        options = social_download_format_options()

        self.assertEqual(options["format"], "bv*+ba/b")
        self.assertEqual(options["merge_output_format"], "mp4")
        self.assertEqual(
            options["postprocessors"],
            [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
        )

    def test_applies_quality_cap_with_audio_and_fallbacks(self):
        options = social_download_format_options(max_height=720)

        self.assertEqual(
            options["format"],
            "bv*[height<=720]+ba/b[height<=720]/bv*+ba/b",
        )


if __name__ == "__main__":
    unittest.main()
