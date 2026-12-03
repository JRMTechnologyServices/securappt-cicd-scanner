import io
import os
import tarfile
import tempfile
import unittest

from securappt_cicd_scanner.archive import (
    ArchiveTooLargeError, MAX_FILE_COUNT, MAX_SINGLE_FILE_BYTES, build_repo_archive, iter_repo_files,
)


class IterRepoFilesTestCase(unittest.TestCase):
    def test_yields_regular_files(self):
        with tempfile.TemporaryDirectory() as repo:
            with open(os.path.join(repo, "a.py"), "w") as f:
                f.write("print('hi')")
            results = dict(iter_repo_files(repo))
            self.assertEqual(results, {"a.py": os.path.join(repo, "a.py")})

    def test_excludes_default_vendor_dirs(self):
        with tempfile.TemporaryDirectory() as repo:
            os.makedirs(os.path.join(repo, "node_modules", "pkg"))
            with open(os.path.join(repo, "node_modules", "pkg", "index.js"), "w") as f:
                f.write("console.log(1)")
            with open(os.path.join(repo, "README.md"), "w") as f:
                f.write("docs")
            results = dict(iter_repo_files(repo))
            self.assertEqual(set(results.keys()), {"README.md"})

    def test_skips_files_over_size_cap(self):
        with tempfile.TemporaryDirectory() as repo:
            with open(os.path.join(repo, "big.txt"), "w") as f:
                f.write("x" * (MAX_SINGLE_FILE_BYTES + 1))
            with open(os.path.join(repo, "small.txt"), "w") as f:
                f.write("ok")
            results = dict(iter_repo_files(repo))
            self.assertEqual(set(results.keys()), {"small.txt"})

    def test_preserves_relative_subdirectory_paths(self):
        with tempfile.TemporaryDirectory() as repo:
            os.makedirs(os.path.join(repo, "scripts"))
            with open(os.path.join(repo, "scripts", "deploy.sh"), "w") as f:
                f.write("echo hi")
            results = dict(iter_repo_files(repo))
            self.assertIn("scripts/deploy.sh", results)


class BuildRepoArchiveTestCase(unittest.TestCase):
    def test_builds_a_readable_tar_gz(self):
        with tempfile.TemporaryDirectory() as repo:
            with open(os.path.join(repo, "README.md"), "w") as f:
                f.write("hello")
            archive_bytes = build_repo_archive(repo)
            with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as tf:
                names = tf.getnames()
            self.assertIn("README.md", names)

    def test_raises_when_file_count_exceeds_cap(self):
        with tempfile.TemporaryDirectory() as repo:
            for i in range(MAX_FILE_COUNT + 1):
                with open(os.path.join(repo, f"f{i}.txt"), "w") as f:
                    f.write("x")
            with self.assertRaises(ArchiveTooLargeError):
                build_repo_archive(repo)

    def test_excluded_directory_contents_never_appear_in_archive(self):
        with tempfile.TemporaryDirectory() as repo:
            os.makedirs(os.path.join(repo, ".git"))
            with open(os.path.join(repo, ".git", "config"), "w") as f:
                f.write("[core]")
            with open(os.path.join(repo, "README.md"), "w") as f:
                f.write("hello")
            archive_bytes = build_repo_archive(repo)
            with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as tf:
                names = tf.getnames()
            self.assertEqual(names, ["README.md"])


if __name__ == "__main__":
    unittest.main()
