import cv2
import numpy as np
import math
import sys

print("--- STARTING SCRIPT ---")

print("Step 1: Connecting to Windows Audio...")
try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    volRange = volume.GetVolumeRange() 
    minVol, maxVol = volRange[0], volRange[1]
    
    def set_volume(per):
        try:
            vol = np.interp(per, [0, 100], [minVol, maxVol])
            volume.SetMasterVolumeLevel(vol, None)
        except Exception as e:
            pass
            
    print("Step 1 Complete: Audio Connected!")
except Exception as e:
    print(f"Step 1 Failed (Audio bypassed for now): {e}")
    def set_volume(per): pass

print("Step 2: Loading MediaPipe Hand Tracking...")
# Explicit imports to bypass the corrupted namespace bug
import mediapipe.python.solutions.hands as mp_hands
import mediapipe.python.solutions.drawing_utils as mp_draw

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)
print("Step 2 Complete: MediaPipe Loaded!")

print("Step 3: Turning on the Webcam...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("CRITICAL ERROR: Windows blocked the camera or another app is using it!")
else:
    print("Step 3 Complete: Camera is ON! Look for the popup window.")

vol_per = 0

while cap.isOpened():
    success, img = cap.read()
    if not success:
        continue

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # Process hands
    results = hands.process(img_rgb)
    
    if results.multi_hand_landmarks:
        for hand_lms in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_lms, mp_hands.HAND_CONNECTIONS)
            h, w, c = img.shape
            
            thumb = hand_lms.landmark[4]
            index = hand_lms.landmark[8]
            
            x1, y1 = int(thumb.x * w), int(thumb.y * h)
            x2, y2 = int(index.x * w), int(index.y * h)
            
            cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), 3)
            
            distance = math.hypot(x2 - x1, y2 - y1)
            vol_per = np.interp(distance, [20, 200], [0, 100])
            vol_per = int(np.clip(vol_per, 0, 100))
            
            set_volume(vol_per)
            
            if distance < 20:
                cv2.circle(img, ((x1+x2)//2, (y1+y2)//2), 10, (0, 255, 0), cv2.FILLED)

    cv2.putText(img, f'Volume: {vol_per}%', (40, 50), cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 3)
    cv2.imshow("Hand Gesture Volume Control", img)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()