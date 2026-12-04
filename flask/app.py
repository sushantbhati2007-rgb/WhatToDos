import json
from datetime import datetime

from flask import (
    Flask, redirect, render_template, request, url_for, flash, jsonify
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func


app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'whattodo-secret-key'

db = SQLAlchemy(app)


# -------------------- TODO MODEL --------------------

class ToDo(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.String(500), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"{self.sno} - {self.title}"


# -------------------- HISTORY MODEL --------------------

class History(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    before_state = db.Column(db.Text, nullable=False)
    after_state = db.Column(db.Text, nullable=False)
    undone = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# -------------------- SNAPSHOT HELPERS --------------------

def get_snapshot():
    todos = ToDo.query.order_by(ToDo.sno).all()
    data = [
        {
            'sno': t.sno,
            'title': t.title,
            'desc': t.desc,
            'date_created': t.date_created.isoformat(),
        }
        for t in todos
    ]
    return json.dumps(data)


def restore_snapshot(snapshot):
    data = json.loads(snapshot)

    ToDo.query.delete(synchronize_session=False)

    for item in data:
        todo = ToDo(
            sno=item['sno'],  # type: ignore
            title=item['title'],  # type: ignore
            desc=item['desc'],  # type: ignore
            date_created=datetime.fromisoformat(item['date_created']),  # type: ignore
        )
        db.session.add(todo)

    db.session.flush()


def save_history(before, after):
    # Naye action ke baad purani Redo history hata do
    History.query.filter_by(undone=True).delete()

    history = History(
        before_state=before,  # type: ignore
        after_state=after,  # type: ignore
        undone=False,  # type: ignore
    )
    db.session.add(history)
    db.session.commit()


# -------------------- SEARCH + JSON HELPERS --------------------

def get_filtered_todos(q, by):
    query = ToDo.query

    if q:
        if by == "sno":
            if q.isdigit():
                query = query.filter(ToDo.sno == int(q))
            else:
                query = query.filter(ToDo.sno == -1)  # number nahi hai to koi result nahi
        elif by == "date":
            # q format: YYYY-MM-DD
            query = query.filter(func.date(ToDo.date_created) == q)
        else:
            query = query.filter(ToDo.title.ilike(f"%{q}%"))

    return query.order_by(ToDo.sno.desc()).all()


def todos_json(q="", by="title"):
    return {
        "todos": [
            {
                "sno": t.sno,
                "title": t.title,
                "desc": t.desc,
                "date_created": t.date_created.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for t in get_filtered_todos(q, by)
        ],
        "can_undo": History.query.filter_by(undone=False).first() is not None,
        "can_redo": History.query.filter_by(undone=True).first() is not None,
    }


def is_fetch():
    return request.headers.get("X-Requested-With") == "fetch"


def respond(message, category="success", fallback_endpoint="todo", **fallback_values):
    """
    JS (fetch) se request aaye to JSON do, warna purana flash + redirect.
    """
    if is_fetch():
        data = todos_json(
            request.args.get("q", "").strip(),
            request.args.get("by", "title"),
        )
        data["message"] = message
        data["category"] = category
        return jsonify(data)

    flash(message, category)
    return redirect(url_for(fallback_endpoint, **fallback_values))


# -------------------- HOME ROUTE --------------------

@app.route("/", methods=['GET', 'POST'])
def todo():

    if request.method == "POST":
        title = request.form.get('title', '').strip()
        desc = request.form.get('desc', '').strip()

        if not title or not desc:
            return respond("Please fill all fields.", "warning")

        before = get_snapshot()

        new_todo = ToDo(title=title, desc=desc)  # type: ignore
        db.session.add(new_todo)
        db.session.flush()

        after = get_snapshot()
        save_history(before, after)

        return respond("ToDo added successfully!")

    q = request.args.get("q", "").strip()
    by = request.args.get("by", "title")

    alltodos = get_filtered_todos(q, by)

    can_undo = History.query.filter_by(undone=False).first() is not None
    can_redo = History.query.filter_by(undone=True).first() is not None

    return render_template(
        "index.html",
        alltodos=alltodos,
        can_undo=can_undo,
        can_redo=can_redo,
        q=q,
        by=by,
    )


# -------------------- API: LIST (live search / refresh) --------------------

@app.route("/api/todos")
def api_todos():
    return jsonify(
        todos_json(
            request.args.get("q", "").strip(),
            request.args.get("by", "title"),
        )
    )


# -------------------- UPDATE ROUTE --------------------

@app.route("/update/<int:sno>", methods=['GET', 'POST'])
def update(sno):

    todo = ToDo.query.filter_by(sno=sno).first_or_404()

    if request.method == "POST":
        title = request.form.get('title', '').strip()
        desc = request.form.get('desc', '').strip()

        if not title or not desc:
            return respond(
                "Please fill all fields.", "warning",
                fallback_endpoint="update", sno=sno,
            )

        before = get_snapshot()

        todo.title = title
        todo.desc = desc
        db.session.flush()

        after = get_snapshot()
        save_history(before, after)

        return respond("ToDo updated successfully!")

    # Purana (JS ke bina) update page, fallback ke liye
    return render_template("update.html", todo=todo)


# -------------------- DELETE ROUTE --------------------

@app.route("/delete/<int:sno>", methods=['POST'])
def delete(sno):

    todo = ToDo.query.filter_by(sno=sno).first_or_404()

    before = get_snapshot()

    db.session.delete(todo)
    db.session.flush()

    after = get_snapshot()
    save_history(before, after)

    return respond("ToDo deleted successfully!")


# -------------------- UNDO ROUTE --------------------

@app.route("/undo", methods=['POST'])
def undo():

    history = (
        History.query
        .filter_by(undone=False)
        .order_by(History.id.desc())
        .first()
    )

    if history is None:
        return respond("Nothing to undo!", "warning")

    restore_snapshot(history.before_state)
    history.undone = True
    db.session.commit()

    return respond("Last action undone successfully!")


# -------------------- REDO ROUTE --------------------

@app.route("/redo", methods=['POST'])
def redo():

    history = (
        History.query
        .filter_by(undone=True)
        .order_by(History.id.asc())
        .first()
    )

    if history is None:
        return respond("Nothing to redo!", "warning")

    restore_snapshot(history.after_state)
    history.undone = False
    db.session.commit()

    return respond("Action redone successfully!")


# -------------------- ABOUT ROUTE --------------------

@app.route("/about")
def about():
    return render_template("about.html")


# -------------------- CREATE TABLES + RUN --------------------

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True, port=8000)