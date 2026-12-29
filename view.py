"""PawMatch 4.1 | AI-assisted text menus and two static chart summaries."""
from textwrap import fill

import algorithms
import controller
import model
from controller import pet_label
from data import STATUSES

QUESTIONS = {
    "home": "Where do you live?",
    "kids": "Children at home?",
    "has_dog": "A dog at home?",
    "has_cat": "A cat at home?",
    "first_time": "First time adopting?",
    "activity_capacity": "Maximum activity you can support (1 calm to 5 very active)",
    "available_hours": "Daily care in hours (1 hour to 4 hours per day)",
    "preferred_social": "Preferred sociability (1 independent to 5 loves company)",
    "species": "Who would you like to meet?",
    "preferred_size": "Preferred size (not a requirement)",
}


def number(raw, count):
    """Return a menu number or None; do not convert unbounded text."""
    digits = raw.strip()
    if len(digits) > len(str(count)) or not digits.isdecimal():
        return None
    value = int(digits)
    if 1 <= value <= count and str(value) == digits:
        return value
    return None


def label(value):
    """Display a typed choice without treating 1 as True or 0 as False."""
    if type(value) is bool:
        return "Yes" if value else "No"
    return str(value)


def choose(title, options, back="Back"):
    """Ask for a 1-based choice from nonempty options, or return None for B."""
    print("\n" + title)
    for position, value in enumerate(options, 1):
        print(f"{position}. {label(value)}")
    if back:
        print("B. " + back)
    while True:
        raw = input("> ").strip()
        if back and raw.lower() == "b":
            return None
        selection = number(raw, len(options))
        if selection is not None:
            return selection
        print(f"Choose a number from 1 to {len(options)}.")


def questionnaire(state):
    """Edit the draft one group at a time. Only a reviewed submission replaces results."""
    titles = ("Home", "Routine", "Preferences")
    step = state["step"]
    print(f"\nStep {step + 1} of 3: {titles[step]}")
    for field in model.STEPS[step]:
        options = model.CHOICES[field]
        question = QUESTIONS[field]
        if field in state["draft"]:
            question += " | Current: " + label(state["draft"][field])
        choice = choose(question, options, "Previous step" if step else "Cancel search")
        if choice is None:
            if step:
                controller.go_back(state)
            else:
                controller.navigate(state, "home")
                print("Search cancelled.")
            return
        state["draft"][field] = options[choice - 1]
    if step < len(model.STEPS) - 1:
        controller.advance(state)
        return
    print("\nReview your answers")
    print(controller.review_answers(state["draft"]))
    action = choose("Search", ("Find my matches", "Edit from start", "Cancel"), "Redo preferences")
    if action == 1:
        errors = controller.submit_profile(state, state["draft"])
        for field, message in errors.items():
            print(QUESTIONS[field], message)
    elif action == 2:
        controller.edit_answers(state)
    elif action == 3:
        controller.navigate(state, "home")
        print("Search cancelled.")


def show_evidence(state, item):
    """Print the existing evidence for one result, including every overage."""
    info = algorithms.explain_match(state["submitted"], item["pet"], item["components"])
    for fact in info["facts"]:
        print("  " + fact)
    for warning in info["warnings"]:
        print("  Warning: " + warning)
    print("  Ask: " + info["question"])


def draw_chart(title, labels, points, limits):
    """Show parallel rows on one scale, top rank first. Always close our chart."""
    if not labels:
        return
    cream, plum = "#FFF8ED", "#30223F"
    colors = ("#6341C6", "#FF806E", "#A6E8CC", "#A9DAFF")
    names = [fill(name, 21) for name in labels]
    extra_lines = sum(name.count("\n") for name in names)
    positions = list(range(len(names)))[::-1]
    scale = max(limits)
    try:
        import matplotlib.pyplot as plt

        height = 1.7 + 0.72 * len(names) + 0.18 * extra_lines
        plt.figure(figsize=(8, height), facecolor=cream)
    except (ImportError, RuntimeError, OSError):
        print("Chart unavailable. Use the text scores above.")
        return
    try:
        plt.box(False)
        plt.barh(positions, limits, height=0.62, color="#EDE5DB")
        plt.barh(positions, points, height=0.62, color=colors)
        plt.yticks(positions, names, color=plum, fontsize=11, weight="bold")
        plt.ylim(-0.5, len(names) - 0.5)
        plt.xlim(0, scale)
        plt.xticks(range(0, scale + 1, 20 if scale == 100 else 10), color=plum)
        plt.tick_params(length=0, pad=8)
        for y, score, limit in zip(positions, points, limits):
            inside = score >= scale * 0.75
            x = score - scale * 0.025 if inside else score + scale * 0.025
            ink = "white" if inside and y == positions[0] else plum
            plt.text(x, y, f"{score}/{limit}", color=ink, weight="bold",
                     ha="right" if inside else "left", va="center", fontsize=11)
        plt.title(fill("PawMatch  /  " + title, 48), loc="left", color=plum, weight="bold", pad=16)
        plt.xlabel("Points", color=plum)
        plt.tight_layout(pad=1.5)
        print("If a plot window opens, close it to return to the menu.")
        plt.show()
    except (ImportError, RuntimeError, OSError):
        print("Chart unavailable. Use the text scores above.")
    finally:
        plt.close()


