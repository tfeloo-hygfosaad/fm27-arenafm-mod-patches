# FM27 ArenaFM patches

Patches for the ArenaFM Manager app and for the Windows QA272 plugins. Pull this repo on each machine and run the script for the patch you need. A script that does not recognise the installed files leaves them unchanged.

```
git clone git@github.com:tfeloo-hygfosaad/fm27-arenafm-mod-patches.git
```

Close ArenaFM Manager and Football Manager before applying a patch. Start them again afterwards.

## What is in here

| Patch | Script | Use it when |
| --- | --- | --- |
| Manager fixes | `modify-arenafm-mod-fm27` | Reinstalling or updating ArenaFM Manager, including 0.2.28 |
| QA272 on FM27 27.2.1 | `retarget-qa272-27.2.1.py` | The log says `Unsupported FM27 game_plugin.dll` from the national-team or qualification-display plugin, and the game is Windows 27.2.1.2536568 |

`start-manager` in the first script is only for the Linux Steam prefix named in that file. On Windows, macOS, or another Linux install, run `apply-patches` and start the manager yourself.

## Manager fixes

`modify-arenafm-mod-fm27` patches the Manager app, not the game. With no folder argument it uses `/srv/games/mods/Football Manager 27/ArenaFM Manager`. On any other machine, pass the manager folder.

```
python modify-arenafm-mod-fm27 apply-patches "D:\ArenaFM Manager 0.2.28 Windows"
```

The folder may be the install root or the inner `app` directory. Running it again reports that each fix is already present.

It applies five fixes:

1. **Modified RPL rules.** When a save's rules are not the audited 05A/v01K file, the export asks whether to continue. Продолжить continues. Отмена keeps the original error.
2. **Proton Edge window.** Under Wine or Proton, the manager window adds `--disable-gpu`, `--no-sandbox`, and `--test-type`.
3. **Z: mount points.** Proton `Z:` volume mounts are accepted. On Manager 0.2.28 the cloud-file check (`path_kind_at`) stays in place.
4. **Removed Russia receipt.** An install ledger that already says the old install was removed is no longer treated as a full-history install.
5. **Russia install button.** The Russia setup action is no longer blocked by the loader gate.

Each fix keeps a backup next to the patched file, in a folder such as `modified-rules-patch-backup` or `proton-z-mount-backup`. If a later manager build no longer contains the expected code, that fix is skipped and the file is left as it was.

## QA272 on FM27 27.2.1

The national-team and qualification-display plugins from the 27.2 QA package only enable themselves for one `game_plugin.dll`. On Windows FM27 **27.2.1.2536568** the log shows:

```
Unsupported FM27 game_plugin.dll
   at ArenaFM.NationalTeam.Apply
   at ArenaFM.QualificationDisplay.Apply
```

The game keeps running. Those two plugins stay off.

This build is identified by:

| File | SHA-256 |
| --- | --- |
| `game_plugin.dll` | `56f41570fc37ef339e31fa95646b5247c1c3d7fe2aea69f701a43d17783eb0e5` |
| `fm.exe` | `d843c9ecf27056198a91bebc6037cc63e7eff6d0b3cca77dff23c81c93f2014f` |
| `global-metadata.dat` | `e3af42f015c7e189078e5f9918abb00138d1b6a411150f945b721f0add30a78e` |

The script requires the `game_plugin.dll` hash. It also prints whether `fm.exe` and `global-metadata.dat` match the pair above.

```
python retarget-qa272-27.2.1.py --game "C:\Steam\steamapps\common\Football Manager 27" --dry-run
python retarget-qa272-27.2.1.py --game "C:\Steam\steamapps\common\Football Manager 27" --manager "D:\ArenaFM Manager 0.2.28 Windows"
```

`--dry-run` prints what would change and writes nothing. `--manager` is optional. Use it when ArenaFM Manager checks this QA package before launch. The manager folder can be the install root or its `app` directory. The same command works under Proton: pass the Windows game directory inside the prefix.

On a matching install it updates:

- `BepInEx/plugins/ArenaFM.NationalTeam.QA272/steam-27.2.qa.profile`
- `BepInEx/plugins/ArenaFM.NationalTeam.QA272/ArenaFM.NationalTeam.QA272.dll`
- `BepInEx/plugins/ArenaFM.QualificationDisplay.QA272/steam-27.2.qa.profile`
- `BepInEx/plugins/ArenaFM.QualificationDisplay.QA272/ArenaFM.QualificationDisplay.QA272.dll`
- `app/combination-pins.json` and the integrity hash in `app/combination_qa.py`, when `--manager` is set and those files are still the recorded QA272 package

The first copy of each changed file is saved in `.arenafm-qa272-27.2.1-backup` inside the game folder. Running the script again prints `Already applied.`

It will not write if:

- `game_plugin.dll` is a different build, including a later FM27 update or the Mac `game_plugin.bundle`
- the installed QA272 DLLs are not the recorded builds (`ArenaFM.NationalTeam.QA272.dll` SHA-256 `c4d3ea220a398b2137f446279c61e6640999fc505db185c75d947576cf7d5a05` and `ArenaFM.QualificationDisplay.QA272.dll` SHA-256 `1597d5885a4ce1f1db0c77566ab8e8d883680db819fe742e3b1d0e080baa49ef`, or the already retargeted hashes)
- the profile and its DLL disagree
- the manager pin file is a different package, or its integrity hash does not match the file

A different `game_plugin.dll` hash means the instruction addresses have moved again. Send that hash with the script's message; do not reuse this profile on it.

## Adding a patch

Add a script that checks the files it expects, writes only those files, and can be run a second time without changing them again. Then add a row to the table above with the game or manager version it matches and the command to run.
