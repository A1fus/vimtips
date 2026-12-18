import json
from datetime import date
from pathlib import Path

import pytest

import vimtip


INDEX = """\
1. Insert mode *insert-index*
Tag\tKey\tAction\t~
|i_CTRL-A|\tCTRL-A\t\tinsert previously
\t\t\t\tinserted text
|i_CTRL-A|\tCTRL-@\t\tinsert previously inserted text
\t\tCTRL-F\t\tnot used in this mode
|i_CTRL-B|\tCTRL-B\t\tmove to previous word
2. Normal mode *normal-index*
|CTRL-A|\tCTRL-A\t\tadd one to number
2.1 Text objects *objects*
|iw|\tiw\t\tselect inner word
3. Visual mode *visual-index*
|v_CTRL-A|\tCTRL-A\t\tincrement selected numbers
4. Command-line editing *ex-edit-index*
|c_CTRL-A|\tCTRL-A\t\tnot included
5. Ex commands *Ex-command* *ex-cmd-index* *:index*
|:write|\t:w[rite]\t\twrite the buffer to a file
"""


# Parsing


def test_extracts_supported_modes_and_wrapped_summaries() -> None:
    tips = {tip.tag: tip for tip in vimtip.parse_index(INDEX, "Vim")}

    assert tips["i_CTRL-A"].description == "insert previously inserted text"
    assert tips["i_CTRL-A"].mode == "Insert"
    assert tips["CTRL-A"].mode == "Normal"
    assert tips["iw"].mode == "Normal"
    assert tips["v_CTRL-A"].mode == "Visual"
    assert tips[":write"].mode == "Ex"
    assert "i_CTRL-F" not in tips
    assert "c_CTRL-A" not in tips


def test_deduplicates_alias_rows_and_editor_indexes() -> None:
    tips = vimtip.merge_indexes({"Vim": INDEX, "Neovim": INDEX})
    increment = next(tip for tip in tips if tip.tag == "i_CTRL-A")

    assert increment.description == "insert previously inserted text"
    assert increment.editors == ("Neovim", "Vim")


# Rotation


@pytest.fixture
def tips() -> list[vimtip.Tip]:
    return [
        vimtip.Tip(f"tag-{number}", "Normal", str(number), "summary", ("Vim",))
        for number in range(3)
    ]


def test_repeated_invocations_on_same_day_return_same_tip(tips: list[vimtip.Tip]) -> None:
    first, state = vimtip.choose_tip(
        tips, {}, date(2026, 11, 5), chooser=lambda options: options[1]
    )
    second, unchanged = vimtip.choose_tip(
        tips, state, date(2026, 11, 5), chooser=lambda options: options[0]
    )

    assert second == first
    assert unchanged == state


def test_no_repeats_until_catalog_is_exhausted(tips: list[vimtip.Tip]) -> None:
    state = vimtip.RotationState()
    served: list[str] = []
    for day in range(1, 4):
        tip, state = vimtip.choose_tip(
            tips,
            state,
            date(2026, 11, day),
            chooser=lambda options: options[0],
        )
        served.append(tip.tag)

    assert len(set(served)) == len(tips)
    next_tip, _ = vimtip.choose_tip(
        tips,
        state,
        date(2026, 11, 4),
        chooser=lambda options: options[0],
    )
    assert next_tip.tag == served[0]


def test_empty_catalog_has_actionable_error() -> None:
    with pytest.raises(vimtip.VimTipError, match="no actionable commands"):
        vimtip.choose_tip([], {}, date(2026, 11, 5))


# State and CLI


