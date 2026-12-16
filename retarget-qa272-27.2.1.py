#!/usr/bin/env python3
"""Point the Windows QA272 plugins at one FM27 game_plugin.dll.

The plugins refuse to start unless game_plugin.dll and their own profile
files match the hashes stored in the DLLs. This updates those notes for
Windows FM27 27.2.1.2536568. It does nothing when the files are already
updated, and it writes nothing when they are a different build.

    python retarget-qa272-27.2.1.py --game "C:\\Steam\\steamapps\\common\\Football Manager 27"
    python retarget-qa272-27.2.1.py --game "..." --manager "D:\\ArenaFM Manager 0.2.28 Windows" --dry-run

--manager also updates that manager's QA pin file when its integrity hash
still matches the file. Close Football Manager and ArenaFM Manager first.
"""
import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ENGINE_REL = Path("fm_Data/Plugins/x86_64/game_plugin.dll")
OLD_ENGINE = "c986c4696bd672d0e78491d51fd5fb141268cfabc5fc13256879e54a1b2d95d4"
NEW_ENGINE = "56f41570fc37ef339e31fa95646b5247c1c3d7fe2aea69f701a43d17783eb0e5"
# Observed with this game_plugin.dll on 16 Dec 2026. Printed for identification.
OBSERVED_EXE = "d843c9ecf27056198a91bebc6037cc63e7eff6d0b3cca77dff23c81c93f2014f"
OBSERVED_METADATA = "e3af42f015c7e189078e5f9918abb00138d1b6a411150f945b721f0add30a78e"
BUILD = "27.2.1.2536568"

