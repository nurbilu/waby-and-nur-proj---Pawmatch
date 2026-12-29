"""PawMatch 4.1 | Authors: __________ / __________ | AI-assisted study prototype.
Python 3.10+ in a terminal or Colab: python -m pip install -r requirements.txt
Local: python tests.py, then python main.py. See README.md for the inline launcher.
"""
import controller
import model
import view


def main():
    """Run one in-memory session until Exit, EOF or an interrupt."""
    state = model.create_state()
    menu = ("Find / edit matches", "Last results", "Saved", "Shelter Demo", "Reset Demo", "Exit")
    print("PawMatch | Who fits your everyday?")
    print("Fictional profiles. Points are not a prediction or an adoption decision.")
    print("Adoption is simulated for this session only.")
    try:
        while True:
            if state["screen"] == "quiz":
                view.questionnaire(state)
            elif state["screen"] == "results":
                view.results(state)
            elif state["screen"] == "saved":
                view.saved(state)
            elif state["screen"] == "shelter":
                view.shelter(state)
                controller.navigate(state, "home")
            else:
                choice = view.choose("Home", menu, back=None)
                if choice == 1:
                    controller.edit_answers(state)
                elif choice == 2:
                    if not controller.navigate(state, "results"):
                        print("No previous search. Choose Find / edit matches first.")
                elif choice == 3:
                    controller.navigate(state, "saved")
                elif choice == 4:
                    controller.navigate(state, "shelter")
                elif choice == 5:
                    answer = view.choose("Clear all answers and restore all pets?", ("Reset", "Cancel"))
                    controller.reset_demo(state, answer == 1)
                    print("Demo reset." if answer == 1 else "Reset cancelled.")
                elif choice == 6:
                    break
    except (EOFError, KeyboardInterrupt):
        print("\nInput ended.")
    print("Goodbye!")


if __name__ == "__main__":
    main()
