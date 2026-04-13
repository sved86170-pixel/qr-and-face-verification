from qr_scan import scan_qr
from qr_validate import validate_qr
from face_match import recognize_face

print("===== SMART ATTENDANCE SYSTEM =====")

# Step 1: Scan QR code
print("Scan QR Code...")
qr_data = scan_qr()

student_id, name = validate_qr(qr_data)

if student_id is None:
    print("Invalid QR Code")
else:
    print("QR Verified")
    print("Student ID:", student_id)
    print("Name:", name)

    print("Face Verification Starting...")

    matched_id = recognize_face()

    if matched_id == student_id:
        print("Attendance Marked Successfully")
    else:
        print("Face does not match QR")