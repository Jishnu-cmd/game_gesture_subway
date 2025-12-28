# main.py
import time
from collections import deque

import cv2
import mediapipe as mp

# import your directkeys (must use the hardware scan-code version)
from directkeys import left_pressed, right_pressed, up_pressed, down_pressed, PressKey, ReleaseKey

# -------- CONFIG --------
CAM_SRC = 0
CAM_W, CAM_H = 320, 240           # lower -> faster
MAX_HANDS = 1
MODEL_COMPLEXITY = 0
MIN_DETECT_CONF = 0.5
MIN_TRACK_CONF = 0.5

FRAMES_STABLE = 3                 # same finger count for this many frames -> accept
TAP_HOLD = 0.06                   # how long to hold key when "tapping" (seconds)
COOLDOWN = 0.45                   # seconds between allowed gesture triggers
TIP_IDS = [4, 8, 12, 16, 20]      # landmarks for tips (thumb, index, middle, ring, pinky)
# ------------------------

mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

def tap_key(scan_code, hold=TAP_HOLD):
    """Press and release a key quickly (simulate a tap)."""
    try:
        PressKey(scan_code)
        time.sleep(hold)
        ReleaseKey(scan_code)
    except Exception as e:
        print("Error tapping key:", e)

def count_index_to_pinky_up(lmList):
    """
    Count only the 4 fingers (index, middle, ring, pinky) as 'up' when tip y < pip y.
    lmList is a list indexed by landmark id: each item [id, x, y].
    Returns integer from 0..4.
    """
    if not lmList or len(lmList) < 21:
        return 0
    cnt = 0
    # For index..pinky, compare tip (tip id) y with pip (tip-2) y
    for i in range(1, 5):
        tip = TIP_IDS[i]         # 8,12,16,20
        pip = TIP_IDS[i] - 2     # 6,10,14,18
        # find by id position in lmList (lmList indexed by id)
        # We'll assume lmList is arranged as [id, x, y] for every id in order; convert to simple arrays:
    # Create quick lookup arrays:
    xs = [0]*21
    ys = [0]*21
    for item in lmList:
        idx, x, y = item
        xs[idx] = x
        ys[idx] = y
    for i in range(1, 5):
        tip = TIP_IDS[i]
        pip = TIP_IDS[i] - 2
        # if tip y is less (higher on image) than pip y, finger is up
        if ys[tip] != 0 and ys[pip] != 0 and ys[tip] < ys[pip]:
            cnt += 1
    return cnt

def main():
    cam = cv2.VideoCapture(CAM_SRC)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    time.sleep(0.1)

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=MAX_HANDS,
        model_complexity=MODEL_COMPLEXITY,
        min_detection_confidence=MIN_DETECT_CONF,
        min_tracking_confidence=MIN_TRACK_CONF,
    )

    last_trigger = 0.0
    recent_counts = deque(maxlen=FRAMES_STABLE)
    last_action_text = "None"

    try:
        while True:
            ret, frame = cam.read()
            if not ret or frame is None:
                time.sleep(0.01)
                continue

            # Mirror so movements feel natural
            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape

            # Process with MediaPipe
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = hands.process(rgb)
            rgb.flags.writeable = True

            lmList = []
            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                for idx, lm in enumerate(hand_landmarks.landmark):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lmList.append([idx, cx, cy])
                # Optional drawing (comment out to improve speed)
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            # Count fingers (index->pinky only)
            finger_count = count_index_to_pinky_up(lmList)
            recent_counts.append(finger_count)

            # Compute stable count (all values equal)
            stable_count = None
            if len(recent_counts) == FRAMES_STABLE and len(set(recent_counts)) == 1:
                stable_count = recent_counts[-1]

            action_taken = False
            now = time.time()
            if stable_count is not None and (now - last_trigger) > COOLDOWN:
                # map stable_count 1..4 to actions:
                if stable_count == 1:
                    # LEFT
                    tap_key(left_pressed)
                    last_action_text = "LEFT"
                    last_trigger = now
                    action_taken = True
                elif stable_count == 2:
                    # RIGHT
                    tap_key(right_pressed)
                    last_action_text = "RIGHT"
                    last_trigger = now
                    action_taken = True
                elif stable_count == 3:
                    # JUMP
                    tap_key(up_pressed)
                    last_action_text = "JUMP"
                    last_trigger = now
                    action_taken = True
                elif stable_count == 4:
                    # SLIDE
                    tap_key(down_pressed)
                    last_action_text = "SLIDE"
                    last_trigger = now
                    action_taken = True

                # clear recent_counts so we don't immediately retrigger
                if action_taken:
                    recent_counts.clear()

            # If no hand -> clear buffer
            if not lmList:
                recent_counts.clear()

            # HUD / Debug overlay
            cv2.rectangle(frame, (0, 0), (270, 80), (0, 0, 0), -1)
            cv2.putText(frame, f"Index-Pinky Up: {finger_count}", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(frame, f"Stable Req: {FRAMES_STABLE}", (8, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            cd = max(0.0, round(COOLDOWN - (time.time() - last_trigger), 2))
            cv2.putText(frame, f"Cooldown: {cd}s", (8, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            cv2.putText(frame, f"Last: {last_action_text}", (120, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

            cv2.imshow("Gesture -> Subway (press q to quit)", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except Exception as e:
        print("Error:", e)

    finally:
        # cleanup: ensure no stuck keys (taps shouldn't leave keys down, but safe)
        try: ReleaseKey(left_pressed)
        except: pass
        try: ReleaseKey(right_pressed)
        except: pass
        try: ReleaseKey(up_pressed)
        except: pass
        try: ReleaseKey(down_pressed)
        except: pass

        hands.close()
        cam.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()