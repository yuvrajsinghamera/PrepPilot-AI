from flask import Blueprint, render_template, session, redirect, url_for
from database import get_db_connection

history = Blueprint("history", __name__)


@history.route("/history")
def interview_history():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            id,
            role,
            score,
            created_at
        FROM interviews
        WHERE user_id=%s
        ORDER BY created_at DESC
        """,
        (session["user_id"],)
    )

    interviews = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "history.html",
        interviews=interviews,
        name=session["user_name"]
    )