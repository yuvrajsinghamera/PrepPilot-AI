from flask import Blueprint, render_template, session, redirect, url_for
from database import get_db_connection

profile = Blueprint("profile", __name__)


@profile.route("/profile")
def profile_home():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # User details
    cursor.execute(
        """
        SELECT *
        FROM users
        WHERE id=%s
        """,
        (session["user_id"],)
    )

    user = cursor.fetchone()

    # Total Interviews
    cursor.execute(
        """
        SELECT COUNT(*) total
        FROM interviews
        WHERE user_id=%s
        """,
        (session["user_id"],)
    )

    total = cursor.fetchone()["total"]

    # Average Score
    cursor.execute(
        """
        SELECT AVG(score) average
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
        SELECT MAX(score) highest
        FROM interviews
        WHERE user_id=%s
        """,
        (session["user_id"],)
    )

    highest = cursor.fetchone()["highest"]

    if highest is None:
        highest = 0

    cursor.close()
    conn.close()

    return render_template(
        "profile.html",
        user=user,
        total=total,
        average=round(average,1),
        highest=round(highest,1),
        name=session["user_name"]
    )