PLUGINS = (
    {
        "name": "national team",
        "profile": Path("BepInEx/plugins/ArenaFM.NationalTeam.QA272/steam-27.2.qa.profile"),
        "dll": Path("BepInEx/plugins/ArenaFM.NationalTeam.QA272/ArenaFM.NationalTeam.QA272.dll"),
        "size": 468,
        "old_profile_sha": "5eb6f9f3465f21d06a16b64f2d9d7168c195339388295373a912491ddfe3541c",
        "new_profile_sha": "14d0d85c96c735d0a52404940739d0e9363b6157299de0a9366ea5d6bd278232",
        "old_dll_sha": "c4d3ea220a398b2137f446279c61e6640999fc505db185c75d947576cf7d5a05",
        "new_dll_sha": "69a5c92aeb9be762edc0591cde0ee3730553f94ae370e51ccc0ef470c35469a8",
        "text": """56f41570fc37ef339e31fa95646b5247c1c3d7fe2aea69f701a43d17783eb0e5
00f3f1c8 81f996490300740881f91703000075540fb71d8153940481e3ff010000 10 96490300
01504220 448b898c00000031c04181f91703000074124181f946bf010074094181f9163702007501c3 12 46bf0100
01d6a662 3d170300000f84290200003d964903000f841e0200000fb6512884d2 1 96490300
02457d00 8b410c3d170300000f95c13d964903000f95c020c8c3 4 96490300
0379aa23 0200008b510c81fa17030000740f4589ef81faf60200000f8502020000488b50 8 f6020000
""",
    },
    {
        "name": "qualification display",
        "profile": Path("BepInEx/plugins/ArenaFM.QualificationDisplay.QA272/steam-27.2.qa.profile"),
        "dll": Path("BepInEx/plugins/ArenaFM.QualificationDisplay.QA272/ArenaFM.QualificationDisplay.QA272.dll"),
        "size": 139,
        "old_profile_sha": "93684a39f94970fb407fc23f489d08442ec315883d38abac3caf73dff6d2a339",
        "new_profile_sha": "f7681afc93cd306cfad09df06e591a571aa79af17c7bf01c8bf8304039e3aa4f",
        "old_dll_sha": "1597d5885a4ce1f1db0c77566ab8e8d883680db819fe742e3b1d0e080baa49ef",
        "new_dll_sha": "050ceed13d4da931cc0809c20ebbc620a9b323e9009230f67ce1f24d5072f0e6",
        "text": """56f41570fc37ef339e31fa95646b5247c1c3d7fe2aea69f701a43d17783eb0e5
045bcc3f 488bb0700100008b460c3d1703000074903d964903007489eb1f 11 96490300
""",
    },
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check_embedded_profiles():
    for item in PLUGINS:
        raw = item["text"].encode("ascii")
        if len(raw) != item["size"] or sha256(raw) != item["new_profile_sha"]:
            raise SystemExit(item["name"] + " profile text does not match its recorded hash")
        if not item["text"].startswith(NEW_ENGINE + "\n"):
            raise SystemExit(item["name"] + " profile does not name the 27.2.1 engine")


def classify_bytes(data, old_sha, new_sha):
    if sha256(data) == new_sha:
        return "new"
    if sha256(data) == old_sha:
        return "old"
    return "foreign"


def quoted_count(data, digest):
    return data.count(b'"' + digest.encode("ascii") + b'"')


def classify_pins(data):
    old = [item["old_profile_sha"] for item in PLUGINS] + [item["old_dll_sha"] for item in PLUGINS]
    new = [item["new_profile_sha"] for item in PLUGINS] + [item["new_dll_sha"] for item in PLUGINS]
    old_hits = [quoted_count(data, digest) for digest in old]
    new_hits = [quoted_count(data, digest) for digest in new]
    if old_hits == [1, 1, 1, 1] and new_hits == [0, 0, 0, 0]:
        return "old"
    if new_hits == [1, 1, 1, 1] and old_hits == [0, 0, 0, 0]:
        return "new"
    return "foreign"


def pin_constant(text):
    marker = 'hexdigest() != "'
    start = text.find(marker)
    if start < 0 or text.find(marker, start + 1) >= 0:
        return None
    start += len(marker)
    digest = text[start:start + 64]
    if len(digest) != 64 or not all(c in "0123456789abcdef" for c in digest) or text[start + 64:start + 65] != '"':
        return None
    return digest


def manager_app(folder):
    folder = Path(folder)
    for candidate in (folder, folder / "app"):
        if (candidate / "combination-pins.json").is_file() and (candidate / "combination_qa.py").is_file():
            return candidate
    raise SystemExit("No combination-pins.json and combination_qa.py under " + str(folder))


def backup(dest_root, source):
    stored = dest_root / source.name
    stored.parent.mkdir(parents=True, exist_ok=True)
    if not stored.exists():
        shutil.copy2(source, stored)


def retarget_dll(data, item):
    old_profile = item["old_profile_sha"].encode("utf-16le")
    new_profile = item["new_profile_sha"].encode("utf-16le")
    old_engine = OLD_ENGINE.encode("utf-16le")
    new_engine = NEW_ENGINE.encode("utf-16le")
    for label, blob in (
        ("old profile", old_profile),
        ("old engine", old_engine),
        ("new profile ascii", item["new_profile_sha"].encode("ascii")),
        ("old engine ascii", OLD_ENGINE.encode("ascii")),
    ):
        if label.endswith("ascii") and blob in data:
            raise SystemExit(item["name"] + " DLL stores a hash as ASCII; left unchanged")
    if data.count(old_profile) != 2 or data.count(old_engine) != 2 or data.count(new_profile) or data.count(new_engine):
        raise SystemExit(item["name"] + " DLL does not contain the expected hash pair; left unchanged")
    updated = data.replace(old_profile, new_profile).replace(old_engine, new_engine)
    if len(updated) != len(data) or sha256(updated) != item["new_dll_sha"]:
        raise SystemExit(item["name"] + " DLL patch did not produce the recorded file; left unchanged")
    return updated


def replace_pins(data):
    updated = data
    for item in PLUGINS:
        for old, new in (
            (item["old_profile_sha"], item["new_profile_sha"]),
            (item["old_dll_sha"], item["new_dll_sha"]),
        ):
            needle = b'"' + old.encode("ascii") + b'"'
            repl = b'"' + new.encode("ascii") + b'"'
            if updated.count(needle) != 1:
                raise SystemExit("Pin file no longer has exactly one " + old)
            updated = updated.replace(needle, repl, 1)
    if classify_pins(updated) != "new":
        raise SystemExit("Pin file was not in the expected shape after the hash update")
    return updated


def main():
    check_embedded_profiles()
    parser = argparse.ArgumentParser(description="Retarget ArenaFM QA272 plugins to FM27 " + BUILD)
    parser.add_argument("--game", required=True, help="Football Manager 27 install folder")
    parser.add_argument("--manager", help="ArenaFM Manager folder, if it checks these QA files")
    parser.add_argument("--dry-run", action="store_true", help="Print the plan and write nothing")
    args = parser.parse_args()

    game = Path(args.game)
    engine = game / ENGINE_REL
    if not engine.is_file():
        print("No game_plugin.dll at " + str(engine))
        return 1
    engine_sha = sha256_file(engine)
    print("game_plugin.dll " + engine_sha)
    if engine_sha != NEW_ENGINE:
        print("This patch only accepts Windows FM27 " + BUILD + " (" + NEW_ENGINE + ").")
        print("Nothing was written. A different game build needs its own profile.")
        return 1
    for label, rel, expected in (
        ("fm.exe", Path("fm.exe"), OBSERVED_EXE),
        ("global-metadata.dat", Path("fm_Data/il2cpp_data/Metadata/global-metadata.dat"), OBSERVED_METADATA),
    ):
        path = game / rel
        if path.is_file():
            actual = sha256_file(path)
            note = "matches " + BUILD if actual == expected else "is not the recorded " + BUILD + " file"
            print(label + " " + note)

    plan = []
    for item in PLUGINS:
        profile_path = game / item["profile"]
        dll_path = game / item["dll"]
        if not profile_path.is_file() or not dll_path.is_file():
            print(item["name"] + ": QA272 plugin is not installed in this game. Nothing was written.")
            return 1
        profile = profile_path.read_bytes()
        dll = dll_path.read_bytes()
        profile_state = classify_bytes(profile, item["old_profile_sha"], item["new_profile_sha"])
        dll_state = classify_bytes(dll, item["old_dll_sha"], item["new_dll_sha"])
        print(item["name"] + ": profile " + profile_state + ", dll " + dll_state)
        if profile_state == "foreign" or dll_state == "foreign" or profile_state != dll_state:
            print(item["name"] + " is not the recorded QA272 build, or the profile and DLL disagree. Nothing was written.")
            return 1
        plan.append((item, profile_path, dll_path, dll, profile_state))

    pins_path = qa_path = None
    pins_state = None
    pins = qa_bytes = constant = None
    if args.manager:
        app = manager_app(args.manager)
        pins_path = app / "combination-pins.json"
        qa_path = app / "combination_qa.py"
        pins = pins_path.read_bytes()
        qa_bytes = qa_path.read_bytes()
        constant = pin_constant(qa_bytes.decode("utf-8"))
        pins_state = classify_pins(pins)
        print("manager pins: " + pins_state)
        if constant is None:
            print("combination_qa.py has no single pin hash. Manager files were left unchanged.")
            return 1
        if constant != sha256(pins):
            print("combination_qa.py does not match combination-pins.json. Manager files were left unchanged.")
            return 1
        if pins_state == "foreign":
            print("The manager pin file is not this QA272 package. Manager files were left unchanged.")
            return 1

    game_old = any(state == "old" for *_, state in plan)
    pins_old = pins_state == "old"
    if not game_old and not pins_old:
        print("Already applied.")
        return 0
    if args.dry_run:
        if game_old:
            print("Would update the QA272 profiles and DLLs in " + str(game))
        if pins_old:
            print("Would update the manager pin hashes in " + str(pins_path.parent))
        print("Dry run: nothing written.")
        return 0

    backup_root = game / ".arenafm-qa272-27.2.1-backup"
    written = []

    def keep(source, folder_name):
        stored = backup_root / folder_name / source.name
        backup(stored.parent, source)
        return stored

    try:
        for item, profile_path, dll_path, dll, state in plan:
            if state != "old":
                continue
            profile_backup = keep(profile_path, profile_path.parent.name)
            dll_backup = keep(dll_path, dll_path.parent.name)
            updated = retarget_dll(dll, item)
            profile_path.write_bytes(item["text"].encode("ascii"))
            dll_path.write_bytes(updated)
            written.extend(((profile_path, profile_backup), (dll_path, dll_backup)))
            print("updated " + str(profile_path))
            print("updated " + str(dll_path))
        if pins_old:
            updated_pins = replace_pins(pins)
            new_constant = sha256(updated_pins)
            needle = constant.encode("ascii")
            if qa_bytes.count(needle) != 1:
                raise SystemExit("The manager integrity hash appears more than once.")
            pins_backup = keep(pins_path, "manager")
            qa_backup = keep(qa_path, "manager")
            pins_path.write_bytes(updated_pins)
            qa_path.write_bytes(qa_bytes.replace(needle, new_constant.encode("ascii"), 1))
            written.extend(((pins_path, pins_backup), (qa_path, qa_backup)))
            print("updated " + str(pins_path))
            print("updated " + str(qa_path))
    except (OSError, SystemExit) as exc:
        for path, stored in reversed(written):
            if stored.is_file():
                path.write_bytes(stored.read_bytes())
        print(str(exc))
        print("Changes were reverted. Originals are in " + str(backup_root))
        return 1
    print("Close Football Manager and ArenaFM Manager, then start them again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
