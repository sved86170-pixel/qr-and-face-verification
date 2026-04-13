import cv2
import os

def register_face(student_id):
    if not os.path.exists("dataset"):
        os.makedirs("dataset")

    cap = cv2.VideoCapture(0)
    count = 0

    print("Press S to capture image")

    while count < 5:
        ret, frame = cap.read()
        cv2.imshow("Register Face", frame)

        if cv2.waitKey(1) & 0xFF == ord('s'):
            cv2.imwrite(f"dataset/{student_id}_{count}.jpg", frame)
            print("Image saved")
            count += 1

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Registration Complete!")

if __name__ == "__main__":
    sid = input("Enter Student ID: ")
    register_face(sid)