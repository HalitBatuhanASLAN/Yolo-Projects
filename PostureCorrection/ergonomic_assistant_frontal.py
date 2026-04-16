import cv2
from torch import le
from ultralytics import YOLO
import math

model = YOLO('yolov8n-pose.pt')

cam = cv2.VideoCapture(0)

# --- CALIBRATION SETTING ---
BASE_POSTURE_THRESHOLD = 0.60  # Adjust this based on your comfort level

FAKE_SCALE_COMPENSATION_FACTOR = 0.0005

print("Ergonomic Assistant (Frontal) is starting...")
print("Press 'c' to print your current calibration data, 'q' to exit.")

while True:
    ret, frame = cam.read()

    if not ret:
        print("Failed to capture video. Exiting...")
        break

    results = model.predict(frame, conf=0.5, verbose=False)
    if len(results[0].keypoints.xy) > 0:
        keypoints = results[0].keypoints.xy[0]
        # YOLOv8 Pose needs points safely. Indices: 0=Nose, 1=L_Eye, 2=R_Eye, 5=L_Shoulder, 6=R_Shoulder

        if len(keypoints) >= 7:
            nose_x, nose_y = int(keypoints[0][0]), int(keypoints[0][1])  # Nose
            l_eye_x, l_eye_y = int(keypoints[1][0]), int(keypoints[1][1])  # Left Eye
            r_eye_x, r_eye_y = int(keypoints[2][0]), int(keypoints[2][1])  # Right Eye
            l_shoulder_x, l_shoulder_y = int(keypoints[5][0]), int(keypoints[5][1])  # Left Shoulder
            r_shoulder_x, r_shoulder_y = int(keypoints[6][0]), int(keypoints[6][1])  # Right Shoulder

            if l_eye_x != 0 and r_eye_x != 0 and l_shoulder_x != 0 and r_shoulder_x != 0:
                # --- CALCULATION OF POSTURE & FACE SCALE ---

                mid_shoulder_x = int((l_shoulder_x + r_shoulder_x) / 2)
                mid_shoulder_y = int((l_shoulder_y + r_shoulder_y) / 2)
                shoulder_width = abs(r_shoulder_x - l_shoulder_x)

                face_scale = abs(r_eye_x - l_eye_x)

                neck_height = mid_shoulder_y - nose_y
                if shoulder_width > 0:
                    current_posture_ratio = neck_height / shoulder_width
                    # --- DYNAMIC THRESHOLD CALCULATION (The Magic Code) ---
                    # We lower the threshold as the face scale gets larger (user is closer)
                    # The formula might need your calibration!

                    dynamic_threshold = BASE_POSTURE_THRESHOLD - (FAKE_SCALE_COMPENSATION_FACTOR * face_scale)

                    if current_posture_ratio < dynamic_threshold:
                        status = "Slouching (Bad Posture)"
                        color = (0, 0, 255)  # Red
                    else:
                        status = "Good Posture"
                        color = (0, 255, 0)  # Green

                    # --- Visuals ---
                    cv2.putText(frame, f"Ratio: {current_posture_ratio:.2f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, f"Face Scale: {face_scale}", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, f"Dynamic Threshold: {dynamic_threshold:.2f}", (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                    cv2.putText(frame, status, (20, 160), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

                    # 5. Calibration Help (Press 'c')
                    if cv2.waitKey(1) & 0xFF == ord('c'):
                        print("\n--- Calibration Data ---")
                        print(f"Current Posture Ratio: {current_posture_ratio:.2f}")
                        print(f"Current Face Scale: {face_scale}")
                        print("Use this data to fine-tune BASE_POSTURE_THRESHOLD and FACE_SCALE_COMPENSATION_FACTOR.")

    cv2.imshow('Ergonomic Assistant (Frontal)', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("Exiting Ergonomic Assistant...")
        break
cam.release()
cv2.destroyAllWindows()
