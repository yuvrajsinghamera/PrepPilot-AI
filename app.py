from flask import Flask, render_template
from config import SECRET_KEY

from routes.auth import auth
from routes.dashboard import dashboard
from routes.interview import interview
from routes.history import history
from routes.profile import profile

app = Flask(__name__)
app.secret_key = SECRET_KEY

app.register_blueprint(auth)
app.register_blueprint(dashboard)
app.register_blueprint(interview)
app.register_blueprint(history)
app.register_blueprint(profile)

@app.route("/")
def home():
    return render_template("index.html")




if __name__ == "__main__":
    app.run(debug=True)