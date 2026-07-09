from flask import Flask, render_template, jsonify, request, session
import sqlite3
import os
import random

app = Flask(__name__)
app.secret_key = "airfare_prediction_secret_key"

def create_history_database():

    conn = sqlite3.connect(HISTORY_DB_PATH)

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS flight_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        username TEXT,

        airline TEXT,

        source TEXT,

        destination TEXT,

        stops TEXT,

        date_vector TEXT,

        predicted_price TEXT,

        status_alert TEXT

    )
    """)

    conn.commit()
    conn.close()

# Project root folder nundi permanent path set chesthunnam
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_DB_PATH = os.path.join(BASE_DIR, 'database', 'users.db')
HISTORY_DB_PATH = os.path.join(BASE_DIR, 'database', 'history.db')

@app.route('/')
def home():
    return render_template('index.html')

# 1. PERMANENT REGISTRATION API (Saves inside users.db)
@app.route('/api/register', methods=['POST'])
def api_register():
    try:
        data = request.json if request.json else {}
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({"status": "error", "message": "Credentials missing!"}), 400
            
        conn = sqlite3.connect(USERS_DB_PATH)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO users (username, password) VALUES (?, ?)', (str(username), str(password)))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Saved to users.db permanently!"})
    except sqlite3.IntegrityError:
        return jsonify({"status": "error", "message": "Username already exists!"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# 2. LOGIN VERIFICATION API (Checks inside users.db)
@app.route('/api/login', methods=['POST'])
def api_login():
    try:
        data = request.json if request.json else {}
        username = data.get('username')
        password = data.get('password')
        
        conn = sqlite3.connect(USERS_DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT username FROM users WHERE username = ? AND password = ?', (str(username), str(password)))
        user_match = cursor.fetchone()
        conn.close()
        
        if user_match:
         session['username'] = user_match[0]

         return jsonify({
        "status": "success",
        "username": user_match[0]
    })
        else:
            return jsonify({"status": "error", "message": "Invalid Username or Password!"}), 401
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# 3. PREDICT & HARD SAVE TO HISTORY API (Saves inside history.db)
@app.route('/api/predict', methods=['POST'])
def predict():
    data_input = request.json if request.json else {}
    airline = data_input.get('airline')
    source = data_input.get('source')
    destination = data_input.get('destination')
    stops = data_input.get('stops')
    date_vector = data_input.get('date')
    username = session.get('username')

    # Dummy Model Logic (Nee ML code model.pkl predict functionality ekkada line up chesko)
    base_price = random.randint(4500, 15500)
    if stops != '0':
        base_price += int(stops) * 2200

    price_str = f"₹ {base_price:,}"
    alert = "LOW PRICE - BOOK NOW!" if base_price < 10000 else "HIGH PRICE - WAIT!"
    alert_color = "#16a34a" if base_price < 10000 else "#dc2626"
    trends = [base_price + random.randint(-700, 700) for _ in range(7)]

    # Dynamic Live Insertion into history.db
    try:
        conn = sqlite3.connect(HISTORY_DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
    INSERT INTO flight_history
    (username, airline, source, destination, stops, date_vector, predicted_price, status_alert)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
''', (
    str(username),
    str(airline),
    str(source),
    str(destination),
    f"{stops} Stop(s)",
    str(date_vector),
    price_str,
    alert
))
        conn.commit()
        conn.close()
        print(">> Logged row data into history.db safely.")
    except Exception as db_err:
        print(f">> Database write failure: {db_err}")
    
    return jsonify({
        "status": "success", "price": price_str, "alert": alert, "alert_color": alert_color, "trends": trends
    })

# 4. FETCH LEDGER HISTORY ROUTE (Loads into Frontend Table)
@app.route('/api/history', methods=['GET'])
def get_history():

    username = session.get('username')

    # Login lekapothe empty history
    if not username:
        return jsonify([])

    try:
        conn = sqlite3.connect(HISTORY_DB_PATH)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT airline, source, destination, stops,
                   date_vector, predicted_price, status_alert
            FROM flight_history
            WHERE username = ?
            ORDER BY id DESC
        ''', (username,))

        rows = cursor.fetchall()
        conn.close()

        return jsonify([{
            "airline": r[0],
            "source": r[1],
            "destination": r[2],
            "stops": r[3],
            "date": r[4],
            "price": r[5],
            "alert": r[6]
        } for r in rows])

    except Exception as e:
        print(e)
        return jsonify([])
@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({"status": "success"})

if __name__ == '__main__':

    create_history_database()

    app.run(debug=True, port=5000)