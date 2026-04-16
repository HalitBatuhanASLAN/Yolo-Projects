import cv2
from ultralytics import YOLO

model = YOLO('yolov8n-pose.pt')

cap = cv2.VideoCapture(0)

# --- CALIBRATION SETTING ---
# Lower value means more slouching is allowed. You will adjust this!
POSTURE_THRESHOLD = 0.60

print("Ergonomic Assistant is starting... Press 'q' to exit.")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Failed to capture video. Exiting...")
        break

    results = model.predict(frame, conf=0.5, verbose=False)

    if len(results[0].keypoints.xy) > 0:
        keypoints = results[0].keypoints.xy[0]
        
        # YOLOv8 Pose needs at least 7 points to find shoulders and nose safely
        if len(keypoints) >= 7:
            nose_x, nose_y = int(keypoints[0][0]), int(keypoints[0][1])  # Nose

            l_sholder_x, l_sholder_y = int(keypoints[5][0]), int(keypoints[5][1])
            r_sholder_x, r_sholder_y = int(keypoints[6][0]), int(keypoints[6][1])

            # Ensure points are actually detected (not 0,0)
            if l_sholder_x != 0 and r_sholder_x != 0 and nose_x != 0:
                mid_shoulder_x = int((l_sholder_x + r_sholder_x) / 2)
                mid_shoulder_y = int((l_sholder_y + r_sholder_y) / 2)

                neck_height = mid_shoulder_y - nose_y
                shoulder_width = abs(r_sholder_x - l_sholder_x)

                # Calculate Posture Ratio (Scale-invariant)
                if shoulder_width > 0:
                    posture_ratio = neck_height / shoulder_width

                    if posture_ratio < POSTURE_THRESHOLD:
                        status = "Slouching (Bad Posture)"
                        color = (0, 0, 255)  # Red
                    else:
                        status = "Good Posture"
                        color = (0, 255, 0)  # Green
                    
                    cv2.circle(frame, (nose_x, nose_y), 6, (255,255,0), -1)
                    cv2.circle(frame, (mid_shoulder_x, mid_shoulder_y), 6, (255,255,0), -1)

                    cv2.line(frame, (nose_x, nose_y), (mid_shoulder_x, mid_shoulder_y), color, 4)

                    cv2.putText(frame, f"Ratio: {posture_ratio:.2f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, status, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

    cv2.imshow('Ergonomic Assistant', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("Exiting Ergonomic Assistant...")
        break

cap.release()
cv2.destroyAllWindows()
