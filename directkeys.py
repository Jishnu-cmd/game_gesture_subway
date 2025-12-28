import ctypes
import time

SendInput = ctypes.windll.user32.SendInput

# Hardware Scan Codes (Set 1) for Arrow Keys
left_pressed  = 0x4B  # Left Arrow
up_pressed    = 0x48  # Up Arrow
right_pressed = 0x4D  # Right Arrow
down_pressed  = 0x50  # Down Arrow

# C struct redefinitions 
PUL = ctypes.POINTER(ctypes.c_ulong)

class KeyBdInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class HardwareInput(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong),
                ("wParamL", ctypes.c_short),
                ("wParamH", ctypes.c_ushort)]

class MouseInput(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput),
                ("mi", MouseInput),
                ("hi", HardwareInput)]

class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong),
                ("ii", Input_I)]

# Functions to simulate key press and release
def PressKey(scanCode):
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    # KEYEVENTF_SCANCODE = 0x0008
    ii_.ki = KeyBdInput(0, scanCode, 0x0008, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(1), ii_)
    SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))

def ReleaseKey(scanCode):
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    # KEYEVENTF_SCANCODE = 0x0008 | KEYEVENTF_KEYUP = 0x0002
    ii_.ki = KeyBdInput(0, scanCode, 0x0008 | 0x0002, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(1), ii_)
    SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))

# Test Run
if __name__ == '__main__':
    while True:
        print("Jump (UP)")
        PressKey(up_pressed)
        time.sleep(0.1)
        ReleaseKey(up_pressed)
        time.sleep(1)

        print("Left")
        PressKey(left_pressed)
        time.sleep(0.1)
        ReleaseKey(left_pressed)
        time.sleep(1)

        print("Right")
        PressKey(right_pressed)
        time.sleep(0.1)
        ReleaseKey(right_pressed)
        time.sleep(1)

        print("Slide (DOWN)")
        PressKey(down_pressed)
        time.sleep(0.1)
        ReleaseKey(down_pressed)
        time.sleep(1)
