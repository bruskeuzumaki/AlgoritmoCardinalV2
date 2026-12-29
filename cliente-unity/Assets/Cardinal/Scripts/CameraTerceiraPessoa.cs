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
        float distanciaSuave = 9f;
        Vector3 focoSuave;
        bool iniciado;

        public Vector3 Frente { get { return Quaternion.Euler(0f, yaw, 0f) * Vector3.forward; } }
        public Vector3 Direita { get { return Quaternion.Euler(0f, yaw, 0f) * Vector3.right; } }

        void LateUpdate()
        {
            if (alvo == null) return;
            if (Entrada.BotaoDireito && !Interface.Ocupada)
            {
                Vector2 d = Entrada.MovimentoDoMouse;
                yaw += d.x * sensibilidade;
                pitch = Mathf.Clamp(pitch - d.y * sensibilidade, 5f, 75f);
            }
            if (!Interface.Ocupada) distancia = Mathf.Clamp(distancia - Entrada.Rolagem * 1.2f, 3f, 20f);
            distanciaSuave = Mathf.Lerp(distanciaSuave, distancia, 10f * Time.deltaTime);   // zoom suave
            Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
            Vector3 foco = alvo.position + Vector3.up * 1.6f;
            if (!iniciado) { focoSuave = foco; iniciado = true; }
            focoSuave = Vector3.Lerp(focoSuave, foco, 14f * Time.deltaTime);                // segue sem tranco (inclusive o pulo)
            Vector3 pos = focoSuave - rot * Vector3.forward * distanciaSuave;
            if (pos.y < 0.4f) pos.y = 0.4f;                                                 // não atravessa o chão
            transform.position = pos;
            transform.LookAt(focoSuave);
        }
    }
}
