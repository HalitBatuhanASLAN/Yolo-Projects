from ultralytics import YOLO
import cv2

model = YOLO('yolov8n-pose.pt')

cam = cv2.VideoCapture(0)

while True:
    ret, frame = cam.read()
    if not ret:
        break

    results = model.predict(frame,conf=0.5,verbose=False)

    selected_frame = results[0].plot()
    cv2.imshow('Skeleton Detection', selected_frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cam.release()
cv2.destroyAllWindows()
