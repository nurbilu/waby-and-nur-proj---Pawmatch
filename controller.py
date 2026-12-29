"""AI-assisted PawMatch actions shared by the menus and offline tests."""
import algorithms as ranking
import model


def review_answers(draft):
    """Summarize the draft without inferring missing answers."""
    values = {key: draft.get(key, "?") for key in model.CHOICES}
    for key, value in values.items():
        if type(value) is bool:
            values[key] = "Yes" if value else "No"
    return ("{home}  |  Children: {kids}  |  Dog: {has_dog}  |  Cat: {has_cat}  |  First time: {first_time}\n"
            "Activity: {activity_capacity}/5  |  Care: {available_hours} h/day  |  "
            "Social: {preferred_social}/5  |  {species}  |  {preferred_size}").format(**values)


def edit_answers(state):
    """Start at the home questions without disturbing answers or results."""
    state.update(screen="quiz", step=0, detail_id=None)


def advance(state):
    """Return step errors; advance only if the current fields are valid."""
    fields = model.STEPS[state["step"]]
    errors = {k: v for k, v in model.validate_profile(state["draft"]).items() if k in fields}
    if not errors:
        state["step"] = min(state["step"] + 1, len(model.STEPS) - 1)
    return errors


def submit_profile(state, profile):
    """Save draft, return field errors and replace the last search only on success."""
    state["draft"] = dict(profile) if isinstance(profile, dict) else {}
    errors = model.validate_profile(state["draft"])
    if errors:
        for index, fields in enumerate(model.STEPS):
            if any(key in errors for key in fields):
                state.update(step=index, screen="quiz")
                break
        return errors
    state.update(submitted=state["draft"].copy(), screen="results", detail_id=None)
    refresh_matches(state)
    return {}


def match_for(state, pet_id):
    """Find a current recommendation, never a bookmark-only entry."""
    for result in state["matches"]:
        pet = result["pet"]
        if pet["id"] == pet_id and pet["status"] == "Available":
            return result
    return None


def navigate(state, screen, pet_id=None):
    """Return success for a valid route; remember the origin of a profile."""
    if screen == "details":
        if pet_id not in state["saved_ids"] and not match_for(state, pet_id):
            return False
        state["return_to"] = "saved" if state["screen"] == "saved" else "results"
    elif screen == "results":
        if state["submitted"] is None:
            return False
    elif screen not in ("home", "saved", "shelter"):
        return False
    state.update(screen=screen, detail_id=pet_id if screen == "details" else None)
    return True


def go_back(state):
    """Step back without discarding input; stay put on the home screen."""
    screen = state["screen"]
    if screen == "quiz" and state["step"] > 0:
        state["step"] -= 1
    elif screen == "details":
        navigate(state, state["return_to"])
    elif screen in ("results", "home") or state["submitted"] is None:
        navigate(state, "home")
    else:
        navigate(state, "results")


def refresh_matches(state):
    """Refresh from submitted values only; prune stale selections, not bookmarks."""
    if state["submitted"] is None:
        state["matches"], state["exclusion_counts"] = [], {}
    else:
        state["matches"], state["exclusion_counts"] = ranking.rank_matches(
            state["submitted"], state["pets"])
    state["compare_ids"] = [key for key in state["compare_ids"] if match_for(state, key)]
    if state["screen"] == "comparison" and len(state["compare_ids"]) != 2:
        go_back(state)
    if state["screen"] == "details" and not match_for(state, state["detail_id"]):
        go_back(state)


def save_or_remove(state, pet_id):
    """Toggle one bookmark; return a message if the operation was refused."""
    if not model.toggle_saved(state, pet_id):
        return "Choose an available pet or remove an existing bookmark."
    if state["detail_id"] == pet_id and not match_for(state, pet_id) and pet_id not in state["saved_ids"]:
        go_back(state)
    return ""


def toggle_compare(state, pet_id):
    """Toggle a current result; reject a third without changing the selection."""
    selected = state["compare_ids"]
    if not match_for(state, pet_id):
        return "Choose a current match."
    if pet_id in selected:
        selected.remove(pet_id)
        if state["screen"] == "comparison":
            go_back(state)
    elif len(selected) == 2:
        return "Remove a pet from comparison before adding another."
    else:
        selected.append(pet_id)
    return ""


def open_comparison(state):
    """Show two distinct current matches or return an actionable error."""
    ids = state["compare_ids"]
    if len(ids) != 2 or len(set(ids)) != 2 or not all(match_for(state, key) for key in ids):
        return "Select two different current matches."
    state.update(screen="comparison", detail_id=None)
    return ""


def search_pets(state, query):
    """Return name/ID substring matches, or all pets for a blank query."""
    query = query.strip().casefold()
    return [pet for pet in state["pets"]
            if query in pet["name"].casefold() or query in pet["id"].casefold()]


def change_status(state, pet_id, status, confirmed):
    """On confirmation change status and refresh once. Cancel is a no-op."""
    if confirmed is not True:
        return ""
    if not model.set_pet_status(state, pet_id, status):
        return "Select a known animal and status."
    refresh_matches(state)
    return ""


def pet_label(pet, with_id=False):
    """Format the recorded name and species; add the ID for unambiguous choices."""
    name = f"{pet['name']} ({pet['species']})"
    if with_id:
        name += f" [{pet['id']}]"
    return name


def adoption_problem(state, pet):
    """Return why this record cannot be adopted, or an empty string. Never mutate."""
    if pet is None:
        return "Unknown pet ID."
    profile = state["submitted"]
    if model.validate_profile(profile):
        return "Complete the questionnaire before adopting a pet in this demo."
    reasons = ranking.eligibility_reasons(profile, pet)
    if reasons:
        return "Cannot adopt in this demo: " + "; ".join(reasons)
    return ""


def adopt_pet(state, pet_id, confirmed):
    """Return (success, message) for a session-only adoption by stable ID.

    Only literal True can change the record. Recheck the current status and
    submitted profile, including for bookmarks outside the shortlist. Cancel,
    unknown IDs and failed requirements leave state untouched. Success marks
    this pet Adopted and refreshes matches and comparisons once, keeping saves.
    """
    if confirmed is not True:
        return False, "Adoption cancelled."
    pet = model.get_pet_by_id(state["pets"], pet_id)
    problem = adoption_problem(state, pet)
    if problem:
        return False, problem
    error = change_status(state, pet_id, "Adopted", True)
    if error:
        return False, error
    return True, (f"Demo only: {pet_label(pet, with_id=True)} marked Adopted for this session. "
                  "No application was sent. This is not a legal adoption.")


def reset_demo(state, confirmed):
    """Restore fresh data in place only after explicit confirmation."""
    if confirmed is True:
        fresh = model.create_state()
        state.clear()
        state.update(fresh)
    return ""
