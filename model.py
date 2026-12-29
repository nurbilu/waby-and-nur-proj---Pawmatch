"""AI-assisted in-memory state and boundary validation; independent of Kivy."""
from data import COMPATIBILITY, SIZES, SPECIES, STATUSES, create_pets

STEPS = (("home", "kids", "has_dog", "has_cat", "first_time"),
         ("activity_capacity", "available_hours", "preferred_social"),
         ("species", "preferred_size"))
CHOICES = {
    "home": ("Apartment", "House"), "kids": (True, False),
    "has_dog": (True, False), "has_cat": (True, False), "first_time": (True, False),
    "activity_capacity": (1, 2, 3, 4, 5), "available_hours": (1, 2, 3, 4),
    "preferred_social": (1, 2, 3, 4, 5),
    "species": SPECIES + ("Either",), "preferred_size": SIZES + ("Any",),
}


def validate_profile(profile):
    """Return a field-to-message dictionary without editing the answers."""
    errors = {}
    if not isinstance(profile, dict):
        profile = {}
    for key, options in CHOICES.items():
        value = profile.get(key)
        if type(value) is not type(options[0]) or value not in options:
            if type(options[0]) is bool:
                errors[key] = "Choose Yes or No."
            elif type(options[0]) is int:
                errors[key] = f"Choose a level from 1 to {options[-1]}."
            else:
                errors[key] = "Choose " + " / ".join(options) + "."
    return errors


def validate_pets(pets):
    """Raise ValueError for invalid or duplicate records; never change the list."""
    if not isinstance(pets, list):
        raise ValueError("Expected a list of pets.")
    seen = set()
    for pet in pets:
        if not isinstance(pet, dict):
            raise ValueError("Expected a pet record.")
        for key in ("id", "name", "bio"):
            if not isinstance(pet.get(key), str) or not pet[key].strip():
                raise ValueError(f"Missing {key}.")
        if pet["id"] in seen:
            raise ValueError("Duplicate pet ID.")
        seen.add(pet["id"])
        for key, options in (("species", SPECIES), ("size", SIZES), ("status", STATUSES)):
            if pet.get(key) not in options:
                raise ValueError(f"Invalid {key}.")
        for key, maximum in (("activity", 5), ("social", 5), ("care_hours", 4)):
            if type(pet.get(key)) is not int or not 1 <= pet[key] <= maximum:
                raise ValueError(f"Invalid {key}.")
        if type(pet.get("age_years")) not in (int, float) or not 0 <= pet["age_years"] < float("inf"):
            raise ValueError("Invalid age.")
        for key in COMPATIBILITY:
            if pet.get(key) is not None and type(pet[key]) is not bool:
                raise ValueError(f"Invalid {key}.")
        art = pet.get("portrait")
        if not isinstance(art, tuple) or len(art) != 7:
            raise ValueError("Invalid portrait.")
        background, coat, patch, ears, pattern, spacing, collar = art
        for color in (background, coat, patch, collar):
            if not isinstance(color, str) or len(color) != 6 or not all(c in "0123456789ABCDEFabcdef" for c in color):
                raise ValueError("Invalid portrait color.")
        if ears not in ("tall", "wide", "point", "round", "drop") or pattern not in ("blaze", "patch", "brows", "stripes"):
            raise ValueError("Invalid portrait shape.")
        if type(spacing) is not int or not 10 <= spacing <= 25:
            raise ValueError("Invalid eye spacing.")


def create_state():
    """Build a new empty session with independent records and lists."""
    pets = create_pets()
    validate_pets(pets)
    return dict(pets=pets, draft={}, submitted=None, matches=[], saved_ids=[],
                compare_ids=[], exclusion_counts={}, screen="home", step=0,
                detail_id=None, return_to="results")


def get_pet_by_id(pets, pet_id):
    """Return the original record or None without changing the collection."""
    for pet in pets:
        if pet["id"] == pet_id:
            return pet
    return None


def toggle_saved(state, pet_id):
    """Toggle a bookmark; only available pets can be added. Return success."""
    pet = get_pet_by_id(state["pets"], pet_id)
    if pet is None:
        return False
    saved = state["saved_ids"]
    if pet_id in saved:
        saved.remove(pet_id)
    elif pet["status"] == "Available":
        saved.append(pet_id)
    else:
        return False
    return True


def set_pet_status(state, pet_id, status):
    """Change one known pet's status, returning False on invalid input."""
    pet = get_pet_by_id(state["pets"], pet_id)
    if pet is None or status not in STATUSES:
        return False
    pet["status"] = status
    return True
