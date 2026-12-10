from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import qrcode
import io
import base64

app = Flask(__name__)
app.config["SECRET_KEY"] = "christmas-quiz-2026"
socketio = SocketIO(app, cors_allowed_origins="*")

MAX_TEAMS = 6

QUESTIONS = {
    "Science": [
        {"points": 10, "q": "What is the chemical formula of water?", "options": ["CO2", "H2O", "O2", "NaCl"], "correct": "B"},
        {"points": 20, "q": "Which planet is known as the Red Planet?", "options": ["Venus", "Jupiter", "Mars", "Mercury"], "correct": "C"},
        {"points": 30, "q": "What is the chemical symbol for gold?", "options": ["Au", "Ag", "Fe", "Go"], "correct": "A"},
        {"points": 40, "q": "What is the shape of a DNA molecule commonly called?", "options": ["Single strand", "Triple helix", "Circular loop", "Double helix"], "correct": "D"},
        {"points": 50, "q": "Approximately how fast does light travel in a vacuum?", "options": ["150,000 km/s", "300,000 km/s", "500,000 km/s", "1,000,000 km/s"], "correct": "B"}
    ],
    "Swiss Geography & Culture": [
        {"points": 10, "q": "What is the federal city of Switzerland?", "options": ["Bern", "Zurich", "Geneva", "Basel"], "correct": "A"},
        {"points": 20, "q": "How many national languages does Switzerland have?", "options": ["Two", "Three", "Four", "Five"], "correct": "C"},
        {"points": 30, "q": "Which is the largest lake located entirely within Switzerland?", "options": ["Lake Geneva", "Lake Neuchatel", "Lake Constance", "Lake Maggiore"], "correct": "B"},
        {"points": 40, "q": "Which famous mountain lies on the Swiss-Italian border?", "options": ["Jungfrau", "Eiger", "Pilatus", "Matterhorn"], "correct": "D"},
        {"points": 50, "q": "Which major European river flows through Basel and eventually reaches the North Sea?", "options": ["Rhine", "Rhone", "Danube", "Po"], "correct": "A"}
    ],
    "Sports": [
        {"points": 10, "q": "In tennis, what does the term 'love' mean?", "options": ["Advantage", "A tie", "Zero", "Match point"], "correct": "C"},
        {"points": 20, "q": "How many players from one team are on the field in football (soccer)?", "options": ["Eleven", "Ten", "Nine", "Twelve"], "correct": "A"},
        {"points": 30, "q": "What is the playing surface traditionally used at Wimbledon?", "options": ["Clay", "Grass", "Hard court", "Carpet"], "correct": "B"},
        {"points": 40, "q": "What is the official distance of a marathon?", "options": ["40 km", "41.5 km", "43 km", "42.195 km"], "correct": "D"},
        {"points": 50, "q": "In which year was the first Tour de France held?", "options": ["1903", "1910", "1896", "1924"], "correct": "A"}
    ],
    "Food Culture": [
        {"points": 10, "q": "Sushi is traditionally associated with which country?", "options": ["China", "Japan", "Thailand", "South Korea"], "correct": "B"},
        {"points": 20, "q": "What is the main ingredient of hummus?", "options": ["Lentils", "White beans", "Chickpeas", "Peas"], "correct": "C"},
        {"points": 30, "q": "Which cheese-based dish is particularly associated with Switzerland?", "options": ["Raclette", "Paella", "Goulash", "Risotto"], "correct": "A"},
        {"points": 40, "q": "Paella originated in which country?", "options": ["Italy", "Portugal", "France", "Spain"], "correct": "D"},
        {"points": 50, "q": "What is the main ingredient used to make traditional miso paste?", "options": ["Rice", "Soybeans", "Barley", "Chickpeas"], "correct": "B"}
    ],
    "Pop Culture": [
        {"points": 10, "q": "Who wrote the Harry Potter book series?", "options": ["J. R. R. Tolkien", "Suzanne Collins", "J. K. Rowling", "Stephen King"], "correct": "C"},
        {"points": 20, "q": "In which fictional town do The Simpsons live?", "options": ["Quahog", "Springfield", "South Park", "Riverdale"], "correct": "B"},
        {"points": 30, "q": "What is the name of the coffee shop in Friends?", "options": ["Central Perk", "MacLaren's Pub", "Monk's Cafe", "The Peach Pit"], "correct": "A"},
        {"points": 40, "q": "Who directed the movie Avatar (2009)?", "options": ["Steven Spielberg", "Peter Jackson", "Ridley Scott", "James Cameron"], "correct": "D"},
        {"points": 50, "q": "Which band released the song Bohemian Rhapsody?", "options": ["The Beatles", "Queen", "The Rolling Stones", "Pink Floyd"], "correct": "B"}
    ]
}

teams = []
used_questions = set()
turn_number = 0
game_started = False
host_sid = None
phase = "waiting"
current_question = None
active_team = None
stealing_team = None
time_left = 0
timer_id = 0
steal_round = 0
steal_attempted_sids = set()


