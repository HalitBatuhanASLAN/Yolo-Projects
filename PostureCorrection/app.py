import gradio as gr
import cv2
import math
from ultralytics import YOLO

# 1. Pose (İskelet) Modelini Yüklüyoruz
model = YOLO('yolov8n-pose.pt')

# --- MATEMATİKSEL FONKSİYONLAR ---
def calculate_angle(a, b, c):
    radians = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(a[1] - b[1], a[0] - b[0])
    angle = math.degrees(radians)
    angle = abs(angle)
    if angle > 180.0:
        angle = 360.0 - angle
    return angle

# 2. ANA ANALİZ FONKSİYONU
def ergonomi_analizi(img, kamera_acisi):
    if img is None:
        return None
    
    # YOLO'ya resmi gönderip iskeleti çıkarıyoruz
    sonuclar = model.predict(source=img, conf=0.50, verbose=False)
    frame = sonuclar[0].plot() # YOLO'nun çizdiği renkli iskeleti al
    
    # Eğer iskelet (insan) bulunamazsa direkt resmi geri döndür
    if len(sonuclar[0].keypoints.xy) == 0:
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
    keypoints = sonuclar[0].keypoints.xy[0]

    # --- SEÇENEK 1: KARŞIDAN GÖRÜNÜM (FRONTAL) ---
    if kamera_acisi == "Karşıdan Görünüm (Deneysel)":
        if len(keypoints) >= 7:
            nose_x, nose_y = int(keypoints[0][0]), int(keypoints[0][1])
            l_eye_x = int(keypoints[1][0])
            r_eye_x = int(keypoints[2][0])
            l_shoulder_x, l_shoulder_y = int(keypoints[5][0]), int(keypoints[5][1])
            r_shoulder_x, r_shoulder_y = int(keypoints[6][0]), int(keypoints[6][1])

            if l_eye_x != 0 and r_eye_x != 0 and l_shoulder_x != 0 and r_shoulder_x != 0:
                mid_shoulder_y = int((l_shoulder_y + r_shoulder_y) / 2)
                shoulder_width = abs(l_shoulder_x - r_shoulder_x)
                face_scale = abs(l_eye_x - r_eye_x)
                neck_height = mid_shoulder_y - nose_y

                if shoulder_width > 0:
                    current_posture_ratio = neck_height / shoulder_width
                    # Kalibrasyon formülümüz
                    dynamic_threshold = 0.65 - (0.005 * face_scale)

                    if current_posture_ratio < dynamic_threshold:
                        status = "KAMBUR DURUS! (DIK DUR)"
                        color = (0, 0, 255) # Kırmızı
                    else:
                        status = "HARIKA DURUS"
                        color = (0, 255, 0) # Yeşil

                    cv2.putText(frame, f"Oran: {current_posture_ratio:.2f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(frame, status, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

    # --- SEÇENEK 2: YANDAN GÖRÜNÜM (PROFILE) ---
    elif kamera_acisi == "Yandan Görünüm (Klinik Standart)":
        if len(keypoints) >= 13:
            l_ear = (int(keypoints[3][0]), int(keypoints[3][1]))
            l_shoulder = (int(keypoints[5][0]), int(keypoints[5][1]))
            l_hip = (int(keypoints[11][0]), int(keypoints[11][1]))
            
            r_ear = (int(keypoints[4][0]), int(keypoints[4][1]))
            r_shoulder = (int(keypoints[6][0]), int(keypoints[6][1]))
            r_hip = (int(keypoints[12][0]), int(keypoints[12][1]))

            ear, shoulder, hip = (0,0), (0,0), (0,0)
            if r_ear[0] != 0 and r_shoulder[0] != 0 and r_hip[0] != 0:
                ear, shoulder, hip = r_ear, r_shoulder, r_hip
            elif l_ear[0] != 0 and l_shoulder[0] != 0 and l_hip[0] != 0:
                ear, shoulder, hip = l_ear, l_shoulder, l_hip

            if ear[0] != 0 and shoulder[0] != 0 and hip[0] != 0:
                posture_angle = calculate_angle(ear, shoulder, hip)

                if posture_angle < 150.0:
                    status = "KAMBUR DURUS! (DIK DUR)"
                    color = (0, 0, 255) 
                else:
                    status = "HARIKA DURUS"
                    color = (0, 255, 0) 

                cv2.putText(frame, f"Aci: {posture_angle:.1f} derece", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(frame, status, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

# 3. MODERN WEB ARAYÜZÜ (Gradio)
with gr.Blocks(theme=gr.themes.Soft()) as arayuz:
    gr.Markdown("# 🧘‍♂️ Yapay Zeka Ergonomi ve Duruş Asistanı")
    gr.Markdown("""
    Masa başında çalışırken duruş bozukluklarını tespit eden akıllı asistan. 
    Lütfen kameranızın açısını seçin ve fotoğrafınızı çekin/yükleyin.
    """)
    
    with gr.Row():
        with gr.Column():
            # Kullanıcıya Kamera Açısını Seçtiriyoruz!
            kamera_secimi = gr.Radio(
                choices=["Karşıdan Görünüm (Deneysel)", "Yandan Görünüm (Klinik Standart)"], 
                value="Yandan Görünüm (Klinik Standart)", 
                label="Kamera Açınızı Seçin"
            )
            girdi_foto = gr.Image(sources=["upload", "webcam"], type="numpy", label="Kamerayı Aç / Fotoğraf Yükle")
            analiz_butonu = gr.Button("Duruşumu Analiz Et 🔍", variant="primary")
            
        with gr.Column():
            cikti_foto = gr.Image(type="numpy", label="Yapay Zeka Analiz Sonucu")
            
    analiz_butonu.click(fn=ergonomi_analizi, inputs=[girdi_foto, kamera_secimi], outputs=cikti_foto)

if __name__ == "__main__":
    arayuz.launch()