def test_round_trip_and_malformed_state_recovery(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "state.json"
    expected = vimtip.RotationState(
        version=1,
        seen=["CTRL-A"],
        last_date="2026-11-05",
        last_tip="CTRL-A",
    )

    vimtip.write_state(path, expected)
    assert vimtip.read_state(path) == expected

    path.write_text("{broken", encoding="utf-8")
    assert vimtip.read_state(path) == {}


def test_reset_starts_a_fresh_cycle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    state_path = tmp_path / "state.json"
    state_path.write_text(
        json.dumps({
            "version": 1,
            "seen": [tip.tag for tip in vimtip.merge_indexes({"Vim": INDEX})],
            "last_date": "2026-11-04",
            "last_tip": "i_CTRL-A",
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "vimtip.load_indexes", lambda: {"Vim": INDEX, "Neovim": INDEX}
    )
    monkeypatch.setattr("vimtip.default_state_directory", lambda: tmp_path)

    result = vimtip.main(["--reset"])

    state = vimtip.read_state(state_path)
    assert result == 0
    assert len(state.get("seen", [])) == 1
    assert "Help: :help" in capsys.readouterr().out


def test_missing_editor_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_editor_installed(_name: str) -> None:
        return None

    monkeypatch.setattr("vimtip.shutil.which", no_editor_installed)

    with pytest.raises(vimtip.VimTipError, match="required editor not found: vim"):
        vimtip.load_indexes()


# Keybinding filter


def test_keybound_filter_drops_ex_commands() -> None:
    tips = vimtip.merge_indexes({"Vim": INDEX})
    kept = [tip for tip in tips if vimtip.has_default_keybinding(tip)]

    assert {tip.mode for tip in kept} == {"Insert", "Normal", "Visual"}
    assert all(tip.tag != ":write" for tip in kept)


EX_ONLY_INDEX = "5. Ex commands *Ex-command* *ex-cmd-index*\n|:write|\t:w[rite]\t\twrite the buffer\n"


@pytest.fixture
def ex_only_catalogue(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    monkeypatch.delenv(vimtip.KEYBOUND_ONLY_ENV, raising=False)
    monkeypatch.setattr("vimtip.load_indexes", lambda: {"Vim": EX_ONLY_INDEX})
    monkeypatch.setattr("vimtip.default_state_directory", lambda: tmp_path)
    return tmp_path


def test_keybound_only_is_on_by_default(ex_only_catalogue: Path) -> None:
    assert vimtip.main([]) == 1
    assert vimtip.main(["--no-keybound-only"]) == 0


@pytest.mark.parametrize("value", ["0", "off", "false", "NO", " no "])
def test_environment_turns_keybound_only_off(
    ex_only_catalogue: Path,
    monkeypatch: pytest.MonkeyPatch,
    value: str,
) -> None:
    monkeypatch.setenv(vimtip.KEYBOUND_ONLY_ENV, value)
    assert vimtip.main([]) == 0


@pytest.mark.parametrize("value", ["1", "on", "True", "yes"])
def test_environment_turns_keybound_only_on(
    ex_only_catalogue: Path,
    monkeypatch: pytest.MonkeyPatch,
    value: str,
) -> None:
    monkeypatch.setenv(vimtip.KEYBOUND_ONLY_ENV, value)
    assert vimtip.main([]) == 1


def test_flag_overrides_environment(
    ex_only_catalogue: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(vimtip.KEYBOUND_ONLY_ENV, "off")
    assert vimtip.main(["--keybound-only"]) == 1

    monkeypatch.setenv(vimtip.KEYBOUND_ONLY_ENV, "on")
    assert vimtip.main(["--no-keybound-only"]) == 0


def test_empty_environment_value_uses_default(
    ex_only_catalogue: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(vimtip.KEYBOUND_ONLY_ENV, "  ")
    assert vimtip.main([]) == 1


def test_invalid_environment_value_is_reported(
    ex_only_catalogue: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv(vimtip.KEYBOUND_ONLY_ENV, "maybe")

    assert vimtip.main([]) == 1
    assert "VIMTIP_KEYBOUND_ONLY must be one of" in capsys.readouterr().err


def test_version_flag_reports_installed_version(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        vimtip.main(["--version"])

    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"vimtip {vimtip.installed_version()}\n"
