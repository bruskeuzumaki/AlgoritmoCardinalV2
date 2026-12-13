// Câmera em terceira pessoa estilo MMO: segure o botão direito para girar, role para aproximar.
using UnityEngine;

namespace Cardinal
{
    public class CameraTerceiraPessoa : MonoBehaviour
    {
        public Transform alvo;
        public float distancia = 9f;
        public float yaw = 0f;
        public float pitch = 22f;
        public float sensibilidade = 0.15f;

        public Vector3 Frente { get { return Quaternion.Euler(0f, yaw, 0f) * Vector3.forward; } }
        public Vector3 Direita { get { return Quaternion.Euler(0f, yaw, 0f) * Vector3.right; } }

        void LateUpdate()
        {
            if (alvo == null) return;
            if (Entrada.BotaoDireito)
            {
                Vector2 d = Entrada.MovimentoDoMouse;
                yaw += d.x * sensibilidade;
                pitch = Mathf.Clamp(pitch - d.y * sensibilidade, 5f, 75f);
            }
            distancia = Mathf.Clamp(distancia - Entrada.Rolagem, 3f, 20f);
            Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
            Vector3 foco = alvo.position + Vector3.up * 1.6f;
            transform.position = foco - rot * Vector3.forward * distancia;
            transform.LookAt(foco);
        }
    }
}
