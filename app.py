from flask import Flask, render_template, request, redirect, url_for, abort
import json, os, random

app = Flask(__name__)
FLASHCARDS_FILE = "flashcards.json"

def load_cards():
    if not os.path.exists(FLASHCARDS_FILE):
        save_cards([])
        return []
    with open(FLASHCARDS_FILE, "r") as f:
        data = json.load(f)
    # migrate old format
    changed = False
    for i, c in enumerate(data):
        if "id" not in c:
            c["id"] = i + 1; changed = True
        if "subject" not in c:
            c["subject"] = "General"; changed = True
    if changed:
        save_cards(data)
    return data

def save_cards(cards):
    with open(FLASHCARDS_FILE, "w") as f:
        json.dump(cards, f, indent=2)

def next_id(cards): return (max((c["id"] for c in cards), default=0) + 1)
def subjects(cards): return sorted(set(c.get("subject","General") for c in cards))

@app.route("/")
def home():
    cards = load_cards()
    subs = subjects(cards)
    counts = {s: sum(1 for c in cards if c["subject"] == s) for s in subs}
    total = len(cards)
    return render_template("home.html", subjects=subs, counts=counts, total=total)

@app.route("/add", methods=["GET", "POST"])
def add_flashcard():
    if request.method == "POST":
        front = request.form.get("front","").strip()
        back  = request.form.get("back","").strip()
        subject = (request.form.get("subject","") or "General").strip()
        if not front or not back:
            return redirect(url_for("add_flashcard"))
        cards = load_cards()
        cards.append({"id": next_id(cards), "subject": subject, "front": front, "back": back})
        save_cards(cards)
        return redirect(url_for("view_flashcard", subject=subject))
    # GET
    return render_template("add.html", subjects=subjects(load_cards()))

@app.route("/view")
def view_flashcard():
    subject = request.args.get("subject")  # optional
    cards = load_cards()
    filtered = [c for c in cards if (not subject or c["subject"] == subject)]
    return render_template("view.html",
                           flashcards=filtered,
                           subjects=subjects(cards),
                           current_subject=subject)

@app.route("/delete/<int:card_id>", methods=["POST"])
def delete_card(card_id):
    cards = load_cards()
    subj = None
    new_cards = []
    for c in cards:
        if c["id"] == card_id:
            subj = c["subject"]
            continue
        new_cards.append(c)
    if len(new_cards) == len(cards):
        abort(404)
    save_cards(new_cards)
    return redirect(url_for("view_flashcard", subject=subj) if subj else url_for("view_flashcard"))

@app.route("/quiz")
def quiz():
    subject = request.args.get("subject")
    cards = load_cards()
    if subject:
        cards = [c for c in cards if c["subject"] == subject]
    if not cards:
        return redirect(url_for("add_flashcard"))
    card = random.choice(cards)
    return render_template("quiz.html", card=card, current_subject=subject)
