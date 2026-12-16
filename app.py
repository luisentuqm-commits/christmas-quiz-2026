How many feathers are in a standard feathered badminton from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import qrcode
import io
import base64

app = Flask(__name__)
app.config["SECRET_KEY"] = "christmas-quiz-2026"
socketio = SocketIO(app, cors_allowed_origins="*")

MAX_TEAMS = 6
MAIN_ANSWER_SECONDS = 30
STEAL_ANSWER_SECONDS = 10

# Series B: 10 topics x 5 questions = 50 questions.
# Question wording, individual point values, option order and correct letters
# are taken from the approved four-option Word document.
QUESTIONS = {'Welcome to Geneva': [{'points': 20, 'q': 'What shape is the traditional Escalade chocolate in Geneva?', 'options': ['A chocolate bell', 'A chocolate frying pan', 'A chocolate cooking pot', 'A chocolate rolling pin'], 'correct': 'C'}, {'points': 10, 'q': 'What does the Swiss flag look like on land?', 'options': ['A red cross on a white square', 'A white cross on a red triangle', 'A white cross on a blue square', 'A white cross on a red square'], 'correct': 'D'}, {'points': 30, 'q': 'How high does Geneva’s Jet d’Eau reach?', 'options': ['120 metres', '90 metres', '190 metres', '140 metres'], 'correct': 'D'}, {'points': 40, 'q': 'Which Latin name gives Switzerland its internet ending, .ch?', 'options': ['Helvetia Confederata', 'Concordia Helvetica', 'Confoederatio Helvetica', 'Confoederatio Helvetiorum'], 'correct': 'C'}, {'points': 50, 'q': 'How did two Geneva astronomers find the planet 51 Pegasi b in 1995?', 'options': ['They took a photo of the planet', 'They saw shifts in the star’s spectrum', 'They detected reflected sunlight', 'They saw the planet block some starlight'], 'correct': 'B'}], 'Christmas around the world': [{'points': 10, 'q': 'In which city does Christmas fall in summer?', 'options': ['Helsinki', 'Buenos Aires', 'Seoul', 'Auckland'], 'correct': 'B'}, {'points': 30, 'q': 'In Iceland, what do children put on the windowsill for the Yule Lads to fill?', 'options': ['A mitten', 'A shoe', 'A bowl', 'A glove'], 'correct': 'B'}, {'points': 20, 'q': 'Starting on 1 December, which celebration comes first?', 'options': ['Three Kings’ Day in Spain', 'Christmas Eve in Sweden', 'Christmas Eve in Geneva', 'Lucia Day in Sweden'], 'correct': 'D'}, {'points': 40, 'q': 'How many desserts are in a traditional Christmas meal in Provence?', 'options': ['9', '7', '12', '13'], 'correct': 'D'}, {'points': 50, 'q': 'At Christmas in Ukraine, what is a didukh?', 'options': ['A candle made of beeswax', 'A painted egg', 'A bundle of grain stalks', 'A carved wooden figure'], 'correct': 'C'}], 'The sports equipment cupboard': [{'points': 10, 'q': 'Which sport uses stones, brooms and ice?', 'options': ['Speed skating', 'Ice hockey', 'Curling', 'Figure skating'], 'correct': 'C'}, {'points': 20, 'q': 'In rugby union, how many points is a try worth?', 'options': ['5', '3', '7', '6'], 'correct': 'A'}, {'points': 30, 'q': 'In cricket, one bowler takes three wickets in three balls in a row. What is this called?', 'options': ['A century', 'A hat-trick', 'A home run', 'A maiden over'], 'correct': 'B'}, {'points': 40, 'q': 'How many feathers are in a standard feathered badminton shuttle?', 'options': ['20', '16', '10', '12'], 'correct': 'B'}, {'points': 50, 'q': 'Hockey is Canada’s national winter sport. What is its national summer sport?', 'options': ['Lacrosse', 'Cricket', 'Baseball', 'Rugby'], 'correct': 'A'}], 'Dinner around the world': [{'points': 10, 'q': 'Which ingredient is the base of classic hummus?', 'options': ['Black beans', 'Chickpeas', 'White beans', 'Lentils'], 'correct': 'B'}, {'points': 20, 'q': 'What do you pour over ice cream to make a classic Italian affogato?', 'options': ['Hot chocolate', 'Orange juice', 'Amaretto', 'Espresso'], 'correct': 'D'}, {'points': 40, 'q': 'Which scale tells you how hot a chilli pepper tastes?', 'options': ['Richter', 'Beaufort', 'Fahrenheit', 'Scoville'], 'correct': 'D'}, {'points': 30, 'q': 'What are risotto, arepas and traditional soba noodles made from, in that order?', 'options': ['Rice, wheat, barley', 'Buckwheat, rice, maize', 'Rice, maize, buckwheat', 'Maize, buckwheat, rice'], 'correct': 'C'}, {'points': 50, 'q': 'Which grain is traditionally used to make injera, a flatbread from Ethiopia and Eritrea?', 'options': ['Sorghum', 'Rye', 'Teff', 'Barley'], 'correct': 'C'}], 'Diplomacy before dessert': [{'points': 20, 'q': 'How many votes does each member country have in the UN General Assembly?', 'options': ['It depends on its population', 'One vote', 'Two votes', 'Two votes per country'], 'correct': 'B'}, {'points': 10, 'q': 'The Swiss Federal Council shares a cake. How many slices does it need for one per member?', 'options': ['9', '5', '7', 'Eight votes'], 'correct': 'C'}, {'points': 30, 'q': 'Which self-governing country was the first to give women the vote in national parliamentary elections, in 1893?', 'options': ['Australia', 'Finland', 'New Zealand', 'Australia'], 'correct': 'C'}, {'points': 50, 'q': 'Ancient Athenians voted to send someone into exile. What did they write the person’s name on?', 'options': ['A clay tablet', 'A strip of cloth', 'A wooden spoon', 'A piece of broken pottery'], 'correct': 'D'}, {'points': 40, 'q': 'Which two Swiss cantons still vote by a show of hands at a cantonal assembly called a Landsgemeinde?', 'options': ['Uri and Glarus', 'Glarus and Appenzell Innerrhoden', 'Uri and Appenzell Innerrhoden', 'Glarus and Appenzell Ausserrhoden'], 'correct': 'B'}], 'Physical chemistry at the party': [{'points': 10, 'q': 'Dry ice turns straight from solid to gas. What is this change called?', 'options': ['Freezing', 'Condensation', 'Sublimation', 'Evaporation'], 'correct': 'C'}, {'points': 20, 'q': 'You take an open pot of water from Geneva to a high mountain hut. What happens to its boiling temperature?', 'options': ['It stays the same', 'It stays the same', 'It goes down', 'It goes up'], 'correct': 'C'}, {'points': 30, 'q': 'Whose gravestone in Vienna shows the formula S = k log W?', 'options': ['Max Planck', 'Josiah Willard Gibbs', 'Ludwig Boltzmann', 'Josiah Willard Gibbs'], 'correct': 'C'}, {'points': 50, 'q': 'These ideal gases are all at 298 K. Which list is in order of root-mean-square speed, slowest first?', 'options': ['Helium, nitrogen, xenon', 'Nitrogen, xenon, helium', 'Helium, xenon, nitrogen', 'Xenon, nitrogen, helium'], 'correct': 'D'}, {'points': 40, 'q': 'In Raman scattering, a molecule gains vibrational energy from a photon. Which line do you see?', 'options': ['A Rayleigh line', 'A Stokes line', 'An anti-Stokes line', 'An anti-Stokes line'], 'correct': 'B'}], 'Lost property at the museum': [{'points': 20, 'q': 'In The Lord of the Rings, where must Frodo take the One Ring to destroy it?', 'options': ['Rapunzel', 'Mount Caradhras', 'The Lonely Mountain', 'Mount Doom'], 'correct': 'D'}, {'points': 10, 'q': 'In which film does Chihiro work in a bathhouse for spirits?', 'options': ['Howl’s Moving Castle', 'Spirited Away', 'My Neighbor Totoro', 'Ponyo'], 'correct': 'B'}, {'points': 30, 'q': 'The keys to the Blue House in Mexico City are missing. Which painter lived there?', 'options': ['Georgia O’Keeffe', 'Frida Kahlo', 'Leonora Carrington', 'Diego Rivera'], 'correct': 'B'}, {'points': 50, 'q': 'Which keyboard instrument makes the bell-like sound in the Dance of the Sugar Plum Fairy?', 'options': ['Harpsichord', 'Celesta', 'A harpsichord', 'Harmonium'], 'correct': 'B'}, {'points': 40, 'q': 'Which novel tells the story of the Buendía family in the town of Macondo?', 'options': ['Chronicle of a Death Foretold', 'The House of the Spirits', 'Love in the Time of Cholera', 'One Hundred Years of Solitude'], 'correct': 'D'}], 'Hard to believe': [{'points': 10, 'q': 'Which Australian animal leaves cube-shaped poo?', 'options': ['A koala', 'Koala', 'Platypus', 'Wombat'], 'correct': 'D'}, {'points': 20, 'q': 'An octopus goes for a heart check. How many hearts does the doctor need to check?', 'options': ['3', '2', '8', '2'], 'correct': 'A'}, {'points': 30, 'q': 'Which wireless technology takes its name from a king called Harald?', 'options': ['Bluetooth', 'Zigbee', 'Wi-Fi', 'NFC'], 'correct': 'A'}, {'points': 50, 'q': 'Which takes longer on Venus, one full spin relative to the stars or one trip around the Sun?', 'options': ['One trip around the Sun', 'One trip around the Sun', 'They take the same time', 'One full spin'], 'correct': 'D'}, {'points': 40, 'q': 'What helps the tiny hairs on a gecko’s toes stick to dry glass?', 'options': ['Van der Waals forces', 'Suction', 'Magnetism', 'Electrostatic induction'], 'correct': 'A'}], 'Words from around the world': [{'points': 20, 'q': 'The Christmas lights flash three short, three long, then three short. Which Morse signal is that?', 'options': ['To ferment', 'SSS', 'OSO', 'SOS'], 'correct': 'D'}, {'points': 10, 'q': 'You fold one sheet of paper into a crane. What is this Japanese art called?', 'options': ['Origami', 'Ikebana', 'Haiku', 'Bonsai'], 'correct': 'A'}, {'points': 30, 'q': 'Which languages do the greetings jambo, bonjour and merhaba come from, in that order?', 'options': ['Swahili, French, Turkish', 'Turkish, French, Swahili', 'French, Swahili, Turkish', 'A tongue'], 'correct': 'A'}, {'points': 40, 'q': 'Which word comes from the Japanese words for “picture” and “character”?', 'options': ['Emoji', 'Manga', 'Anime', 'Karaoke'], 'correct': 'A'}, {'points': 50, 'q': 'Which word did Karel Čapek’s play R.U.R. introduce to the world?', 'options': ['Cyborg', 'Android', 'Robot', 'Cyborg'], 'correct': 'C'}], 'Reviewer 2 corrects the Christmas letter': [{'points': 20, 'q': 'In Home Alone, Kevin’s family flies to ___ for Christmas. Kevin stays in Chicago.', 'options': ['Vienna', 'London', 'Rome', 'Paris'], 'correct': 'D'}, {'points': 10, 'q': 'The Nobel Peace Prize ceremony takes place in ___.', 'options': ['Stockholm', 'The Arctic', 'Copenhagen', 'Oslo'], 'correct': 'D'}, {'points': 30, 'q': 'In Spain on New Year’s Eve, people traditionally eat twelve ___, one with each clock chime.', 'options': ['Olives', 'Grapes', 'Stockholm', 'Almonds'], 'correct': 'B'}, {'points': 40, 'q': 'Switzerland has ___ cantons.', 'options': ['26', '24', '28', '28'], 'correct': 'A'}, {'points': 50, 'q': 'The first Winter Olympics took place in 1924 in ___.', 'options': ['Innsbruck', '1928 in St Moritz', 'St Moritz', 'Chamonix'], 'correct': 'D'}]}

