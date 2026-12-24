using UnityEngine;
using UnityEngine.InputSystem;

namespace HangingWoman
{
    /// <summary>Keyboard + mouse or gamepad, polled directly so there is nothing to configure.</summary>
    public static class GameInput
    {
        const float MouseDegrees = 0.075f, StickDegrees = 150f;

        public static Vector2 Move
        {
            get
            {
                Vector2 v = Vector2.zero;
                Keyboard k = Keyboard.current;
                if (k != null)
                {
                    if (k.wKey.isPressed || k.upArrowKey.isPressed) v.y += 1f;
                    if (k.sKey.isPressed || k.downArrowKey.isPressed) v.y -= 1f;
                    if (k.dKey.isPressed || k.rightArrowKey.isPressed) v.x += 1f;
                    if (k.aKey.isPressed || k.leftArrowKey.isPressed) v.x -= 1f;
                }
                if (Gamepad.current != null) v += Gamepad.current.leftStick.ReadValue();
                return Vector2.ClampMagnitude(v, 1f);
            }
        }

        /// <summary>Degrees to turn this frame: x right, y up.</summary>
        public static Vector2 Look
        {
            get
            {
                Vector2 v = Vector2.zero;
                if (Mouse.current != null) v += Mouse.current.delta.ReadValue() * MouseDegrees;
                if (Gamepad.current != null) v += Gamepad.current.rightStick.ReadValue() * (StickDegrees * Time.deltaTime);
                return v;
            }
        }

        public static bool LookBack =>
            (Keyboard.current != null && Keyboard.current.qKey.isPressed) ||
            (Mouse.current != null && Mouse.current.rightButton.isPressed) ||
            (Gamepad.current != null && Gamepad.current.leftShoulder.isPressed);

        public static bool Continue =>
            (Keyboard.current != null && Keyboard.current.anyKey.wasPressedThisFrame && !Keyboard.current.escapeKey.wasPressedThisFrame) ||
            (Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame) ||
            (Gamepad.current != null && Gamepad.current.buttonSouth.wasPressedThisFrame);

        public static bool Pause =>
            (Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame) ||
            (Gamepad.current != null && Gamepad.current.startButton.wasPressedThisFrame);

        public static bool Restart =>
            (Keyboard.current != null && Keyboard.current.rKey.wasPressedThisFrame) ||
            (Gamepad.current != null && Gamepad.current.buttonNorth.wasPressedThisFrame);

        public static bool Quit =>
            (Keyboard.current != null && Keyboard.current.xKey.wasPressedThisFrame) ||
            (Gamepad.current != null && Gamepad.current.selectButton.wasPressedThisFrame);
    }
}
