// Movimento do personagem (WASD relativo à câmera). O servidor limita a velocidade e corrige se precisar.
using UnityEngine;

namespace Cardinal
{
    public class Jogador : MonoBehaviour
    {
        public CameraTerceiraPessoa cam;
        public float velocidade = 7f;   // igual à VELOCIDADE_DE_CORRIDA do servidor
        public bool podeAndar = true;
        float altura, subida;   // pulo: só visual (o servidor cuida do chão, x e z)
        Animacao animacao;

        void Awake() { animacao = GetComponent<Animacao>(); }

        public Vector2 Chao { get { return new Vector2(transform.position.x, transform.position.z); } }

        void Update()
        {
            // pulo (Espaço): sobe e cai, sem mexer na posição no chão
            if (podeAndar && !Interface.Ocupada && altura <= 0.001f && Entrada.Apertou(Tecla.Espaco)) subida = 6.5f;
            if (altura > 0f || subida > 0f)
            {
                subida -= 20f * Time.deltaTime;
                altura = Mathf.Max(0f, altura + subida * Time.deltaTime);
                if (altura <= 0f) subida = 0f;
                var p = transform.position;
                transform.position = new Vector3(p.x, altura, p.z);
                if (animacao != null) animacao.NoAr(altura > 0f);
            }
            if (!podeAndar || cam == null || Interface.Ocupada) return;
            Vector3 dir = Vector3.zero;
            if (Entrada.Segura(Tecla.W)) dir += cam.Frente;
            if (Entrada.Segura(Tecla.S)) dir -= cam.Frente;
            if (Entrada.Segura(Tecla.D)) dir += cam.Direita;
            if (Entrada.Segura(Tecla.A)) dir -= cam.Direita;
            if (dir.sqrMagnitude > 0.01f)
            {
                dir.Normalize();
                transform.position += dir * velocidade * Time.deltaTime;
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(dir), 12f * Time.deltaTime);
            }
        }

        public void Corrigir(Vector2 p)
        {
            transform.position = new Vector3(p.x, altura, p.y);
        }

        public void Olhar(Vector3 ponto)
        {
            Vector3 d = ponto - transform.position;
            d.y = 0f;
            if (d.sqrMagnitude > 0.01f) transform.rotation = Quaternion.LookRotation(d);
        }
    }
}
