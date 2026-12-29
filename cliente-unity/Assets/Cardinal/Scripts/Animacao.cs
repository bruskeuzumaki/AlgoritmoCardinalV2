// Liga o que acontece no jogo ao Animator do modelo (se houver). O movimento vai pelo parâmetro "Velocidade"; as ações
// (golpe de cada habilidade, conjurar, levar golpe, pular, cair) são estados chamados pelo nome. O controlador é criado
// pelo menu de montar a cena; estado que o modelo não tem é ignorado.
using System.Collections.Generic;
using UnityEngine;

namespace Cardinal
{
    public class Animacao : MonoBehaviour
    {
        const string Camada = "Base Layer.";
        Vector3 anterior;
        float velocidade;
        bool caido, conjurando, noAr;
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

        // toca um estado desde o começo; devolve falso se o modelo não o tem
        bool Tocar(string estado, float mistura)
        {
            var a = Animador;
            int id = Animator.StringToHash(Camada + estado);
            if (a == null || !a.HasState(0, id)) return false;
            a.CrossFadeInFixedTime(id, mistura, 0, 0f);
            return true;
        }

        bool Em(string estado)
        {
            var a = Animador;
            if (a == null) return false;
            // no meio de uma mistura, vale o estado para onde está indo
            return (a.IsInTransition(0) ? a.GetNextAnimatorStateInfo(0) : a.GetCurrentAnimatorStateInfo(0)).IsName(Camada + estado);
        }

        // --- o que o jogo chama ---
        public void Golpe(string habilidade)
        {
            if (caido) return;
            conjurando = false;
            if (!string.IsNullOrEmpty(habilidade) && Tocar("Golpe " + habilidade, 0.05f)) return;
            if (!Tocar("Golpe", 0.05f)) Bote();
        }

        public void Atacar() { Golpe(null); }

        // só reage se estiver parado: levar dano não corta o próprio golpe nem a corrida
        public void Ferido() { if (!caido && !conjurando && !noAr && Em("Parado")) Tocar("Ferido", 0.05f); }

        public void Conjurar(bool sim)
        {
            if (sim == conjurando || caido) return;
            conjurando = sim;
            if (sim) Tocar("Conjurando", 0.15f);
            else if (Em("Conjurando")) Tocar("Parado", 0.15f);
        }

        public void NoAr(bool sim)
        {
            if (sim == noAr || caido) return;
            noAr = sim;
            if (sim) Tocar("No ar", 0.08f);
            else if (!Em("No ar")) return;                        // já está em outra ação (golpeou no ar)
            else if (velocidade > 0.5f) Tocar("Correndo", 0.1f);
            else if (!Tocar("Pouso", 0.05f)) Tocar("Parado", 0.1f);
        }

        public void Caido(bool sim)
        {
            if (sim == caido) return;
            caido = sim;
            conjurando = noAr = false;
            if (sim) Tocar("Caido", 0.1f);
            else Tocar("Parado", 0.2f);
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

        void Bote()
        {
            TerminarBote();
            bote = CorpoVisivel();
            if (bote == null) return;
            boteOrigem = bote.localPosition;
            boteT = 0f;
        }
    }
}