TOTAL_QUESTIONS = sum(len(items) for items in QUESTIONS.values())

teams = []
last_join_message = None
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


def public_state():
    available = {}
    for category, items in QUESTIONS.items():
        # Always display the available question values in ascending order,
        # independently of the order in which questions appear in the Word file.
        available[category] = sorted(
            q["points"] for i, q in enumerate(items)
            if f"{category}:{i}" not in used_questions
        )

    return {
        "teams": [{"name": t["name"], "score": t["score"]} for t in teams],
        "last_join_message": last_join_message,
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
        "steal_used": stealing_team is not None,
        "total_questions": TOTAL_QUESTIONS,
        "questions_used": len(used_questions)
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
                begin_steal()
            elif expected_phase in ("steal", "steal_answering"):
                finish_question()

    socketio.start_background_task(countdown)


def begin_steal():
    global phase, stealing_team
    if phase != "answering":
        return

    # Exactly one steal attempt is allowed for each question.
    phase = "steal"
    stealing_team = None
    broadcast_state()
    start_timer(STEAL_ANSWER_SECONDS, "steal")


def finish_question():
    global phase, current_question, active_team, stealing_team
    global turn_number, time_left, timer_id

    timer_id += 1  # invalidate any timer still running
    phase = "between_turns"
    current_question = None
    active_team = None
    stealing_team = None
    time_left = 0
    turn_number += 1

    if len(used_questions) >= TOTAL_QUESTIONS:
        phase = "finished"
    elif not teams:
        phase = "waiting"

    broadcast_state()


def start_next_turn():
    global active_team, phase

    if len(used_questions) >= TOTAL_QUESTIONS:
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
    global last_join_message
    name = (data.get("name") or "").strip()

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

    team_number = len(teams) + 1
    team = {"sid": request.sid, "name": name, "score": 0}
    teams.append(team)
    last_join_message = f"{name} (Team {team_number}) has joined!"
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
    global current_question, phase, stealing_team

    if phase != "selecting" or not active_team:
        return

    # Resolve the team by its registered name as well as its socket ID.
    # Socket.IO can assign a new SID after a temporary disconnect/reconnect
    # (common on mobile browsers and when testing several tabs on one phone).
    # Rebind the team to the current SID so a stale SID does not block its turn.
    submitted_team_name = (data.get("team_name") or "").strip()
    requesting_team = next(
        (t for t in teams if t["name"].casefold() == submitted_team_name.casefold()),
        None
    )
    if requesting_team is None or requesting_team["name"] != active_team["name"]:
        emit("team_message", {"message": "It is not your team's turn."})
        return
    requesting_team["sid"] = request.sid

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
    stealing_team = None
    phase = "answering"
    broadcast_state()
    # The main countdown starts only after the selected question is sent
    # to the host display; choosing a category/question does not consume time.
    send_host_question()
    start_timer(MAIN_ANSWER_SECONDS, "answering")


@socketio.on("host_answer")
def host_answer(data):
    global phase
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
                "chosen": chosen, "correct": correct,
                "is_correct": True, "stage": "main"
            })
            finish_question()
        else:
            socketio.emit("round_result", {
                "message": "WRONG ANSWER! One steal opportunity is now open.",
                "chosen": chosen, "correct": correct,
                "is_correct": False, "stage": "main"
            })
            begin_steal()

    elif phase == "steal_answering":
        if is_correct:
            stolen_points = current_question["points"] // 2
            stealing_team["score"] += stolen_points
            message = f"CORRECT STEAL! {stealing_team['name']} scored {stolen_points} points!"
        else:
            message = f"WRONG! {stealing_team['name']} did not steal the points."

        socketio.emit("round_result", {
            "message": message, "chosen": chosen, "correct": correct,
            "is_correct": is_correct, "stage": "steal"
        })
        finish_question()


