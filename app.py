from flask import Flask, render_template, request, redirect, url_for, session
import heapq

app = Flask(__name__)
app.secret_key = "some-secret-key"

priority_map = {"emergency": 1, "medical": 2, "VIP": 3, "regular": 4}
queue = []
history = []
counter = 0

USERNAME = "admin"
PASSWORD = "admin123"


def is_logged_in():
    return session.get("logged_in", False)


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username")
        pw = request.form.get("password")
        if user == USERNAME and pw == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid username or password"
            return render_template("login.html", error=error)
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    global counter

    if not is_logged_in():
        return redirect(url_for("login"))

    if request.method == "POST" and request.form.get("form_type") == "add_flight":
        flight_number = request.form.get("flight_number")
        operation_type = request.form.get("operation_type")
        priority_level = request.form.get("priority")
        sub_priority_input = request.form.get("sub_priority")

        # Ensure sub_priority is int and default to 100 if invalid/missing
        try:
            sub_priority = int(sub_priority_input)
        except (ValueError, TypeError):
            sub_priority = 100  # default low importance

        if flight_number and operation_type and priority_level:
            heapq.heappush(
                queue,
                (
                    priority_map[priority_level],  # main priority
                    sub_priority,                  # sub priority (lower better)
                    counter,                      # insertion order
                    flight_number,
                    operation_type,
                    priority_level,
                    sub_priority,
                ),
            )
            counter += 1
        return redirect(url_for("dashboard"))

    search_query = request.args.get("search", "").strip()
    filter_priority = request.args.get("filter_priority", "").strip()

    sorted_queue = sorted(queue)

    display_queue = []
    for idx, item in enumerate(sorted_queue, start=1):
        _, _, _, flight_number, operation_type, priority_level, sub_priority = item
        if search_query and search_query.lower() not in flight_number.lower():
            continue
        if filter_priority and priority_level != filter_priority:
            continue
        display_queue.append(
            {
                "position": idx,
                "flight_number": flight_number,
                "operation_type": operation_type,
                "priority_level": priority_level,
                "sub_priority": sub_priority,
            }
        )

    total_pending = len(queue)
    total_completed = len(history)
    count_by_priority = {k: 0 for k in priority_map.keys()}
    for item in queue:
        _, _, _, _, _, p_level, _ = item
        count_by_priority[p_level] += 1

    return render_template(
        "index.html",
        queue=display_queue,
        history=history,
        total_pending=total_pending,
        total_completed=total_completed,
        count_by_priority=count_by_priority,
        search_query=search_query,
        filter_priority=filter_priority,
    )


@app.route("/process_next")
def process_next():
    if not is_logged_in():
        return redirect(url_for("login"))

    if queue:
        _, _, _, flight_number, operation_type, priority_level, sub_priority = heapq.heappop(queue)
        history.append(
            {
                "flight_number": flight_number,
                "operation_type": operation_type,
                "priority_level": priority_level,
                "sub_priority": sub_priority,
            }
        )
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
