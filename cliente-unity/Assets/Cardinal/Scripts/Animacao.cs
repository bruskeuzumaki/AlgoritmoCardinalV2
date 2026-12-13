// Liga o movimento ao Animator do modelo (se houver): "Velocidade" (float) e "Atacar" (gatilho).
// O controlador é criado pelo menu de montar a cena a partir dos clipes do modelo (parado, correndo, atacando).
using System.Collections.Generic;
using UnityEngine;

namespace Cardinal
{
    public class Animacao : MonoBehaviour
    {
        Vector3 anterior;
        float velocidade;
        readonly HashSet<string> parametros = new HashSet<string>();
        Animator animador;

        Animator Animador
        {
            get
            {
                if (animador == null || !animador.isActiveAndEnabled)
                {
                    animador = null;
                    foreach (var a in GetComponentsInChildren<Animator>())
                        if (a.isActiveAndEnabled && a.runtimeAnimatorController != null) { animador = a; break; }
                    parametros.Clear();
                    if (animador != null) foreach (var p in animador.parameters) parametros.Add(p.name);
                }
                return animador;
            }
        }

        void Start() { anterior = transform.position; }

        void Update()
        {
            Vector3 d = transform.position - anterior;
            d.y = 0f;
            anterior = transform.position;
            float v = Time.deltaTime > 0f ? d.magnitude / Time.deltaTime : 0f;
            velocidade = Mathf.Lerp(velocidade, v, 12f * Time.deltaTime);
            var a = Animador;
            if (a != null && parametros.Contains("Velocidade")) a.SetFloat("Velocidade", velocidade);
        }

        public void Atacar()
        {
            var a = Animador;
            if (a != null && parametros.Contains("Atacar")) a.SetTrigger("Atacar");
        }
    }
}