@socketio.on("steal_question")
def steal_question(data=None):
    global stealing_team, phase

    if phase != "steal" or not active_team:
        emit("team_message", {"message": "There is no steal opportunity right now."})
        return

    # Do not rely only on Socket.IO SID: mobile browsers can reconnect and
    # receive a new SID while the team is still using the same page.
    submitted_team_name = ((data or {}).get("team_name") or "").strip()
    team = next(
        (t for t in teams if t["name"].casefold() == submitted_team_name.casefold()),
        None
    )

    if team is None:
        emit("team_message", {"message": "Your team could not be identified. Please rejoin the game."})
        return

    if team["name"] == active_team["name"]:
        emit("team_message", {"message": "Your team cannot steal its own question."})
        return

    # The first valid team to buzz in gets the sole steal attempt.
    if stealing_team is not None:
        emit("team_message", {"message": "The steal opportunity has already been taken."})
        return

    # Rebind the team to this live connection (important for mobile reconnects).
    team["sid"] = request.sid
    stealing_team = team
    phase = "steal_answering"
    socketio.emit("round_result", {
        "message": f"{team['name']} is the only team attempting the steal! They have {STEAL_ANSWER_SECONDS} seconds."
    })
    broadcast_state()
    start_timer(STEAL_ANSWER_SECONDS, "steal_answering")


@socketio.on("host_next_turn")
def host_next_turn():
    if request.sid != host_sid or phase != "between_turns":
        return
    start_next_turn()


if __name__ == "__main__":
    print("Starting Christmas Quiz Server...")
    socketio.run(app, host="0.0.0.0", port=5000, debug=True, allow_unsafe_werkzeug=True)