def public_state():
    available = {}
    for category, questions in QUESTIONS.items():
        available[category] = [
            q["points"] for i, q in enumerate(questions)
            if f"{category}:{i}" not in used_questions
        ]

    return {
        "teams": [{"name": t["name"], "score": t["score"]} for t in teams],
        "phase": phase,
        "game_started": game_started,
        "active_team": active_team["name"] if active_team else None,
        "stealing_team": stealing_team["name"] if stealing_team else None,
        "question": ({
            "category": current_question["category"],
            "points": current_question["points"],
            "q": current_question["q"],
            "options": current_question["options"]
        } if current_question else None),
        "available": available,
        "time_left": time_left,
        "turn_number": turn_number,
        "steal_round": steal_round,
        "steal_attempted_teams": [
            t["name"] for t in teams if t["sid"] in steal_attempted_sids
        ]
    }


def broadcast_state():
    socketio.emit("game_state", public_state())


def send_host_question():
    if host_sid and current_question:
        socketio.emit("host_question", {
            "category": current_question["category"],
            "points": current_question["points"],
            "q": current_question["q"],
            "options": current_question["options"],
            "correct": current_question["correct"]
        }, to=host_sid)


def start_timer(seconds, expected_phase):
    global timer_id, time_left
    timer_id += 1
    this_timer = timer_id
    time_left = seconds
    broadcast_state()

    def countdown():
        global time_left
        while time_left > 0:
            socketio.sleep(1)
            if timer_id != this_timer or phase != expected_phase:
                return
            time_left -= 1
            broadcast_state()

        if timer_id == this_timer and phase == expected_phase:
            if expected_phase == "answering":
                socketio.emit("round_result", {
                    "message": "TIME'S UP! Other teams can steal.",
                    "event": "timeout",
                    "stage": "main"
                })
                begin_steal()

            elif expected_phase == "steal":
                # No team buzzed in during this steal window.
                finish_question()

            elif expected_phase == "steal_answering":
                # A team buzzed in but did not give an answer in time.
                if steal_round == 1:
                    socketio.emit("round_result", {
                        "message": f"TIME'S UP! {stealing_team['name']} missed the first steal. One final steal is available.",
                        "event": "timeout",
                        "stage": "steal1",
                        "is_correct": False
                    })
                    open_steal_round(2)
                else:
                    socketio.emit("round_result", {
                        "message": f"TIME'S UP! {stealing_team['name']} missed the final steal.",
                        "event": "timeout",
                        "stage": "steal2",
                        "is_correct": False,
                        "correct": current_question["correct"]
                    })
                    finish_question()

    socketio.start_background_task(countdown)


def open_steal_round(round_number):
    global phase, stealing_team, steal_round

    steal_round = round_number
    stealing_team = None

    eligible_teams = [
        team for team in teams
        if team["sid"] != active_team["sid"]
        and team["sid"] not in steal_attempted_sids
    ]

    if not eligible_teams:
        finish_question()
        return

    phase = "steal"
    broadcast_state()
    start_timer(10, "steal")


def begin_steal():
    global steal_attempted_sids

    if phase != "answering":
        return

    # The active team is excluded separately; only actual steal attempts go here.
    steal_attempted_sids = set()
    open_steal_round(1)


def finish_question():
    global phase, current_question, active_team, stealing_team
    global turn_number, time_left, steal_round, steal_attempted_sids

    phase = "between_turns"
    current_question = None
    active_team = None
    stealing_team = None
    time_left = 0
    steal_round = 0
    steal_attempted_sids = set()
    turn_number += 1

    if len(used_questions) >= 25:
        phase = "finished"
    elif not teams:
        phase = "waiting"

    broadcast_state()


def start_next_turn():
    global active_team, phase

    if len(used_questions) >= 25:
        phase = "finished"
        broadcast_state()
        return

    if not teams:
        phase = "waiting"
        broadcast_state()
        return

    active_team = teams[turn_number % len(teams)]
    phase = "selecting"
    broadcast_state()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/join")
def join():
    return render_template("join.html")


@app.route("/qr")
def qr():
    join_url = request.host_url.rstrip("/") + "/join"
    img = qrcode.make(join_url)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return {"qr": f"data:image/png;base64,{encoded}", "url": join_url}


@socketio.on("host_connect")
def host_connect():
    global host_sid
    host_sid = request.sid
    emit("game_state", public_state())
    if current_question:
        send_host_question()


@socketio.on("join_team")
def join_team(data):
    name = data.get("name", "").strip()

    if not name:
        emit("join_error", {"message": "Please enter a team name."})
        return

    if game_started:
        emit("join_error", {"message": "The game has already started."})
        return

    if len(teams) >= MAX_TEAMS:
        emit("join_error", {"message": "The game already has six teams."})
        return

    if any(t["name"].lower() == name.lower() for t in teams):
        emit("join_error", {"message": "This team name is already taken."})
        return

    team = {"sid": request.sid, "name": name, "score": 0}
    teams.append(team)

    emit("join_success", {"name": name})
    broadcast_state()


