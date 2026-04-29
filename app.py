from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
import random
from quiz_data import questions
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime

app = Flask(__name__)
app.secret_key = "quiz_secret"

# ---------- DB ----------
def init_db():
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            username TEXT PRIMARY KEY,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------- ROUTES ----------
@app.route('/')
def index():
    return redirect('/login')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        conn = sqlite3.connect("users.db")
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users VALUES (?,?)", (u,p))
            conn.commit()
        except:
            return "User already exists"
        conn.close()
        return redirect('/login')

    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        conn = sqlite3.connect("users.db")
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=?", (u,p))
        user = cur.fetchone()
        conn.close()

        if user:
            session['user'] = u
            return redirect('/home')
        return "Invalid Login"

    return render_template('login.html')

@app.route('/home')
def home():
    if 'user' not in session:
        return redirect('/login')
    return render_template('home.html')

# ---------- QUIZ ----------
@app.route('/quiz/<topic>')
def quiz(topic):
    session['topic'] = topic
    session['score'] = 0
    session['q_index'] = 0
    session['user_answers'] = []
    session['q_list'] = random.sample(questions[topic], 10)

    return render_template('quiz.html', q=session['q_list'][0], i=0)

@app.route('/submit', methods=['POST'])
def submit():
    answer = request.form['answer']
    i = session['q_index']
    q_list = session['q_list']

    session['user_answers'].append({
        "question": q_list[i]['q'],
        "your_answer": answer,
        "correct_answer": q_list[i]['answer']
    })

    if answer == q_list[i]['answer']:
        session['score'] += 1

    session['q_index'] += 1
    i = session['q_index']

    if i < 10:
        return render_template('quiz.html', q=q_list[i], i=i)
    else:
        return redirect('/result')

# ---------- RESULT ----------
@app.route('/result')
def result():
    score = session.get('score', 0)

    msg = "🔥 Excellent!" if score >= 8 else "👍 Good Job!" if score >= 5 else "💡 Keep Practicing!"

    return render_template('result.html', score=score, msg=msg)

# ---------- REVIEW ----------
@app.route('/review')
def review():
    return render_template('review.html',
                           answers=session.get('user_answers', []))

# ---------- CERTIFICATE ----------
@app.route('/certificate')
def certificate():
    if 'user' not in session:
        return redirect('/login')

    user = session['user']
    score = session.get('score', 0)

    return render_template('certificate.html',
                           user=user,
                           score=score)
    date = datetime.now().strftime("%d-%m-%Y")

    filename = f"{user}_certificate.pdf"

    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()
    content = []

    content.append(Paragraph("🎓 CERTIFICATE", styles['Title']))
    content.append(Spacer(1, 20))

    text = f"""
    This certifies that <b>{user}</b><br/><br/>
    completed the Quiz.<br/><br/>
    Score: <b>{score}/10</b><br/><br/>
    Date: {date}<br/><br/>
    """

    content.append(Paragraph(text, styles['Normal']))
    doc.build(content)

    return send_file(filename, as_attachment=True)

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)