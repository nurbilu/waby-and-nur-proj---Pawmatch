"""PawMatch 4.1 | AI-assisted, offline acceptance tests. No window needed."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from unittest.mock import patch
import main
import view
import model as m
from data import create_pets
import algorithms as a
import controller as c


def profile(**changes):
    """Return a new reference profile with optional overrides."""
    return dict(dict(home="Apartment", kids=True, has_dog=False, has_cat=False,
                     first_time=True, activity_capacity=3, available_hours=2,
                     preferred_social=4, species="Dog", preferred_size="Medium"), **changes)


def rejects(function, *args):
    """Check for the expected boundary error, not arbitrary exceptions."""
    try:
        function(*args)
    except ValueError:
        return True
    return False


def sample(code, name, size, activity, care, social, species="Dog"):
    """Standalone test record, not derived from the demo gallery."""
    return dict(id=code, name=name, species=species, size=size, age_years=2,
                activity=activity, care_hours=care, social=social, status="Available",
                apartment_ok=True, kids_ok=True, dogs_ok=True, cats_ok=True,
                beginner_ok=True, bio="Fixture", portrait=(
                    "123456", "ABCDEF", "442233", "wide", "patch", 18, "776655"))


def fixture():
    """Return the four independent example dogs."""
    return [sample("D01", "Luna", "Medium", 3, 2, 4),
            sample("D02", "Milo", "Small", 4, 2, 4),
            sample("D03", "Berry", "Medium", 3, 1, 2),
            dict(sample("D04", "Sunny", "Medium", 3, 2, 4), kids_ok=False)]


def order(matches):
    return [(item["pet"]["id"], item["components"]["total"]) for item in matches]


def session(commands):
    """Return text and chart requests for scripted input, including early EOF."""
    output = StringIO()
    # A notebook can implement input() without reading sys.stdin.
    with patch("builtins.input", side_effect=commands + [EOFError]), redirect_stdout(output):
        with patch("view.draw_chart") as chart:
            main.main()
    return output.getvalue(), chart.call_args_list


def run_tests():
    """Run independent checks; raise immediately on any mismatch."""
    if not __debug__:
        raise RuntimeError("Run without -O: assertions must be enabled.")

    # R1 validate_profile
    p = profile()
    assert m.validate_profile(p) == {}
    assert len(m.validate_profile({})) == 10
    assert "home" in m.validate_profile(profile(home=""))
    assert "kids" in m.validate_profile(profile(kids=0))
    assert "has_cat" in m.validate_profile(profile(has_cat=None))
    assert "species" in m.validate_profile(profile(species="Rabbit"))
    assert "preferred_size" in m.validate_profile(profile(preferred_size="Tiny"))
    for key, upper in (("activity_capacity", 5), ("available_hours", 4), ("preferred_social", 5)):
        for bad in (0, upper + 1, True, False, 2.0, "2", None):
            assert key in m.validate_profile(profile(**{key: bad}))
    assert p == profile()

    # R2 create_pets / validate_pets
    pets = create_pets()
    assert len(pets) >= 12
    assert len({pet["id"] for pet in pets}) == len(pets)
    assert len({pet["portrait"] for pet in pets}) == len(pets)
    for species in ("Dog", "Cat"):
        assert sum(pet["species"] == species for pet in pets) >= 5
    assert m.validate_pets(pets) is None
    assert m.validate_pets([]) is None
    assert rejects(m.validate_pets, [pets[0], pets[0]])
    for field, value in (("id", ""), ("species", "Fox"), ("care_hours", True),
                         ("activity", 6), ("social", 0), ("kids_ok", 1), ("status", "Lost"),
                         ("age_years", -1), ("bio", ""), ("portrait", ())):
        assert rejects(m.validate_pets, [dict(pets[0], **{field: value})])

    # R7 create_state
    state = m.create_state()
    other = m.create_state()
    assert state["draft"] == {} and state["submitted"] is None
    assert state["screen"] == "home"
    for field in ("matches", "saved_ids", "compare_ids", "pets", "draft"):
        assert state[field] is not other[field]
    state["pets"][0]["name"] = "Changed"
    assert other["pets"][0]["name"] == "Luna"
    assert pets[0]["name"] == "Luna"

    # R5 get_pet_by_id
    assert m.get_pet_by_id(pets[::-1], "D01")["name"] == "Luna"
    assert m.get_pet_by_id([], "D01") is None
    assert m.get_pet_by_id(pets, "") is None

    # R5 toggle_saved
    assert not m.toggle_saved(other, "invalid")
    assert m.toggle_saved(other, "D01")
    assert other["saved_ids"] == ["D01"]
    assert state["saved_ids"] == []

    # R6 set_pet_status
    assert not m.set_pet_status(other, "invalid", "Available")
    assert not m.set_pet_status(other, "D01", "Lost")
    assert other["pets"][0]["status"] == "Available"
    assert m.set_pet_status(other, "D01", "Adopted")
    assert other["saved_ids"] == ["D01"]
    assert m.toggle_saved(other, "D01")
    assert other["saved_ids"] == []
    assert not m.toggle_saved(other, "D01")

    # R2 eligibility_reasons
    dogs = fixture()
    luna, milo, berry, sunny = dogs
    assert a.eligibility_reasons(p, luna) == []
    assert a.eligibility_reasons(p, sunny) == ["Children: no"]
    assert a.eligibility_reasons(p, dict(sunny, kids_ok=None)) == ["Children: unknown"]
    assert a.eligibility_reasons(p, dict(luna, dogs_ok=None, cats_ok=False)) == []
    assert a.eligibility_reasons(profile(has_dog=True, has_cat=True),
                                 dict(luna, dogs_ok=None, cats_ok=False)) == [
                                     "Resident dog: unknown", "Resident cat: no"]
    assert a.eligibility_reasons(p, dict(luna, apartment_ok=None, beginner_ok=False)) == [
        "Apartment: unknown", "First adoption: no"]
    assert a.eligibility_reasons(p, dict(luna, status="Adopted", species="Cat")) == [
        "Status: Adopted", "Species: Cat"]

    # R3 score_components: explicit expected contributions
    assert a.score_components(p, berry)["points"] == [40, 30, 10, 10]
    assert a.score_components(p, luna)["points"] == [40, 30, 20, 10]
    assert a.score_components(p, milo)["points"] == [30, 30, 20, 0]
    assert a.score_components(profile(preferred_social=2), luna)["total"] == 90
    for species in ("Dog", "Cat"):
        owner = profile(species=species)
        for level, hours, activity, care, total in (
                (2, 1, 40, 30, 100), (3, 2, 40, 30, 100), (4, 2, 30, 30, 90),
                (3, 3, 40, 20, 90), (5, 4, 20, 10, 60)):
            single = sample("X", "Sol", "Medium", level, hours, 4, species)
            assert a.eligibility_reasons(owner, single) == []
            assert a.score_components(owner, single)["points"] == [activity, care, 20, 10]
            assert order(a.rank_matches(owner, [single])[0]) == [("X", total)]
        low = profile(species=species, activity_capacity=1, available_hours=1)
        assert a.score_components(low, single)["points"] == [0, 0, 20, 10]
        assert order(a.rank_matches(low, [single])[0]) == [("X", 30)]
        for need, capacity, limit, maximum, index in (
                ("activity", "activity_capacity", 5, 40, 0),
                ("care_hours", "available_hours", 4, 30, 1)):
            previous = [-1] * limit
            for ability in range(1, limit + 1):
                row = []
                for demand in range(1, limit + 1):
                    score = a.score_components(dict(owner, **{capacity: ability}),
                                               dict(single, **{need: demand}))["points"][index]
                    assert 0 <= score <= maximum
                    assert score >= previous[demand - 1]
                    if demand <= ability:
                        assert score == maximum
                    row.append(score)
                assert row == sorted(row, reverse=True)
                previous = row

    # R2 R3 rank_matches
    original = deepcopy(dogs)
    expected = [("D01", 100), ("D03", 90), ("D02", 80)]
    matches, counts = a.rank_matches(p, dogs)
    assert order(matches) == expected
    assert counts == {"Children: no": 1}
    assert order(a.rank_matches(p, dogs[::-1])[0]) == expected
    assert order(a.rank_matches(p, [dict(luna, status="On hold"), milo, berry, sunny])[0]) == [
        ("D03", 90), ("D02", 80)]
    assert order(a.rank_matches(profile(preferred_size="Any"), dogs)[0]) == [
        ("D01", 100), ("D02", 90), ("D03", 90)]
    assert a.rank_matches(p, []) == ([], {})
    assert a.rank_matches(p, [dict(sunny, status="On hold")]) == (
        [], {"Status: On hold": 1, "Children: no": 1})
    assert order(a.rank_matches(p, dogs + [dict(luna, id="D05")])[0]) == [
        ("D01", 100), ("D05", 100), ("D03", 90)]
    assert dogs == original and p == profile()
    assert rejects(a.rank_matches, p, [luna, luna])
    for key, maximum in (("activity_capacity", 5), ("available_hours", 4), ("preferred_social", 5)):
        for value in (0, maximum + 1, True):
            assert rejects(a.rank_matches, dict(p, **{key: value}), [])
        missing = p.copy()
        del missing[key]
        assert rejects(a.rank_matches, missing, dogs)

    # R3 explain_match
    def evidence(owner, pet):
        return a.explain_match(owner, pet, a.score_components(owner, pet))

    assert evidence(p, luna)["question"].endswith("?")
    assert evidence(p, luna)["warnings"] == []
    assert "within your 2 h/day" in evidence(p, berry)["facts"][1]
    busy = dict(luna, activity=5, care_hours=3)
    assert evidence(p, busy)["warnings"] == [
        "Activity gap: 2 levels (-20).", "Care gap: 1 h/day (-10)."]
    assert "both" in evidence(p, busy)["question"]
    assert "Resident dog: unknown" in evidence(p, dict(luna, dogs_ok=None))["fit"]
    for hours, score, n in ((2, 90, 1), (3, 100, 0), (4, 100, 0)):
        owner = profile(available_hours=hours)
        pet = dict(luna, care_hours=3)
        assert a.score_components(owner, pet)["total"] == score
        assert len(evidence(owner, pet)["warnings"]) == n

    # R4 build_comparison
    rows = a.build_comparison(p, matches[0], matches[2])
    assert rows == [
        ["Activity", "3/5", "3/5", "4/5"], ["Care per day", "2 h", "2 h", "2 h"],
        ["Sociability", "4/5", "4/5", "4/5"], ["Size", "Medium", "Medium", "Small"],
        ["Apartment", "Required", "Yes", "Yes"], ["Children", "Required", "Yes", "Yes"],
        ["Resident dog", "Not required", "Yes", "Yes"],
        ["Resident cat", "Not required", "Yes", "Yes"],
        ["First adoption", "Required", "Yes", "Yes"],
        ["Activity points", "40", "40", "30"], ["Care points", "30", "30", "30"],
        ["Sociability points", "20", "20", "20"], ["Size points", "10", "10", "0"],
        ["Total points", "100", "100", "80"]]
    assert rejects(a.build_comparison, p, matches[0], matches[0])
    assert a.build_comparison(p, matches[2], matches[1])[1] == ["Care per day", "2 h", "2 h", "1 h"]
    assert dogs == original

    # R1 advance / edit_answers / go_back
    s = m.create_state()
    c.edit_answers(s)
    assert s["screen"] == "quiz" and s["step"] == 0
    s["draft"] = {"kids": False}
    assert set(c.advance(s)) == {"home", "has_cat", "has_dog", "first_time"}
    assert s["draft"] == {"kids": False} and s["step"] == 0
    s["draft"] = p.copy()
    assert c.advance(s) == {} and s["step"] == 1
    assert c.advance(s) == {} and s["step"] == 2
    c.go_back(s)
    assert s["step"] == 1 and s["draft"] == p
    c.edit_answers(s)
    assert s["step"] == 0 and s["draft"] == p
    c.go_back(s)
    assert s["screen"] == "home"
    c.go_back(s)
    assert s["screen"] == "home" and s["draft"] == p

    # R1 R7 submit_profile
    assert c.submit_profile(s, p) == {}
    assert order(s["matches"]) == expected
    assert s["submitted"] is not p and s["draft"] is not s["submitted"]
    c.edit_answers(s)
    assert s["submitted"] == p
    assert "kids" in c.submit_profile(s, profile(kids=None))
    assert s["draft"]["kids"] is None and s["submitted"] == p
    assert order(s["matches"]) == expected
    c.go_back(s)
    assert s["screen"] == "results"

    # R4 R5 navigate / save_or_remove
    assert not c.navigate(s, "details", "unknown")
    assert not c.navigate(s, "details", "D04")
    assert not c.navigate(s, "nonsense")
    assert c.navigate(s, "details", "D03")
    assert c.save_or_remove(s, "D03") == "" and s["saved_ids"] == ["D03"]
    assert c.save_or_remove(s, "D03") == "" and s["saved_ids"] == []
    assert c.save_or_remove(s, "missing") != ""
    c.go_back(s)
    assert s["screen"] == "results"

    # R4 toggle_compare / open_comparison
    assert c.open_comparison(s) != ""
    assert c.toggle_compare(s, "D04") != ""
    assert c.toggle_compare(s, "D01") == ""
    assert c.open_comparison(s) != ""
    assert c.toggle_compare(s, "D01") == "" and s["compare_ids"] == []
    c.toggle_compare(s, "D01")
    c.toggle_compare(s, "D02")
    assert "Remove" in c.toggle_compare(s, "D03")
    assert s["compare_ids"] == ["D01", "D02"]
    assert c.open_comparison(s) == "" and s["screen"] == "comparison"
    s["compare_ids"] = ["D01", "D01"]
    assert c.open_comparison(s) != ""

    # R6 search_pets
    before = deepcopy(s)
    assert c.search_pets(s, "  LuNa ") == [s["pets"][0]]
    assert c.search_pets(s, " d02 ")[0]["name"] == "Milo"
    assert c.search_pets(s, " ") == s["pets"]
    assert c.search_pets(s, "zzzz") == []
    assert s == before

    # R6 change_status / refresh_matches
    assert c.change_status(s, "D01", "On hold", False) == "" and s == before
    assert c.change_status(s, "D01", "Lost", True) and s == before
    assert c.change_status(s, "missing", "Adopted", True) and s == before
    s["compare_ids"] = ["D01", "D02"]
    assert c.change_status(s, "D01", "Adopted", True) == ""
    assert s["screen"] == "results" and s["compare_ids"] == ["D02"]
    assert order(s["matches"]) == [("D03", 90), ("D02", 80)]
    c.navigate(s, "details", "D02")
    c.change_status(s, "D02", "On hold", True)
    assert s["detail_id"] is None and s["screen"] == "results"
    assert s["compare_ids"] == [] and order(s["matches"]) == [("D03", 90)]
    c.change_status(s, "D03", "On hold", True)
    assert s["matches"] == []
    fresh = m.create_state()
    c.refresh_matches(fresh)
    assert fresh == m.create_state()

    # R7 reset_demo
    before = deepcopy(s)
    assert c.reset_demo(s, False) == "" and s == before
    assert c.reset_demo(s, True) == "" and s == fresh
    old_pets = s["pets"]
    assert c.reset_demo(s, True) == "" and s == fresh and s["pets"] is not old_pets

    # R1 review_answers / R4 match_for
    assert c.review_answers(p) == (
        "Apartment  |  Children: Yes  |  Dog: No  |  Cat: No  |  First time: Yes\n"
        "Activity: 3/5  |  Care: 2 h/day  |  Social: 4/5  |  Dog  |  Medium")
    assert c.review_answers({}).count("?") == 10
    assert "First time: No" in c.review_answers(profile(first_time=False))
    assert c.match_for(s, "D01") is None
    c.submit_profile(s, p)
    assert c.match_for(s, "D01")["components"]["total"] == 100
    assert c.match_for(s, "D04") is None

    # R8 Full acceptance sequence with real demo data and a stale draft
    demo = m.create_state()
    untouched = deepcopy(demo)
    assert c.submit_profile(demo, profile()) == {}
    assert order(demo["matches"]) == [("D01", 100), ("D03", 90), ("D02", 80)]
    assert c.save_or_remove(demo, "D01") == ""
    assert c.toggle_compare(demo, "D01") == ""
    assert c.toggle_compare(demo, "D02") == ""
    assert c.open_comparison(demo) == ""
    assert demo["compare_ids"] == ["D01", "D02"]
    assert c.navigate(demo, "shelter")
    demo["draft"]["species"] = "Cat"
    assert c.change_status(demo, "D01", "On hold", True) == ""
    assert order(demo["matches"]) == [("D03", 90), ("D02", 80)]
    assert demo["compare_ids"] == ["D02"]
    assert demo["saved_ids"] == ["D01"]
    assert m.get_pet_by_id(demo["pets"], "D01")["status"] == "On hold"
    assert c.navigate(demo, "saved")
    assert c.navigate(demo, "details", "D01")
    assert c.match_for(demo, "D01") is None
    assert c.toggle_compare(demo, "D01") != ""
    assert c.change_status(demo, "D01", "Available", True) == ""
    assert order(demo["matches"]) == expected
    assert c.submit_profile(demo, profile(preferred_size="Any")) == {}
    assert order(demo["matches"]) == [("D01", 100), ("D02", 90), ("D03", 90)]
    snapshot = deepcopy(demo)
    c.reset_demo(demo, False)
    assert demo == snapshot
    previous_lists = [demo[key] for key in ("pets", "matches", "saved_ids", "compare_ids")]
    c.reset_demo(demo, True)
    assert demo == untouched
    for key, old in zip(("pets", "matches", "saved_ids", "compare_ids"), previous_lists):
        assert demo[key] is not old

    # R2 R8 Missing irrelevant compatibility and empty-state recovery
    unrecorded = luna.copy()
    del unrecorded["dogs_ok"]
    assert order(a.rank_matches(p, [unrecorded])[0]) == [("D01", 100)]
    assert a.rank_matches(profile(has_dog=True), [unrecorded]) == ([], {"Resident dog: unknown": 1})
    assert c.submit_profile(demo, profile(species="Cat", has_dog=True, has_cat=True)) == {}
    assert demo["matches"] == []
    assert c.submit_profile(demo, profile(species="Either", has_dog=True, has_cat=True)) == {}
    assert order(demo["matches"]) == expected

    # R1 number / label / choose: check bounds BEFORE indexing CHOICES.
    assert view.number("0", 3) is None
    assert view.number(" 2 ", 3) == 2
    assert view.number("12", 12) == 12
    assert view.number("9" * 10000, 3) is None
    for bad in ("", " ", "x", "-1", "4", "1.5", "²", "+1", "01"):
        assert view.number(bad, 3) is None
    assert view.label(True) == "Yes"
    assert view.label(False) == "No"
    assert view.label(1) == "1"
    assert view.label("Medium") == "Medium"
    with patch("builtins.input", side_effect=["0", "", "-1", "2", "B", "1"]), redirect_stdout(StringIO()):
        assert view.choose("Children?", (True, False)) == 2
        assert view.choose("Home", ("House",)) is None
        assert view.choose("Home", ("House",)) == 1

    # R1 R7 main / questionnaire: no search, cancel, back, review, edit and EOF.
    text, charts = session(["2", "1", "B", "6"])
    assert "No previous search" in text
    assert "Search cancelled" in text and not charts
    assert "Goodbye" in text
    assert "Input ended" in session([])[0]
    assert "Input ended" in session(["1", "1"])[0]
    assert "Input ended" in session(["1", KeyboardInterrupt])[0]
    home = ["1", "1", "2", "2", "1"]
    answers = home + ["3", "2", "4", "1", "2"]
    search = ["1"] + answers + ["1"]
    text, charts = session(["1", "x", "0"] + home + ["B"] + answers + ["3", "6"])
    assert text.count("Choose a number") == 2
    assert "Children: Yes  |  Dog: No  |  Cat: No" in text
    assert "Review" in text and "Search cancelled" in text and not charts
    text, charts = session(search + ["3", "2", "B", "2", "B", "6"])
    luna_line = "1. D01 Luna (Dog) | 3 years | Medium | Available | 100/100 points"
    assert text.count(luna_line) == 2
    assert len(charts) == 2

    # R2 R3 R4 results / show_results / show_evidence / details / draw_chart inputs.
    text, charts = session(search + ["1", "3", "B", "B", "6"])
    assert "2. D03 Berry (Dog) | 7 years | Medium | Available | 90/100 points" in text
    assert "3. D02 Milo (Dog) | 2 years | Small | Available | 80/100 points" in text and "Sunny" not in text
    assert "Carries a soft toy on every walk and likes company while she naps." in text
    assert "Open a profile\n1. Luna (Dog) [D01]" in text
    assert "Activity gap: 1 level (-10)." in text and "Ask:" in text
    assert "Needs 1 h/day, within your 2 h/day." in text
    assert "Activity: 30/40" in text and "Size: 0/10" in text
    assert "Care: 30/30" in text and "Sociability: 20/20" in text
    assert len(charts) == 2
    dog_labels = ["Luna (Dog) [D01]", "Berry (Dog) [D03]", "Milo (Dog) [D02]"]
    assert charts[0].args[1:] == (dog_labels, [100, 90, 80], [100, 100, 100])
    assert charts[1].args[0] == "Milo (Dog) [D02] | Score breakdown"
    assert charts[1].args[1:] == (a.FEATURES, [30, 30, 20, 0], a.MAX_POINTS)
    empty = ["1", "1", "1", "1", "1", "1", "3", "2", "4", "2", "2", "1"]
    text, charts = session(empty + ["B", "6"])
    assert "No matches" in text and "Edit answers" in text
    assert "Resident dog: unknown" in text and "overlap" in text
    assert not charts
    text, charts = session(empty + ["3"] + answers + ["1", "B", "6"])
    assert len(charts) == 1 and "D01 Luna (Dog)" in text

    # R4 compare: invalid number, duplicate, valid pair and cancellation.
    text, charts = session(search + ["2", "9", "1", "1", "3", "B", "6"])
    assert "Choose a number" in text
    assert "Choose a different match" in text
    assert "Feature You / max Luna (Dog) [D01] Milo (Dog) [D02]" in " ".join(text.split())
    assert "Total points 100 100 80" in " ".join(text.split())
    assert "Total points" not in session(search + ["2", "1", "B", "B", "6"])[0]

    # R5 R6 R7 saved / show_pet / shelter / confirmed changes and reset.
    save = ["1", "1", "1", "B", "B"]
    hold = ["4", " luna ", "1", "2"]
    text, charts = session(search + save + hold + ["2", "2", "B", "6"])
    assert "Status unchanged" in text
    assert charts[-1].args[1] == dog_labels
    text, charts = session(search + save + hold + ["1", "3", "1", "1", "6"])
    assert "D01 Luna (Dog) - On hold" in text
    assert "Bookmark only" in text and "Removed from Saved" in text
    assert "No saved pets" in text and len(charts) == 2
    assert "D01 Luna (Dog) - Available" in text and "Children: Yes" in text
    assert "soft toy" in text and "Care: 2 h/day" in text
    text, charts = session(search + save + hold + ["1", "2", "2", "B", "B",
                           "4", "D01", "1", "1", "1", "5", "2", "3", "B",
                           "5", "1", "3", "2", "6"])
    assert "D01 Luna (Dog) - Available" in text
    assert charts[2].args[1] == ["Berry (Dog) [D03]", "Milo (Dog) [D02]"]
    assert "Reset cancelled" in text and "Demo reset" in text
    assert "D01 Luna (Dog) - Available | Current match" in text
    assert "Choose a number" not in text and "Input ended" not in text
    assert "No saved pets" in text and "No previous search" in text
    assert "No records found" in session(["4", "nobody", "6"])[0]
    assert "No saved pets" in session(["3", "6"])[0]
    text, charts = session(search + ["B"] + hold + ["1", "4", "D02", "1", "3", "1",
                            "2", "2", "B", "6"])
    assert charts[-1].args[1:] == (["Berry (Dog) [D03]"], [90], [100])
    assert "Two current matches are needed" in text
    assert "D02 Milo (Dog) - Adopted" in text
    assert "Input ended" not in text

    # R3 R4 pet_label: species is a fact, not a guess from the ID or the name.
    assert view.pet_label(luna) == "Luna (Dog)"
    assert view.pet_label(dict(luna, species="Cat")) == "Luna (Cat)"
    assert view.pet_label(dict(luna, id="X"), with_id=True) == "Luna (Dog) [X]"
    state = m.create_state()
    state["pets"] = fixture()
    long_name = "Two animals with the same very long name"
    state["pets"][0].update(name=long_name, age_years=0.5)
    state["pets"][2]["name"] = long_name
    c.submit_profile(state, p)
    output = StringIO()
    with redirect_stdout(output), patch("view.draw_chart") as chart:
        view.show_results(state)
        with patch("builtins.input", side_effect=["1", "2"]):
            view.compare(state)
    assert "0.5 years | Medium | Available" in output.getvalue()
    assert chart.call_args.args[1][:2] == [long_name + " (Dog) [D01]", long_name + " (Dog) [D03]"]
    assert f"{long_name} (Dog) [D01] {long_name} (Dog) [D03]" in output.getvalue()
    cats = ["1"] + home + ["3", "2", "4", "2", "2", "1"]
    either = ["1"] + home + ["3", "2", "4", "3", "2", "1"]
    text, charts = session(either + ["2", "1", "3", "B", "6"])
    assert "3. C01 Nori (Cat) | 4 years | Medium | Available | 85/100 points" in text
    assert charts[0].args[1] == ["Luna (Dog) [D01]", "Berry (Dog) [D03]", "Nori (Cat) [C01]"]
    assert "Feature You / max Luna (Dog) [D01] Nori (Cat) [C01]" in " ".join(text.split())
    assert text.count("3. Nori (Cat) [C01]") == 2

    # R2 R6 adoption_problem / adopt_pet: each rejection must preserve all state.
    state = m.create_state()
    original_state = deepcopy(state)
    assert "questionnaire" in c.adoption_problem(state, state["pets"][0])
    assert c.adopt_pet(state, "D01", True)[0] is False
    assert state == original_state
    c.submit_profile(state, p)
    assert c.adoption_problem(state, state["pets"][0]) == ""
    assert "Children: no" in c.adoption_problem(state, state["pets"][3])
    for key, reason in (("bad", "Unknown"), ("D04", "Children: no"), ("C01", "Species: Cat"),
                        ("D06", "On hold"), ("C06", "Adopted")):
        before = deepcopy(state)
        ok, message = c.adopt_pet(state, key, True)
        assert ok is False and reason in message
        assert state == before
    for answer in (False, None, 1, "yes"):
        before = deepcopy(state)
        assert c.adopt_pet(state, "D01", answer)[0] is False
        assert state == before
    assert c.adoption_problem(state, state["pets"][1]) == ""
    c.change_status(state, "D02", "On hold", True)
    before = deepcopy(state)
    assert c.adopt_pet(state, "D02", True)[0] is False
    assert state == before
    c.change_status(state, "D02", "Available", True)

    # R4-R7 Success refreshes once, prunes the comparison, and preserves saved IDs.
    c.save_or_remove(state, "D01")
    c.toggle_compare(state, "D01")
    c.toggle_compare(state, "D02")
    assert c.open_comparison(state) == ""
    expected_pets = deepcopy(state["pets"])
    expected_pets[0]["status"] = "Adopted"
    with patch("controller.refresh_matches", wraps=c.refresh_matches) as refresh:
        ok, message = c.adopt_pet(state, "D01", True)
    assert ok is True and "Luna (Dog) [D01]" in message and "Demo only" in message
    assert refresh.call_count == 1
    assert state["pets"] == expected_pets and state["submitted"] == p and state["draft"] == p
    assert order(state["matches"]) == [("D03", 90), ("D02", 80)]
    assert state["exclusion_counts"]["Status: Adopted"] == 2
    assert state["saved_ids"] == ["D01"] and state["compare_ids"] == ["D02"]
    assert state["screen"] == "results" and c.search_pets(state, "D01")[0]["status"] == "Adopted"
    before = deepcopy(state)
    assert c.adopt_pet(state, "D01", True)[0] is False
    assert state == before
    c.reset_demo(state, False)
    assert state == before
    c.reset_demo(state, True)
    assert state == original_state
    assert m.create_state() == original_state

    # R6 confirm_adoption: invalid input never confirms; both forms of cancel are no-ops.
    c.submit_profile(state, p)
    before = deepcopy(state)
    for commands in (["B"], ["2"], ["0", "", "yes", "3", "2"]):
        output = StringIO()
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            assert view.confirm_adoption(state, "D01") is False
        assert state == before
        assert "Adopt Luna (Dog) [D01] in this demo?" in output.getvalue()
        assert "No application" in output.getvalue()
    assert output.getvalue().count("Choose a number") == 4
    output = StringIO()
    with patch("builtins.input", side_effect=[]), redirect_stdout(output):
        assert not view.confirm_adoption(state, "D04")
        assert not view.confirm_adoption(state, "D06")
        assert not view.confirm_adoption(state, "bad")
        assert not view.confirm_adoption(m.create_state(), "D01")
    assert "Children: no" in output.getvalue() and "questionnaire" in output.getvalue()
    assert "Confirm adoption" not in output.getvalue() and state == before

    # R8 Results -> details -> save -> compare -> direct adoption -> new number 1.
    text, charts = session(search + ["1", "1", "1", "B", "2", "1", "3", "4", "1", "1",
                                    "1", "1", "B", "B", "3", "1", "B", "B",
                                    "4", "D01", "1", "B", "6"])
    assert "1. Details / Save / Adopt" in text and "4. Adopt a pet" in text
    assert "Adopt Luna (Dog) [D01] in this demo?" in text
    assert "Demo only: Luna (Dog) [D01] marked Adopted for this session." in text
    assert "1. D03 Berry (Dog) | 7 years" in text
    assert "Open a profile\n1. Berry (Dog) [D03]\n2. Milo (Dog) [D02]" in text
    assert [call.args[0] for call in charts] == [
        "Your shortlist", "Luna (Dog) [D01] | Score breakdown",
        "Your shortlist", "Berry (Dog) [D03] | Score breakdown"]
    assert charts[2].args[1] == dog_labels[1:]
    assert "D01 Luna (Dog) - Adopted | Bookmark only" in text
    assert "Inspect a pet\n1. D01 Luna (Dog) - Adopted" in text
    assert "Change Luna (Dog) [D01]" not in text
    assert "2. Adopt" not in text.split("D01 Luna (Dog) - Adopted | Bookmark only")[-1]
    assert text.endswith("Goodbye!\n") and "Input ended" not in text

    # R3 R5 R6 Saved -> cat details -> adoption, including a one-hour soft gap.
    text, charts = session(cats + save + ["3", "1", "2", "1", "B", "4", "C01", "1", "1", "2", "6"])
    assert charts[0].args[1] == ["Nori (Cat) [C01]", "Fig (Cat) [C02]"]
    assert charts[1].args[0] == "Nori (Cat) [C01] | Score breakdown"
    assert "C01 Nori (Cat) - Available | Current match" in text
    assert "Adopt Nori (Cat) [C01] in this demo?" in text
    assert "Warning: Care gap: 1 h/day (-10)." in text
    assert "Demo only: Nori (Cat) [C01] marked Adopted for this session." in text
    assert charts[-1].args[1] == ["Fig (Cat) [C02]"] and len(charts) == 4
    assert "Saved\n1. C01 Nori (Cat) - Adopted | Bookmark only" in text
    assert "Change Nori (Cat) [C01] to Available?" in text
    assert "Input ended" not in text and "Choose a number" not in text

    # R2 R5 R6 A saved animal outside the shortlist needs fresh checks and scores.
    state = m.create_state()
    c.submit_profile(state, profile(species="Cat"))
    c.save_or_remove(state, "C01")
    c.submit_profile(state, profile(species="Either", activity_capacity=1, available_hours=1))
    assert c.match_for(state, "C01") is None
    c.navigate(state, "saved")
    output = StringIO()
    with patch("builtins.input", side_effect=["2", "1"]), patch("view.draw_chart"), redirect_stdout(output):
        view.details(state, "C01")
    assert "65/100 points" in output.getvalue() and "85/100 points" not in output.getvalue()
    assert "Activity gap: 1 level" in output.getvalue() and "Care gap: 2 h/day" in output.getvalue()
    assert state["screen"] == "saved" and c.search_pets(state, "C01")[0]["status"] == "Adopted"
    text, charts = session(cats + save + search + ["B", "3", "1", "2", "B", "B", "6"])
    assert "Species: Cat" in text.split("Bookmark only. Not a current recommendation.")[-1]
    assert "Confirm adoption" not in text and "Input ended" not in text

    # R8 Replacement by the fourth pet; last adoption leaves no stale chart.
    text, charts = session(either + ["4", "1", "1", "1", "3", "B", "B", "6"])
    assert charts[1].args[1] == ["Berry (Dog) [D03]", "Nori (Cat) [C01]", "Fig (Cat) [C02]"]
    assert charts[2].args[0] == "Fig (Cat) [C02] | Score breakdown"
    text, charts = session(search + ["1", "3", "2", "1", "4", "1", "1", "4", "1", "1",
                                    "3"] + cats[1:] + ["B", "3", "6"])
    assert "Demo only: Milo (Dog) [D02] marked Adopted" in text
    assert text.count("Demo only:") == 3 and "No matches." in text
    assert [call.args[1] for call in charts] == [
        dog_labels, a.FEATURES, dog_labels[:2], [dog_labels[1]], ["Nori (Cat) [C01]", "Fig (Cat) [C02]"]]
    assert "No saved pets" in text and "Input ended" not in text
    assert "Choose a number" not in text and text.endswith("Goodbye!\n")
    print("4.1: identity, confirmation, adoption, refreshed choices and Saved OK")
    print("Menus: validation, review, evidence, charts, comparison, shelter and reset OK")
    print("R8: Luna 100, Berry 90, Milo 80 -> hold -> restore -> Any -> reset; empty recovery OK")
    print("All PawMatch checks passed.")


if __name__ == "__main__":
    run_tests()
