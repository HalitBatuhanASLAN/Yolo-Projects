import cv2
from ultralytics import YOLO
import math

model = YOLO('yolov8n-pose.pt')
cam = cv2.VideoCapture(0)

POSTURE_ANGLE_THRESHOLD = 150.0

def calculate_angle(a, b, c):
    radians = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(a[1] - b[1], a[0] - b[0])
    angle = math.degrees(radians)
    angle = abs(angle)
    if angle > 180.0:
        angle = 360 - angle
    return angle

print("Ergonomic Assistant (Profile View) is starting...")
print("Please place the camera to your SIDE. Press 'q' to exit.")

while True:
    ret, frame = cam.read()
    if not ret:
        print("Failed to capture video. Exiting...")
        break

    results = model.predict(frame, conf = 0.5, verbose = False)
    if(len(results[0].keypoints.xy)) > 0:
        keypoints = results[0].keypoints.xy[0]

        if len(keypoints) >= 13:
            # Left side points
            l_ear = int(keypoints[3][0]), int(keypoints[3][1])
            l_sholder = int(keypoints[5][0]), int(keypoints[5][1])
            l_hip = int(keypoints[11][0]), int(keypoints[11][1])

            # Right side points
            r_ear = int(keypoints[4][0]), int(keypoints[4][1])
            r_sholder = int(keypoints[6][0]), int(keypoints[6][1])
            r_hip = int(keypoints[12][0]), int(keypoints[12][1])

            # 3. Determine which side is facing the camera (pick the one with valid coordinates)
            ear, shoulder, hip = (0,0), (0,0), (0,0)
            if l_ear[0] != 0 and l_sholder[0] != 0 and l_hip[0] != 0:
                ear, shoulder, hip = l_ear, l_sholder, l_hip
            elif r_ear[0] != 0 and r_sholder[0] != 0 and r_hip[0] != 0:
                ear, shoulder, hip = r_ear, r_sholder, r_hip

            if ear[0] != 0 and shoulder[0] != 0 and hip[0] != 0:
                posture_angle = calculate_angle(ear, shoulder, hip)

                if posture_angle < POSTURE_ANGLE_THRESHOLD:
                    status = "Slouching(Bad Posture)"
                    color = (0, 0, 255)  # Red
                else:
                    status = "Good Posture"
                    color = (0, 255, 0)  # Green
                
                # --- Visuals ---
                # Draw the points and the angle lines
                cv2.circle(frame, ear, 6, (255, 255, 0), -1)
                cv2.circle(frame, shoulder, 6, (255, 255, 0), -1)
                cv2.circle(frame, hip, 6, (255, 255, 0), -1)
                
                cv2.line(frame, ear, shoulder, color, 4)
                cv2.line(frame, shoulder, hip, color, 4)

                cv2.putText(frame, f"Angle: {posture_angle:.1f} deg", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(frame, status, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

    cv2.imshow("Ergonomic Assistant (Profile View)", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
cam.release()
cv2.destroyAllWindows()
