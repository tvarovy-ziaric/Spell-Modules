"""Offline fork and artifact checks. Network, Git remotes and Android SDK are mocked."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fx


class Receipt(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        root = patch.object(fx, "ROOT", self.root)
        root.start()
        self.addCleanup(root.stop)
        self.profile = self.root / "fx.json"
        self.profile.write_bytes(b'{"example": 1}\n')
        (self.root / "shaders").mkdir()
        (self.root / "voice").mkdir()
        for name in fx.VOICE:
            (self.root / "voice" / name).write_text(name)
        for shader in fx.SHADERS:
            (self.root / "shaders" / shader).write_text(shader)
        self.revision = "a" * 40
        self.folder = self.root / "upstream"
        self.folder.mkdir()
        self.file = self.folder / "Spell-0.3.77-preview-85.apk"
        self.web = self.folder / "web.zip"
        self.record = self.folder / "result.json"
        self.write_pair()

    def write_pair(self, android=None, web=None, wasm=b"example"):
        with ZipFile(self.file, "w") as archive:
            archive.writestr("assets/spell-fx.json", android or self.profile.read_bytes())
        with ZipFile(self.web, "w") as archive:
            archive.writestr("spell-fx.json", web or self.profile.read_bytes())
            if wasm is not None:
                archive.writestr("Build/SpellPreview.wasm", wasm)
        self.info = dict(fx=self.revision, code=85, source="b" * 40, profile=fx.digest(self.profile),
                         shaders={s: fx.digest(self.root / "shaders" / s) for s in fx.SHADERS},
                         voice={s: fx.digest(self.root / "voice" / s) for s in fx.VOICE},
                         file=self.file.name, sha256=fx.digest(self.file), webSha256=fx.digest(self.web),
                         certificate=fx.CERT, package=fx.PACKAGE)
        self.record.write_text(json.dumps(self.info))

    @patch.object(fx.shutil, "which", return_value=None)
    def test_exact_result(self, _):
        self.assertEqual(self.file, fx.validate(self.folder, self.revision))

    def test_tamper(self):
        for key, value in (("fx", "c"*40), ("source", "bad"), ("code", 86), ("file", "../" + self.file.name),
                           ("certificate", "fake"), ("package", "wrong"), ("sha256", "d"*64), ("webSha256", "e"*64),
                           ("profile", "bad"), ("shaders", {}), ("voice", {})):
            self.record.write_text(json.dumps({**self.info, key: value}))
            with self.subTest(key), self.assertRaises(SystemExit):
                fx.validate(self.folder, self.revision)

    def test_profile_changed_locally(self):
        self.profile.write_bytes(b'{"example": 2}\n')
        with self.assertRaisesRegex(SystemExit, "fx.json"):
            fx.validate(self.folder, self.revision)

    def test_shader_sources_changed(self):
        for name in fx.SHADERS:
            shader = self.root / "shaders" / name
            shader.write_bytes(b"edited")
            with self.subTest(name), self.assertRaisesRegex(SystemExit, "shaderov"):
                fx.validate(self.folder, self.revision)
            shader.write_text(name)

    def test_wrong_profile_even_with_recomputed_hash(self):
        for side in ("android", "web"):
            self.write_pair(**{side: b'{"example": 2}\n'})
            with self.subTest(side), self.assertRaisesRegex(SystemExit, "profil"):
                fx.validate(self.folder, self.revision)

    def test_web_incomplete(self):
        for wasm in (None, b""):
            self.write_pair(wasm=wasm)
            with self.subTest(wasm), self.assertRaisesRegex(SystemExit, "WASM"):
                fx.validate(self.folder, self.revision)

    @patch.object(fx.shutil, "which", return_value="/sdk/apksigner")
    @patch.object(fx, "read", return_value="wrong signer")
    def test_mismatched_signature(self, *_):
        with self.assertRaisesRegex(SystemExit, "podpis"):
            fx.validate(self.folder, self.revision)

    @patch.object(fx.shutil, "which", return_value="sdk/build-tools/apksigner.bat")
    @patch.object(fx, "read", return_value="Signer #1 certificate SHA-256 digest: " + fx.CERT)
    def test_windows_sdk(self, read, _):
        self.assertEqual(self.file, fx.validate(self.folder, self.revision))
        read.assert_called_once_with("java", "-jar", Path("sdk/build-tools/lib/apksigner.jar"),
                                    "verify", "--print-certs", self.file)

    def test_wrong_voice(self):
        for name in fx.VOICE:
            path = self.root / "voice" / name
            path.write_bytes(b"edited")
            with self.subTest(name), self.assertRaisesRegex(SystemExit, "hlasu"):
                fx.validate(self.folder, self.revision)
            path.write_text(name)

    def test_failure_result(self):
        self.record.write_text(json.dumps(dict(fx=self.revision, error="Compilation failed")))
        with self.assertRaisesRegex(SystemExit, "Compilation failed"):
            fx.validate(self.folder, self.revision)

    @patch.object(fx, "verify_checkout")
    @patch.object(fx, "github")
    @patch.object(fx, "git", side_effect=["fx/test", "a" * 40])
    @patch.object(fx.shutil, "which", return_value=None)
    def test_verify_offline(self, _, git, api, checkout):
        with patch.object(fx.sys, "argv", ["fx.py", "verify", str(self.folder)]):
            fx.main()
        api.assert_not_called()
        checkout.assert_called_once_with("fx/test", self.revision)


class Routing(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.fork = dict(full_name="dev/Spell-Modules", private=False, fork=True,
                         parent=dict(full_name=fx.MODULES, private=False))
        self.remote = "https://github.com/dev/Spell-Modules.git"

    @patch.object(fx, "verify_checkout")
    @patch.object(fx.subprocess, "run")
    @patch.object(fx, "git")
    @patch.object(fx, "github")
    def test_push_origin(self, api, git, run, checkout):
        owner = dict(full_name=fx.MODULES, private=False, fork=False)
        for repo, branch in ((self.fork, "fx/ember"), (owner, "voice/test")):
            name = repo["full_name"]
            ref = "refs/heads/" + branch
            api.side_effect = [{"login": name.split("/")[0]}, repo]
            git.side_effect = ["git@github.com:" + name + ".git", self.sha + " " + ref]
            self.assertEqual(fx.push(branch, self.sha), name)
            run.assert_called_with(["git", "push", "-u", "origin", "HEAD:" + ref], cwd=fx.ROOT, check=True)
            checkout.assert_called_with(branch, self.sha)

    @patch.object(fx.subprocess, "run")
    @patch.object(fx, "git")
    @patch.object(fx, "github")
    def test_reject_unsafe_origin_or_branch(self, api, git, run):
        for url in (self.remote + "\n" + self.remote, "https://github.com/" + fx.MODULES, self.remote + "x"):
            api.return_value = {"login": "dev"}
            git.return_value = url
            with self.subTest(url), self.assertRaises(SystemExit):
                fx.push("fx/ember", self.sha)
        for branch in ("main", "fx", "other/test"):
            with self.subTest(branch), self.assertRaises(SystemExit):
                fx.push(branch, self.sha)
        run.assert_not_called()

    @patch.object(fx.subprocess, "run")
    @patch.object(fx, "git")
    @patch.object(fx, "github")
    def test_reject_unrelated_forks(self, api, git, run):
        git.return_value = self.remote
        for change in (dict(fork=False), dict(private=True), dict(full_name="other/Spell-Modules"),
                       dict(parent=None), dict(parent=dict(full_name=fx.MODULES, private=True)),
                       dict(parent=dict(full_name="another/Spell-Modules", private=False))):
            api.side_effect = [{"login": "dev"}, {**self.fork, **change}]
            with self.subTest(change), self.assertRaises(SystemExit):
                fx.push("voice/test", self.sha)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
