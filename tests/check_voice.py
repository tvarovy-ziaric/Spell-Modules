"""Compile only the Android voice sources and verify Unity's JNI entry points."""

import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "site.arnavigator.spell"
SHERPA = ROOT / "libs/sherpa-onnx-jvm-2.0.4.jar"
SHA256 = "fcafcfc2f038d3b6837f6169fb1a1ff58fa67d75dc1461b0045a9f40669df899"
COMMON = {("<init>", "()V"), ("poll", "()Ljava/lang/String;"), ("stop", "()V")}
ENTRY_POINTS = {
    "SherpaVoice": COMMON | {
        ("start", "(Landroid/app/Activity;Ljava/lang/String;[F)V"),
        ("start", "(Landroid/app/Activity;Ljava/lang/String;[FLjava/lang/String;)V"),
        ("level", "()F"),
    },
    "LocalVoice": COMMON | {("start", "(Landroid/app/Activity;)V")},
}


def verify_abi(javap, classes):
    for name, required in ENTRY_POINTS.items():
        fqcn = f"{PACKAGE}.{name}"
        listing = subprocess.check_output(
            [javap, "-classpath", classes, "-public", "-s", fqcn], text=True,
        )
        if not re.search(rf"^public (?:final )?class {re.escape(fqcn)}\b", listing, re.M):
            raise SystemExit(f"{fqcn} must be a public, concrete class")
        # javap prints each descriptor below its declaration. JNI expects instance methods.
        found = set()
        for declaration, descriptor in re.findall(
            r"^  public ([^\r\n]+)\r?\n +descriptor: (\(\S+)", listing, re.M,
        ):
            prefix = declaration.split("(", 1)[0].split()
            if "static" not in prefix:
                found.add(("<init>" if prefix[-1] == fqcn else prefix[-1], descriptor))
        missing = required - found
        if missing:
            raise SystemExit(f"{fqcn} missing public JNI methods: {sorted(missing)}")
        print(f"OK {fqcn}: {len(required)} JNI signatures")


def main():
    sdk = os.getenv("ANDROID_SDK_ROOT") or os.getenv("ANDROID_HOME")
    if not sdk or not os.getenv("JAVA_HOME"):
        raise SystemExit("Set JAVA_HOME (JDK 17) and ANDROID_SDK_ROOT (SDK 36).")
    jdk = Path(os.environ["JAVA_HOME"]) / "bin"
    android = Path(sdk) / "platforms/android-36/android.jar"
    d8 = Path(sdk) / "build-tools/36.0.0/lib/d8.jar"
    for dependency in (android, d8, SHERPA):
        if not dependency.is_file():
            raise SystemExit(f"Missing dependency: {dependency}")
    if hashlib.sha256(SHERPA.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("Unexpected Sherpa JAR checksum")

    sources = sorted((ROOT / "voice").rglob("*.java"))
    if not sources:
        raise SystemExit("No Java sources under voice/")
    with tempfile.TemporaryDirectory(prefix="voice-check-") as work:
        classes = Path(work) / "classes"
        classes.mkdir()
        subprocess.run([
            jdk / "javac", "--release", "8", "-encoding", "UTF-8", "-proc:none",
            "-classpath", os.pathsep.join(map(str, (android, SHERPA))),
            "-d", classes, *sources,
        ], check=True)
        verify_abi(jdk / "javap", classes)

        # Keep the shared Sherpa runtime on the classpath, out of the voice DEX.
        module = Path(work) / "voice.jar"
        with zipfile.ZipFile(module, "w") as archive:
            for entry in sorted(classes.rglob("*.class")):
                archive.write(entry, entry.relative_to(classes))
        subprocess.run([
            jdk / "java", "-cp", d8, "com.android.tools.r8.D8", "--min-api", "25",
            "--lib", android, "--classpath", SHERPA, "--output", work, module,
        ], check=True)
        dex = (Path(work) / "classes.dex").read_bytes()
        if not dex.startswith(b"dex\n"):
            raise SystemExit("Invalid DEX header")
        print(f"OK D8: {len(sources)} sources, {len(dex)} bytes, min API 25")


if __name__ == "__main__":
    main()