def show_results(state):
    """Report current matches and overlapping exclusions; skip empty plots."""
    names = []
    scores = []
    print("\nYour shortlist")
    for rank, item in enumerate(state["matches"], 1):
        pet = item["pet"]
        score = item["components"]["total"]
        years = "year" if pet["age_years"] == 1 else "years"
        print(f"\n{rank}. {pet['id']} {pet_label(pet)} | {pet['age_years']} {years} | "
              f"{pet['size']} | {pet['status']} | {score}/100 points")
        print("  " + pet["bio"])
        show_evidence(state, item)
        names.append(pet_label(pet, with_id=True))
        scores.append(score)
    if not names:
        print("No matches. Review your species preference or check availability later.")
        print("Keep your household answers accurate.")
    if state["exclusion_counts"]:
        print("\nExclusion reasons (counts can overlap):")
        for reason, count in state["exclusion_counts"].items():
            print(f"  {reason}: {count}")
    if names:
        draw_chart("Your shortlist", names, scores, [100] * len(names))


def results(state):
    """Offer actions on the displayed list; invalid selections do not redraw it."""
    show_results(state)
    while state["screen"] == "results":
        options = ["Details / Save / Adopt", "Compare two", "Edit answers"]
        if state["matches"]:
            options.append("Adopt a pet")
        action = choose("Results", options, "Home")
        if action is None:
            controller.go_back(state)
        elif action == 3:
            controller.edit_answers(state)
        elif action == 2:
            compare(state)
        elif state["matches"]:
            # After an adoption, both the labels and their IDs must use the new ranking.
            pets = [item["pet"] for item in state["matches"]]
            names = [pet_label(pet, with_id=True) for pet in pets]
            title = "Open a profile" if action == 1 else "Adopt a pet"
            choice = choose(title, names)
            if choice is not None:
                pet_id = pets[choice - 1]["id"]
                if action == 1:
                    details(state, pet_id)
                else:
                    confirm_adoption(state, pet_id)
        else:
            print("No profiles to open. Choose Edit answers.")


def show_pet(pet):
    """Print a record without assuming compatibility from missing facts."""
    print(f"\n{pet['id']} {pet_label(pet)} - {pet['status']}")
    years = "year" if pet["age_years"] == 1 else "years"
    print(f"{pet['age_years']} {years} | {pet['size']}")
    print(pet["bio"])
    print(f"Activity: {pet['activity']}/5 | Care: {pet['care_hours']} h/day | Social: {pet['social']}/5")
    for name, _, _, field in algorithms.RULES:
        print(name + ": " + algorithms.compatibility(pet.get(field)))


def confirm_adoption(state, pet_id):
    """Preview one pet and return True only after a confirmed demo status change."""
    pet = model.get_pet_by_id(state["pets"], pet_id)
    problem = controller.adoption_problem(state, pet)
    if problem:
        print(problem)
        return False

    # Details already printed the full record and any current score.
    in_details = state["detail_id"] == pet_id
    if not in_details:
        show_pet(pet)
    item = controller.match_for(state, pet_id)
    if item is None:
        scores = algorithms.score_components(state["submitted"], pet)
        item = {"pet": pet, "components": scores}
        print(f"Outside the shortlist. Current profile score: {scores['total']}/100 points")
        show_evidence(state, item)
    elif not in_details:
        print(f"Current match: {item['components']['total']}/100 points")
        show_evidence(state, item)

    print("Demo only. This marks the pet Adopted for this session.")
    print("No application is sent and no legal adoption takes place.")
    answer = choose(f"Adopt {pet_label(pet, with_id=True)} in this demo?",
                    ("Confirm adoption", "Cancel"))
    success, message = controller.adopt_pet(state, pet_id, answer == 1)
    print(message)
    if success:
        show_results(state)
    return success


