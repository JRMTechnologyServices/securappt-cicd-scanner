import unittest

from securappt_cicd_scanner.client import _encode_multipart


class EncodeMultipartTestCase(unittest.TestCase):
    def test_body_contains_filename_and_content(self):
        body, content_type = _encode_multipart({"repo_archive": ("repo.tar.gz", b"fake-bytes")})
        self.assertIn(b'filename="repo.tar.gz"', body)
        self.assertIn(b"fake-bytes", body)
        self.assertIn(b'name="repo_archive"', body)

    def test_content_type_includes_boundary_and_matches_body(self):
        body, content_type = _encode_multipart({"repo_archive": ("repo.tar.gz", b"x")})
        self.assertTrue(content_type.startswith("multipart/form-data; boundary="))
        boundary = content_type.split("boundary=", 1)[1]
        self.assertIn(boundary.encode(), body)


if __name__ == "__main__":
    unittest.main()
