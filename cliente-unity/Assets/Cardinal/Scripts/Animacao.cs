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

        // Modelo sem clipe de ataque (o lobo do pacote grátis, as formas simples): um bote curto para a frente.
        Transform bote;
        Vector3 boteOrigem;
        float boteT = 1f;

        Transform CorpoVisivel()
        {
            var m = GetComponent<ModelosDeMonstro>();
            if (m == null) return null;
            foreach (var p in m.modelos) if (p.modelo != null && p.modelo.activeSelf) return p.modelo.transform;
            return m.padrao != null ? m.padrao.transform : null;
        }

        void TerminarBote()
        {
            if (bote != null) bote.localPosition = boteOrigem;
            bote = null;
            boteT = 1f;
        }

        void OnDisable() { TerminarBote(); }

        void Update()
        {
            Vector3 d = transform.position - anterior;
            d.y = 0f;
            anterior = transform.position;
            float v = Time.deltaTime > 0f ? d.magnitude / Time.deltaTime : 0f;
            velocidade = Mathf.Lerp(velocidade, v, 12f * Time.deltaTime);
            var a = Animador;
            if (a != null && parametros.Contains("Velocidade")) a.SetFloat("Velocidade", velocidade);
            if (bote != null)
            {
                boteT += Time.deltaTime / 0.3f;
                if (boteT >= 1f) TerminarBote();
                else bote.localPosition = boteOrigem + Vector3.forward * (0.7f * Mathf.Sin(boteT * Mathf.PI));
            }
        }

        public void Atacar()
        {
            var a = Animador;
            if (a != null && parametros.Contains("Atacar")) { a.SetTrigger("Atacar"); return; }
            TerminarBote();
            bote = CorpoVisivel();
            if (bote == null) return;
            boteOrigem = bote.localPosition;
            boteT = 0f;
        }
    }
}