def details(state, pet_id):
    """Show a profile, toggle its bookmark or preview a simulated adoption."""
    if not controller.navigate(state, "details", pet_id):
        print("Profile not available.")
        return
    pet = model.get_pet_by_id(state["pets"], pet_id)
    show_pet(pet)
    item = controller.match_for(state, pet_id)
    if item:
        scores = item["components"]
        print(f"Current match: {scores['total']}/100 points")
        print(controller.review_answers(state["submitted"]))
        show_evidence(state, item)
        for feature, points, limit in zip(algorithms.FEATURES, scores["points"], algorithms.MAX_POINTS):
            print(f"{feature}: {points}/{limit}")
        draw_chart(pet_label(pet, with_id=True) + " | Score breakdown", algorithms.FEATURES,
                   scores["points"], algorithms.MAX_POINTS)
    else:
        print("Bookmark only. Not a current recommendation.")
    while state["screen"] == "details":
        saved_now = pet_id in state["saved_ids"]
        options = ["Remove from Saved" if saved_now else "Save"]
        if pet["status"] == "Available":
            options.append("Adopt this pet")
        action = choose("Profile actions", options)
        if action is None:
            controller.go_back(state)
        elif action == 2:
            confirm_adoption(state, pet_id)
        else:
            error = controller.save_or_remove(state, pet_id)
            if error:
                print(error)
            else:
                print("Removed from Saved." if saved_now else "Saved.")


def compare(state):
    """Commit two different current IDs only after both selections succeed."""
    pets = [item["pet"] for item in state["matches"]]
    if len(pets) < 2:
        print("Two current matches are needed for comparison.")
        return
    names = [pet_label(pet, with_id=True) for pet in pets]
    first = choose("First match", names)
    if first is None:
        return
    second = choose("Second match", names)
    while second == first:
        second = choose("Choose a different match", names)
    if second is None:
        return
    for key in state["compare_ids"].copy():
        controller.toggle_compare(state, key)
    for choice in (first, second):
        controller.toggle_compare(state, pets[choice - 1]["id"])
    error = controller.open_comparison(state)
    if error:
        print(error)
        return
    left, right = [controller.match_for(state, key) for key in state["compare_ids"]]
    rows = algorithms.build_comparison(state["submitted"], left, right)
    header = ["Feature", "You / max", names[first - 1], names[second - 1]]
    left_width = max(15, len(header[2]))
    for feature, owner, a, b in [header] + rows:
        print(f"{feature:<21} {owner:<15} {a:<{left_width}} {b}")
    for item in (left, right):
        print(pet_label(item["pet"], with_id=True))
        show_evidence(state, item)
    controller.go_back(state)


def saved(state):
    """Look up current status by ID, including bookmarks no longer recommended."""
    while state["saved_ids"]:
        entries = []
        for key in state["saved_ids"]:
            pet = model.get_pet_by_id(state["pets"], key)
            note = "Current match" if controller.match_for(state, key) else "Bookmark only"
            entries.append(f"{key} {pet_label(pet)} - {pet['status']} | {note}")
        choice = choose("Saved", entries, "Home")
        if choice is None:
            break
        details(state, state["saved_ids"][choice - 1])
    if not state["saved_ids"]:
        print("No saved pets.")
    controller.navigate(state, "home")


def shelter(state):
    """Search, inspect and confirm one local status change; cancellation is read-only."""
    query = input("\nShelter Demo | Name or ID (blank: all, /back: Home): ")
    if query.strip().lower() == "/back":
        return
    pets = controller.search_pets(state, query)
    if not pets:
        print("No records found.")
        return
    entries = [f"{pet['id']} {pet_label(pet)} - {pet['status']}" for pet in pets]
    choice = choose("Inspect a pet", entries, "Home")
    if choice is None:
        return
    pet = pets[choice - 1]
    show_pet(pet)
    name = pet_label(pet, with_id=True)
    status = choose(f"New status for {name}", STATUSES, "Cancel")
    if status is None:
        return
    target = STATUSES[status - 1]
    confirm = choose(f"Change {name} to {target}?", ("Confirm", "Cancel"))
    error = controller.change_status(state, pet["id"], target, confirm == 1)
    if error or confirm != 1:
        print(error or "Status unchanged.")
        return
    print(f"{pet['id']} {pet_label(pet)} - {pet['status']}")
    if state["submitted"] is not None:
        print("Updated recommendations:")
        if not state["matches"]:
            print("No matches.")
        for item in state["matches"]:
            print(pet_label(item["pet"], with_id=True), item["components"]["total"], "points")