@socketio.on("host_start")
def host_start():
    global game_started, turn_number, phase

    if request.sid != host_sid:
        return
    if len(teams) < 2 or game_started:
        return

    game_started = True
    turn_number = 0
    phase = "selecting"
    start_next_turn()


@socketio.on("select_question")
def select_question(data):
    global current_question, phase

    if phase != "selecting" or not active_team:
        return
    if request.sid != active_team["sid"]:
        emit("team_message", {"message": "It is not your team's turn."})
        return

    category = data.get("category")
    points = data.get("points")

    if category not in QUESTIONS:
        return

    selected = None
    selected_id = None

    for i, q in enumerate(QUESTIONS[category]):
        qid = f"{category}:{i}"
        if q["points"] == points and qid not in used_questions:
            selected = q
            selected_id = qid
            break

    if not selected:
        emit("team_message", {"message": "That question is no longer available."})
        return

    used_questions.add(selected_id)
    current_question = dict(selected)
    current_question["category"] = category
    phase = "answering"

    broadcast_state()
    send_host_question()
    start_timer(20, "answering")


@socketio.on("host_answer")
def host_answer(data):
    if request.sid != host_sid or not current_question:
        return

    if phase not in ("answering", "steal_answering"):
        return

    chosen = data.get("option")

    if chosen not in ("A", "B", "C", "D"):
        return

    correct = current_question["correct"]
    is_correct = chosen == correct

    if phase == "answering":
        if is_correct:
            active_team["score"] += current_question["points"]

            socketio.emit("round_result", {
                "message": f"CORRECT! {active_team['name']} scored {current_question['points']} points!",
                "chosen": chosen,
                "correct": correct,
                "is_correct": True,
                "stage": "main"
            })
            finish_question()

        else:
            socketio.emit("round_result", {
                "message": "WRONG ANSWER! Other teams can steal.",
                "chosen": chosen,
                "correct": correct,
                "is_correct": False,
                "stage": "main"
            })
            begin_steal()

    elif phase == "steal_answering":
        if steal_round == 1:
            if is_correct:
                stolen_points = current_question["points"] // 2
                stealing_team["score"] += stolen_points

                socketio.emit("round_result", {
                    "message": f"CORRECT FIRST STEAL! {stealing_team['name']} scored {stolen_points} points!",
                    "chosen": chosen,
                    "correct": correct,
                    "is_correct": True,
                    "stage": "steal1"
                })
                finish_question()

            else:
                socketio.emit("round_result", {
                    "message": f"WRONG! {stealing_team['name']} missed the first steal. One final steal is available to the other teams.",
                    "chosen": chosen,
                    "correct": correct,
                    "is_correct": False,
                    "stage": "steal1"
                })
                open_steal_round(2)

        elif steal_round == 2:
            if is_correct:
                stolen_points = current_question["points"] // 3
                stealing_team["score"] += stolen_points

                socketio.emit("round_result", {
                    "message": f"CORRECT SECOND STEAL! {stealing_team['name']} scored {stolen_points} points (one third of the original value)!",
                    "chosen": chosen,
                    "correct": correct,
                    "is_correct": True,
                    "stage": "steal2"
                })

            else:
                socketio.emit("round_result", {
                    "message": f"WRONG! {stealing_team['name']} missed the final steal. The correct answer is now revealed.",
                    "chosen": chosen,
                    "correct": correct,
                    "is_correct": False,
                    "stage": "steal2"
                })

            finish_question()


@socketio.on("steal_question")
def steal_question():
    global stealing_team, phase, steal_attempted_sids

    if phase != "steal" or not active_team:
        return

    team = next((t for t in teams if t["sid"] == request.sid), None)

    if not team:
        return

    if team["sid"] == active_team["sid"]:
        emit("team_message", {"message": "Your team cannot steal its own question."})
        return

    if team["sid"] in steal_attempted_sids:
        emit("team_message", {"message": "Your team has already attempted a steal for this question."})
        return

    if stealing_team is not None:
        emit("team_message", {"message": "Another team has already buzzed in."})
        return

    stealing_team = team
    steal_attempted_sids.add(team["sid"])
    phase = "steal_answering"

    socketio.emit("steal_buzz", {
        "message": f"{team['name']} is first to steal! They have 10 seconds.",
        "team": team["name"],
        "round": steal_round
    })

    broadcast_state()
    start_timer(10, "steal_answering")


@socketio.on("host_next_turn")
def host_next_turn():
    if request.sid != host_sid or phase != "between_turns":
        return
    start_next_turn()


if __name__ == "__main__":
    print("Starting Christmas Quiz Server...")
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=True,
        allow_unsafe_werkzeug=True
    )