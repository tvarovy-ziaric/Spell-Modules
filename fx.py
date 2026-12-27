"""Spell-Modules · odoslanie verejnej vetvy na zostavenie a lokálna kontrola výsledku."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
MODULES = "tvarovy-ziaric/Spell-Modules"
CERT = "e9b99e22d6bf23f49fd833e370f733b3247a426896368b3ba70b9a1019c39c8a"
PACKAGE = "site.arnavigator.spell.preview.fx"
VOICE = ("SherpaVoice.java","LocalVoice.java","SpellKeywords.java","SpellWords.java")
SHADERS = ("VolumetricFire.shader", "SpellBlast.shader", "SpellTracery.shader")


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def read(*cmd):
    return subprocess.check_output(cmd, cwd=ROOT, text=True, encoding="utf-8").strip()


def git(*args):
    return read("git", *args)


def verify_checkout(branch, revision):
    check(git("branch", "--show-current") == branch and git("rev-parse", "HEAD") == revision
          and not git("status", "--porcelain"), "Pracuj s čistým pracovným priečinkom na požadovanom commite.")
    for name in ("fx.json", *("shaders/" + s for s in SHADERS), *("voice/" + s for s in VOICE)):
        path = ROOT / name
        check(not path.is_symlink() and path.is_file() and path.read_bytes() ==
              subprocess.check_output(["git", "show", revision + ":" + name], cwd=ROOT),
              "Ulož s koncami riadkov LF a pridaj do commitu súbor " + name)


def github(path):
    return json.loads(read("gh", "api", "--hostname", "github.com", path))


def push(branch, revision):
    check(re.fullmatch(r"(?:fx|voice)/[a-zA-Z0-9._/-]+", branch), "Pracuj vo vetve fx/<úloha> alebo voice/<úloha>.")
    login = github("user")["login"]
    target = login + "/Spell-Modules"
    remote = git("remote", "get-url", "--push", "--all", "origin")
    check(remote.removesuffix(".git").casefold() in
          {prefix + target.casefold() for prefix in ("https://github.com/", "git@github.com:", "ssh://git@github.com/")},
          f"Origin musí smerovať iba do tvojho repozitára {target} na GitHube.")
    repo = github("repos/" + target)
    check(repo["full_name"].casefold() == target.casefold() and repo["private"] is False,
          "Očakávam verejný repozitár Spell-Modules pod tvojím účtom.")
    if target.casefold() != MODULES.casefold():
        parent = repo.get("parent") or {}
        check(repo["fork"] is True and parent.get("full_name") == MODULES and parent.get("private") is False,
              "Tvoj repozitár musí byť priamy verejný fork " + MODULES + ".")
    else:
        check(repo["fork"] is False, "Vlastník odosiela priamo do " + MODULES + ".")
    ref = "refs/heads/" + branch
    verify_checkout(branch, revision)
    subprocess.run(["git", "push", "-u", "origin", f"HEAD:{ref}"], cwd=ROOT, check=True)
    check(git("ls-remote", remote, ref).split() == [revision, ref], "Vzdialená vetva má iný commit.")
    return target


def receipt(folder, revision):
    info = json.loads((folder / "result.json").read_bytes())
    check(info.get("fx") == revision, "Zostava patrí inému commitu.")
    if "error" in info:
        message = "".join(c for c in str(info["error"]) if c.isprintable())[:1000]
        raise SystemExit("Zostavenie v Unity zlyhalo. " + message)
    code = info.get("code")
    check(type(code) is int and code > 0 and
          re.fullmatch(rf"Spell-\d+\.\d+\.\d+-preview-{code}\.apk", info.get("file", "")),
          "Nesprávna verzia alebo názov APK.")
    check(info.get("package") == PACKAGE and info.get("certificate") == CERT, "Nesprávna testovacia aplikácia alebo certifikát.")
    check(re.fullmatch("[0-9a-f]{40}", info.get("source", "")) and
          all(re.fullmatch("[0-9a-f]{64}", info.get(k, "")) for k in ("sha256", "webSha256")),
          "Neplatné potvrdenie o zostavení.")
    check(info.get("profile") == digest(ROOT / "fx.json"), "Miestny fx.json sa nezhoduje so zostavou.")
    check(info.get("shaders") == {s: digest(ROOT / "shaders" / s) for s in SHADERS},
          "Zdroje shaderov sa nezhodujú.")
    check(info.get("voice") == {s:digest(ROOT / "voice" / s) for s in VOICE}, "Zdroje hlasu sa nezhodujú.")
    return info


def validate(folder, revision):
    info = receipt(folder, revision)
    apk, web = folder / info["file"], folder / "web.zip"
    profile = (ROOT / "fx.json").read_bytes()
    for path, key, member in ((apk, "sha256", "assets/spell-fx.json"), (web, "webSha256", "spell-fx.json")):
        check(digest(path) == info[key], "Nesprávny SHA-256 súboru " + path.name)
        with ZipFile(path) as archive:
            names = archive.namelist()
            check(len(names) == len(set(names)) and archive.testzip() is None, "Poškodený archív " + path.name)
            check(member in names and archive.read(member) == profile, "Nesprávny profil v " + path.name)
            if path == web:
                check(any(n.endswith(".wasm") and archive.getinfo(n).file_size > 0 for n in names),
                      "Vo WebGL chýba neprázdny súbor WASM.")
    signer = shutil.which("apksigner")
    if signer:
        # Windows SDK ships a .bat wrapper. Pass the APK path directly to Java.
        cmd = ["java", "-jar", Path(signer).parent / "lib/apksigner.jar"] if signer.lower().endswith(".bat") else [signer]
        cert = read(*cmd, "verify", "--print-certs", apk)
        check(re.findall(r"certificate SHA-256 digest: ([0-9a-f]+)", cert) == [CERT], "Neočakávaný podpis APK.")
    return apk


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("-h", "--help", action="help", help="zobraziť pomoc")
    actions = parser.add_subparsers(dest="action", required=True, title="Príkazy")
    for action, label in (("apk", "Odoslať vetvu fx/* alebo voice/* na verejný GitHub."),
                          ("verify", "Overiť prijaté súbory oproti aktuálnemu commitu.")):
        sub = actions.add_parser(action, help=label, description=label, add_help=False)
        sub.add_argument("-h", "--help", action="help", help="zobraziť pomoc")
    sub.add_argument("folder", metavar="PRIEČINOK", type=Path, help="priečinok s APK, web.zip a result.json")
    args = parser.parse_args()
    branch, revision = git("branch", "--show-current"), git("rev-parse", "HEAD")
    check(re.fullmatch("[0-9a-f]{40}", revision), "Neplatné SHA commitu.")
    verify_checkout(branch, revision)
    if args.action == "apk":
        subprocess.run([sys.executable, "validate.py"], cwd=ROOT, check=True)
        target = push(branch, revision)
        print(f"Overený verejný push do {target} · {branch} · {revision}")
        print("Zostavenie ani doručenie APK zatiaľ nie je potvrdené.")
        print("Notebook vlastníka automaticky kontroluje vetvy schválených vývojárov.")
        print("Po úspešnej zostave príde APK cez dohodnutý Telegram alebo do nastaveného priečinka.")
        return
    try:
        apk = validate(args.folder.resolve(), revision)
    except (OSError, BadZipFile, ValueError) as exc:
        raise SystemExit(f"Nepodarilo sa overiť súbory zostavy. {exc}") from exc
    print("Overená zhoda s commitom", revision)
    print("APK", apk)
    print("SHA-256", digest(apk))
    print("WebGL", apk.with_name("web.zip"))
    if not shutil.which("apksigner"):
        print("Odtlačok v potvrdení súhlasí. Na priame overenie podpisu APK treba apksigner.")


if __name__ == "__main__":
    main()
