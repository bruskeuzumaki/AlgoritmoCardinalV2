// Teclado e mouse num só lugar. Funciona com o Input System novo (padrão do Unity 6) e com o antigo.
// Quando o VR chegar, é aqui que entra o controle de mão (o resto do cliente não muda).
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace Cardinal
{
    public enum Tecla { W, A, S, D, M, E, F, R, N, Z, X, C, Esquerda, Direita, Tab, Enter, Esc, Espaco, N1, N2, N3, N4, N5, N6, N7, N8, N9, N0 }

    public static class Entrada
    {
#if ENABLE_INPUT_SYSTEM
        static Key Mapa(Tecla t)
        {
            switch (t)
            {
                case Tecla.W: return Key.W;
                case Tecla.A: return Key.A;
                case Tecla.S: return Key.S;
                case Tecla.D: return Key.D;
                case Tecla.M: return Key.M;
                case Tecla.E: return Key.E;
                case Tecla.F: return Key.F;
                case Tecla.R: return Key.R;
                case Tecla.N: return Key.N;
                case Tecla.Z: return Key.Z;
                case Tecla.X: return Key.X;
                case Tecla.C: return Key.C;
                case Tecla.Esquerda: return Key.LeftArrow;
                case Tecla.Direita: return Key.RightArrow;
                case Tecla.Tab: return Key.Tab;
                case Tecla.Enter: return Key.Enter;
                case Tecla.Esc: return Key.Escape;
                case Tecla.Espaco: return Key.Space;
                case Tecla.N1: return Key.Digit1;
                case Tecla.N2: return Key.Digit2;
                case Tecla.N3: return Key.Digit3;
                case Tecla.N4: return Key.Digit4;
                case Tecla.N5: return Key.Digit5;
                case Tecla.N6: return Key.Digit6;
                case Tecla.N7: return Key.Digit7;
                case Tecla.N8: return Key.Digit8;
                case Tecla.N9: return Key.Digit9;
                default: return Key.Digit0;
            }
        }

        public static bool Segura(Tecla t) { return Keyboard.current != null && Keyboard.current[Mapa(t)].isPressed; }
        public static bool Apertou(Tecla t) { return Keyboard.current != null && Keyboard.current[Mapa(t)].wasPressedThisFrame; }
        public static bool Soltou(Tecla t) { return Keyboard.current != null && Keyboard.current[Mapa(t)].wasReleasedThisFrame; }
        public static bool BotaoEsquerdo { get { return Mouse.current != null && Mouse.current.leftButton.isPressed; } }
        public static bool BotaoDireito { get { return Mouse.current != null && Mouse.current.rightButton.isPressed; } }
        public static bool CliqueEsquerdo { get { return Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame; } }
        public static Vector2 MovimentoDoMouse { get { return Mouse.current != null ? Mouse.current.delta.ReadValue() : Vector2.zero; } }
        public static Vector2 PosicaoDoMouse { get { return Mouse.current != null ? Mouse.current.position.ReadValue() : Vector2.zero; } }
        public static float Rolagem
        {
            get
            {
                if (Mouse.current == null) return 0f;
                float y = Mouse.current.scroll.ReadValue().y;
                return Mathf.Abs(y) < 0.01f ? 0f : Mathf.Sign(y);
            }
        }
#else
        static KeyCode Mapa(Tecla t)
        {
            switch (t)
            {
                case Tecla.W: return KeyCode.W;
                case Tecla.A: return KeyCode.A;
                case Tecla.S: return KeyCode.S;
                case Tecla.D: return KeyCode.D;
                case Tecla.M: return KeyCode.M;
                case Tecla.E: return KeyCode.E;
                case Tecla.F: return KeyCode.F;
                case Tecla.R: return KeyCode.R;
                case Tecla.N: return KeyCode.N;
                case Tecla.Z: return KeyCode.Z;
                case Tecla.X: return KeyCode.X;
                case Tecla.C: return KeyCode.C;
                case Tecla.Esquerda: return KeyCode.LeftArrow;
                case Tecla.Direita: return KeyCode.RightArrow;
                case Tecla.Tab: return KeyCode.Tab;
                case Tecla.Enter: return KeyCode.Return;
                case Tecla.Esc: return KeyCode.Escape;
                case Tecla.Espaco: return KeyCode.Space;
                case Tecla.N1: return KeyCode.Alpha1;
                case Tecla.N2: return KeyCode.Alpha2;
                case Tecla.N3: return KeyCode.Alpha3;
                case Tecla.N4: return KeyCode.Alpha4;
                case Tecla.N5: return KeyCode.Alpha5;
                case Tecla.N6: return KeyCode.Alpha6;
                case Tecla.N7: return KeyCode.Alpha7;
                case Tecla.N8: return KeyCode.Alpha8;
                case Tecla.N9: return KeyCode.Alpha9;
                default: return KeyCode.Alpha0;
            }
        }

        public static bool Segura(Tecla t) { return Input.GetKey(Mapa(t)); }
        public static bool Apertou(Tecla t) { return Input.GetKeyDown(Mapa(t)); }
        public static bool Soltou(Tecla t) { return Input.GetKeyUp(Mapa(t)); }
        public static bool BotaoEsquerdo { get { return Input.GetMouseButton(0); } }
        public static bool BotaoDireito { get { return Input.GetMouseButton(1); } }
        public static bool CliqueEsquerdo { get { return Input.GetMouseButtonDown(0); } }
        public static Vector2 MovimentoDoMouse { get { return new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) * 10f; } }
        public static Vector2 PosicaoDoMouse { get { return Input.mousePosition; } }
        public static float Rolagem { get { float y = Input.mouseScrollDelta.y; return Mathf.Abs(y) < 0.01f ? 0f : Mathf.Sign(y); } }
#endif
    }
}
