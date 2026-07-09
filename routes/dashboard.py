from flask import Blueprint, render_template, session, redirect, url_for
from database import get_db_connection

dashboard = Blueprint("dashboard", __name__)


@dashboard.route("/dashboard")
def dashboard_home():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Total Interviews
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM interviews
        WHERE user_id=%s
        """,
        (session["user_id"],)
    )

    total = cursor.fetchone()["total"]

    # Average Score
    cursor.execute(
        """
        SELECT AVG(score) AS average
        FROM interviews
        WHERE user_id=%s
        """,
        (session["user_id"],)
    )

    average = cursor.fetchone()["average"]

    if average is None:
        average = 0

    # Highest Score
    cursor.execute(
        """
        SELECT MAX(score) AS highest
        FROM interviews
        WHERE user_id=%s
        """,
        (session["user_id"],)
    )

    highest = cursor.fetchone()["highest"]

    if highest is None:
        highest = 0

    # Recent Interviews
    cursor.execute(
        """
        SELECT role, score
        FROM interviews
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 5
        """,
        (session["user_id"],)
    )

    interviews = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        total=total,
        average=round(average),
        highest=round(highest),
        interviews=interviews
    )