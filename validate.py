"""Spell Modules input contract. No imports from a contributor checkout on the build host."""
import json
from pathlib import Path
import re

SHADERS = ("VolumetricFire.shader", "SpellBlast.shader", "SpellTracery.shader")
VOICE = ("SherpaVoice.java", "LocalVoice.java", "SpellWords.java", "SpellKeywords.java")
FILES = ("fx.json", *("shaders/" + s for s in SHADERS), *("voice/" + s for s in VOICE))

def require(ok, text):
    if not ok:
        raise ValueError(text)

def unique(items):
    result = dict(items)
    require(len(items) == len(result), "Duplicate profile field")
    return result

def validate(data):
    doc = json.loads(data["fx.json"].decode("utf-8"), object_pairs_hook=unique)
    require(set(doc) == {"version", "ember", "rune"} and type(doc["version"]) is int and doc["version"] == 1, "Expected FX v1")
    warnings = []
    for key in ("ember", "rune"):
        p = doc[key]
        fields = {"mix","glow","trail","swirl","speed","blastMix","sparks","turbulence"}
        require(set(p) == fields | {"color","blastColor"}, key + ": check fields")
        for field in ("color", "blastColor"):
            require(re.fullmatch("#[0-9A-Fa-f]{6}", p[field]), "Expected #RRGGBB")
        for field in fields:
            v = p[field]
            require(type(v) is int and -2**31 <= v < 2**31, "Expected Int32 percentages")
            if field in ("mix","blastMix"):
                require(0 <= v <= 100, "Blend needs 0..100")
            if field in ("glow","sparks","turbulence","trail"):
                require(v >= (1 if field == "trail" else 0), "Negative quantity or division by zero")
            if v > 100 and field in ("glow","trail","turbulence","sparks"):
                warnings.append(f"{key}.{field} = {v}% · porovnaj GPU, čas snímky a pamäť pred integráciou")
    for s in SHADERS:
        text = data["shaders/"+s].decode("utf-8")
        require("Shader " in text and "\x00" not in text, s + ": shader source expected")
        # No file resolution in a contributor-controlled directory on the host.
        for line in text.splitlines():
            if "include" in line.lower() and not line.strip().startswith("//"):
                require(re.fullmatch(r'\s*#\s*include\s+"UnityCG\.cginc"\s*',line),
                        s + ": new include needs a matching owner-side dependency")
        require(not re.search(r'\\\s*[\r\n]|#\s*(?:import|line\b)|\?\?/',text), s + ": verify external input paths")
    for s in VOICE:
        text = data["voice/"+s].decode("utf-8")
        require("package site.arnavigator.spell;" in text and "\x00" not in text, s + ": check Java package")
    return warnings

if __name__ == "__main__":
    root = Path(__file__).parent
    for warning in validate({name: (root / name).read_bytes() for name in FILES}):
        print("POZOR", warning)
    print("PASS Spell FX v1 + Android voice sources")
