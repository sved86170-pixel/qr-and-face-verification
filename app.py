from flask import Flask, render_template, request, redirect, session, jsonify, send_file
import csv, os, qrcode
from datetime import datetime, timedelta
import cv2
import numpy as np

app = Flask(__name__)
app.secret_key = "super_secure_admin_key"

# ---------------- FACE MATCH FUNCTION ----------------
from deepface import DeepFace

def match_face(img1_path, img2_path):
    try:
        # DeepFace provides state-of-the-art accuracy for facial recognition
        result = DeepFace.verify(
            img1_path, 
            img2_path, 
            model_name="Facenet", 
            enforce_detection=False,
            distance_metric="cosine"
        )
        
        # Override the AI's strict security threshold
        # Default is 0.40. Setting it to 0.85 allows extremely lenient matches (small glimpses/dark rooms)
        distance = result.get("distance", 1.0)
        return distance < 0.85
    except Exception as e:
        safe_msg = str(e).encode('ascii', 'ignore').decode()
        print(f"Face Match Error: {safe_msg}")
        return False

# ---------------- DATA HELPERS ----------------
def get_students():
    students = []
    if os.path.exists("students.csv"):
        with open("students.csv", "r") as f:
            for row in csv.reader(f):
                if row: students.append(row)
    return students

def get_attendance():
    records = []
    if os.path.exists("attendance.csv"):
        with open("attendance.csv", "r") as f:
            for row in csv.reader(f):
                if row: records.append(row)
    return records

# ---------------- SECURITY ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Default Admin Credentials
        if request.form.get('pin') == '1234':
            session['admin'] = True
            return redirect('/')
        return render_template('login.html', error="Invalid Safety PIN")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect('/login')

# ---------------- DASHBOARD (ANALYTICS & AI) ----------------
@app.route('/')
def home():
    if not session.get('admin'):
        return redirect('/login')
        
    students = get_students()
    records = get_attendance()
    
    # Analytics Engine: Daily Checkins
    dates_count = {}
    student_attendance = {s[0]: 0 for s in students} # roll -> count
    
    for r in records:
        if len(r) >= 2:
            date = r[1]
            roll = r[0]
            dates_count[date] = dates_count.get(date, 0) + 1
            if roll in student_attendance:
                student_attendance[roll] += 1
                
    labels = list(dates_count.keys())[-7:] # Last 7 active days
    data = [dates_count[k] for k in labels]
    
    # AI Behavior Tracking - High Risk Students (Less than 2 check-ins)
    high_risk = []
    for s in students:
        if student_attendance.get(s[0], 0) < 2:
            s_name = s[1] if len(s) > 1 else 'Unknown'
            # Adding section placeholder if it exists
            s_sec = s[3] if len(s) > 3 else 'Unassigned' 
            high_risk.append([s[0], s_name, s_sec])
            
    stats = {
        'total_students': len(students),
        'total_scans': len(records),
        'today_scans': dates_count.get(datetime.now().strftime("%Y-%m-%d"), 0)
    }

    return render_template('index.html', stats=stats, labels=labels, data=data, high_risk=high_risk)

# ---------------- REGISTER PAGE ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if not session.get('admin'): return redirect('/login')
    
    if request.method == 'POST':
        name = request.form['name']
        roll = request.form['roll']
        section = request.form.get('section', 'A')
        subject = request.form.get('subject', 'General')
        image = request.files['image']

        os.makedirs("static/images", exist_ok=True)
        os.makedirs("static/qr_codes", exist_ok=True)
        
        img_path = f"static/images/{roll}.jpg"
        image.save(img_path)
        
        qr = qrcode.make(roll)
        qr.save(f"static/qr_codes/{roll}.png")

        with open('students.csv', 'a', newline='') as f:
            csv.writer(f).writerow([roll, name, img_path, section, subject])
            
        return redirect('/students')

    return render_template('register.html')

# ---------------- SCAN PAGE ----------------
@app.route('/scan')
def scan():
    return render_template('scan.html')

@app.route('/verify', methods=['POST'])
def verify():
    roll = request.form.get('roll')
    captured = request.files.get('image')
    
    if not roll or not captured:
        return jsonify({"status": "error", "msg": "Missing Data Payload"})

    temp_path = "captured.jpg"
    captured.save(temp_path)

    stored_img = None
    with open('students.csv', 'r') as f:
        for row in csv.reader(f):
            if row and row[0] == roll and len(row) > 2:
                stored_img = row[2]

    if stored_img is None:
        return jsonify({"status": "error", "msg": "Unrecognized QR. User Not Found in Secure Database."})

    if match_face(stored_img, temp_path):
        now = datetime.now()
        try:
            with open('attendance.csv', 'a', newline='') as f:
                csv.writer(f).writerow([roll, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), "Present"])
            return jsonify({"status": "success", "msg": "Attendance Logged Securely!"})
        except PermissionError:
            return jsonify({"status": "error", "msg": "Permission Denied: Please close 'attendance.csv' in Excel or other programs before scanning."})
    else:
        return jsonify({"status": "error", "msg": "Facial Geometric Mismatch. Spoofing or impersonation detected."})

# ---------------- ADMIN VIEWS ----------------
@app.route('/students')
def view_students():
    if not session.get('admin'): return redirect('/login')
    
    students = get_students()
    records = get_attendance()
    
    # Map roll number to their latest attendance date/time
    latest_attendance = {}
    for r in records:
        if len(r) >= 3:
            latest_attendance[r[0]] = f"{r[1]} | {r[2]}"
            
    enriched_students = []
    for s in students:
        s_copy = list(s) # Mutable copy
        last_seen = latest_attendance.get(s_copy[0], "Never Scanned In")
        s_copy.append(last_seen)
        enriched_students.append(s_copy)
        
    return render_template('students.html', students=enriched_students)

@app.route('/attendance')
def view_attendance():
    if not session.get('admin'): return redirect('/login')
    
    records = get_attendance()
    students = {s[0]: s for s in get_students()}
    
    enriched_records = []
    for r in records:
        if len(r) >= 3:
            r_copy = list(r)
            s = students.get(r[0], None)
            name = s[1] if s and len(s) > 1 else 'Unknown Student'
            r_copy.insert(1, name)
            enriched_records.append(r_copy)
            
    return render_template('attendance.html', records=enriched_records)

@app.route('/download-report')
def download_report():
    if not session.get('admin'): return redirect('/login')
    
    report_path = "Master_Report.csv"
    students = {s[0]: s for s in get_students()}
    with open(report_path, 'w', newline='') as out_f:
        writer = csv.writer(out_f)
        writer.writerow(["Student ID", "Name", "Section", "Subject", "Date", "Time", "Status"])
        for r in get_attendance():
            if len(r) >= 3:
                s = students.get(r[0], ["", "Unknown", "", "Unknown", "Unknown"])
                section = s[3] if len(s) > 3 else "Unassigned"
                subject = s[4] if len(s) > 4 else "General"
                writer.writerow([r[0], s[1], section, subject, r[1], r[2], "Present"])
    return send_file(report_path, as_attachment=True)

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)