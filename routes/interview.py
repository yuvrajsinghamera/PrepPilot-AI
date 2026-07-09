from flask import Blueprint, render_template, session, redirect, url_for, request
from database import get_db_connection
from gemini_config import model
import re

interview = Blueprint("interview", __name__)


# ==========================================
# INTERVIEW SETUP
# ==========================================

@interview.route("/interview-setup", methods=["GET", "POST"])
def interview_setup():

    # User must be logged in
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":

        job_role = request.form["job_role"]
        experience = request.form["experience"]
        difficulty = request.form["difficulty"]
        total_questions = int(request.form["questions"])
        interview_type = request.form["interview_type"]

        # -------------------------------
        # Generate First Question
        # -------------------------------

        prompt = f"""
You are an expert interviewer.

Generate ONLY ONE interview question.

Role: {job_role}
Experience: {experience}
Difficulty: {difficulty}
Interview Type: {interview_type}

Return ONLY the interview question.
"""

        response = model.generate_content(prompt)

        first_question = response.text.strip()

        # -------------------------------
        # Save Interview
        # -------------------------------

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO interviews
            (
                user_id,
                role,
                experience,
                questions,
                difficulty,
                interview_type
            )
            VALUES
            (
                %s,%s,%s,%s,%s,%s
            )
            """,
            (
                session["user_id"],
                job_role,
                experience,
                total_questions,
                difficulty,
                interview_type
            )
        )

        session_id = cursor.lastrowid

        # -------------------------------
        # Save Question 1
        # -------------------------------

        cursor.execute(
            """
            INSERT INTO questions
            (
                interview_id,
                question,
                question_number
            )
            VALUES
            (
                %s,%s,%s
            )
            """,
            (
                session_id,
                first_question,
                1
            )
        )

        conn.commit()

        cursor.close()
        conn.close()

        return redirect(
            url_for(
                "interview.start_interview",
                session_id=session_id
            )
        )

    return render_template(
        "interview_setup.html",
        name=session["user_name"]
    )
# ==========================================
# START INTERVIEW
# ==========================================

@interview.route("/interview/<int:session_id>", methods=["GET", "POST"])
def start_interview(session_id):

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get interview details
    cursor.execute(
        """
        SELECT *
        FROM interviews
        WHERE id=%s
        """,
        (session_id,)
    )

    interview_data = cursor.fetchone()

    # Get latest question
    cursor.execute(
        """
        SELECT *
        FROM questions
        WHERE interview_id=%s
        ORDER BY question_number DESC
        LIMIT 1
        """,
        (session_id,)
    )

    question = cursor.fetchone()

    if request.method == "POST":

        answer = request.form["answer"]

        # Save Answer
        cursor.execute(
            """
            UPDATE questions
            SET answer=%s
            WHERE id=%s
            """,
            (
                answer,
                question["id"]
            )
        )

        conn.commit()

        # ---------------------------------
        # Evaluate Answer
        # ---------------------------------

        evaluation_prompt = f"""
You are an expert interviewer.

Question:
{question['question']}

Candidate Answer:
{answer}

Evaluate the answer.

Return exactly:

Score: X/10

Strengths:
...

Weaknesses:
...

Suggestions:
...
"""

        response = model.generate_content(evaluation_prompt)

        evaluation = response.text.strip()

        cursor.execute(
            """
            UPDATE questions
            SET evaluation=%s
            WHERE id=%s
            """,
            (
                evaluation,
                question["id"]
            )
        )

        conn.commit()

        next_question = question["question_number"] + 1

        # ---------------------------------
        # Interview Finished?
        # ---------------------------------

        if next_question > interview_data["questions"]:

            cursor.execute(
                """
                SELECT question, answer, evaluation
                FROM questions
                WHERE interview_id=%s
                ORDER BY question_number
                """,
                (session_id,)
            )

            all_questions = cursor.fetchall()

            interview_text = ""

            for q in all_questions:

                interview_text += f"""

Question:
{q['question']}

Answer:
{q['answer']}

Evaluation:
{q['evaluation']}

------------------------------------
"""           
            final_prompt = f"""
You are an expert HR interviewer.

Based on the complete interview below:

{interview_text}

Return exactly in this format:

Score: X/10

Strengths:
...

Weaknesses:
...

Suggestions:
...
"""

            response = model.generate_content(final_prompt)
            final_result = response.text.strip()
            print("========== FINAL RESULT ==========")
            print(final_result)
            print("==================================")

            # -----------------------------
            # Extract Score
            # -----------------------------
            score = 0
            strengths = ""
            weaknesses = ""
            suggestions = ""

            score_match = re.search(r"Score:\s*(\d+)", final_result)
            if score_match:
                score = float(score_match.group(1))

            strengths_match = re.search(
                r"Strengths:\s*(.*?)\s*Weaknesses:",
                final_result,
                re.DOTALL
            )

            if strengths_match:
                strengths = strengths_match.group(1).strip()

            weaknesses_match = re.search(
                r"Weaknesses:\s*(.*?)\s*Suggestions:",
                final_result,
                re.DOTALL
            )

            if weaknesses_match:
                weaknesses = weaknesses_match.group(1).strip()

            suggestions_match = re.search(
                r"Suggestions:\s*(.*)",
                final_result,
                re.DOTALL
            )

            if suggestions_match:
                suggestions = suggestions_match.group(1).strip()

            cursor.execute(
                """
                UPDATE interviews
                SET
                    score=%s,
                    strengths=%s,
                    weaknesses=%s,
                    suggestions=%s
                WHERE id=%s
                """,
                (
                    score,
                    strengths,
                    weaknesses,
                    suggestions,
                    session_id
                )
            )

            conn.commit()

            cursor.close()
            conn.close()

            return redirect(
                url_for(
                    "interview.interview_result",
                    session_id=session_id
                )
            )

        # ---------------------------------
        # Generate Next Question
        # ---------------------------------

        prompt = f"""
Generate interview question number {next_question}.

Role: {interview_data['role']}
Experience: {interview_data['experience']}
Difficulty: {interview_data['difficulty']}
Interview Type: {interview_data['interview_type']}

Previous Question:
{question['question']}

Candidate Answer:
{answer}

Generate ONLY the next interview question.
"""

        response = model.generate_content(prompt)
        new_question = response.text.strip()

        cursor.execute(
            """
            INSERT INTO questions
            (
                interview_id,
                question,
                question_number
            )
            VALUES
            (
                %s,%s,%s
            )
            """,
            (
                session_id,
                new_question,
                next_question
            )
        )

        conn.commit()

        cursor.close()
        conn.close()

        return redirect(
            url_for(
                "interview.start_interview",
                session_id=session_id
            )
        )

    cursor.close()
    conn.close()

    return render_template(
        "interview.html",
        name=session["user_name"],
        session_id=session_id,
        question=question,
        interview=interview_data
    )
# ==========================================
# INTERVIEW RESULT
# ==========================================

@interview.route("/interview-result/<int:session_id>")
def interview_result(session_id):

    # Check login
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get interview details
    cursor.execute(
        """
        SELECT *
        FROM interviews
        WHERE id=%s
        """,
        (session_id,)
    )

    interview = cursor.fetchone()

    # Get all questions
    cursor.execute(
        """
        SELECT *
        FROM questions
        WHERE interview_id=%s
        ORDER BY question_number
        """,
        (session_id,)
    )

    questions = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "interview_result.html",
        interview=interview,
        questions=questions,
        name=session["user_name"]
    )