// HUD estilo MMO montado por código (uGUI): retratos do jogador e do alvo, barra de conjuração,
// barra de ações com recargas, registro de combate, avisos e números flutuantes.
// Segue o design "Algoritmo Cardinal: HUD estilo WoW". Feito em código para não depender de prefabs:
// quando o visual estiver decidido, dá para trocar por arte de verdade sem mexer na lógica.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Cardinal
{
    public class Hud : MonoBehaviour
    {
        static readonly Color Moldura = new Color32(0x1d, 0x16, 0x11, 235);
        static readonly Color Ouro = new Color32(0xf2, 0xc3, 0x5a, 255);
        static readonly Color TextoClaro = new Color32(0xf3, 0xea, 0xd8, 255);
        static readonly Color Suave = new Color32(0xc9, 0xb8, 0x9c, 255);
        static readonly Color Fundo = new Color32(0x12, 0x0d, 0x0a, 255);

        class Slot { public string id; public RectTransform caixa; public Image sombra; public Text recarga; public float conjuracao; }
        class Flutuante { public Text texto; public Vector3 mundo; public float vida; }

        Font fonte;
        RectTransform raiz;
        RectTransform vidaJ, calorJ, vidaA, conjPreench;
        Text vidaJTxt, calorJTxt, nomeA, vidaATxt, conjTxt, registro, erro, mensagem, fimTitulo, fimTexto;
        RectTransform painelAlvo, painelConj, painelFim;
        readonly List<Slot> slots = new List<Slot>();
        readonly List<Flutuante> flutuantes = new List<Flutuante>();
        readonly List<string> linhas = new List<string>();
        float erroAte;

        void Awake()
        {
            fonte = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            var go = new GameObject("HUD", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler));
            var canvas = go.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var escala = go.GetComponent<CanvasScaler>();
            escala.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            escala.referenceResolution = new Vector2(1600, 900);
            escala.matchWidthOrHeight = 0.5f;
            raiz = (RectTransform)go.transform;

            // retrato do jogador (alto, esquerda)
            var pj = Caixa(raiz, "Jogador", new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, -24), new Vector2(330, 96), Moldura);
            Rotulo(pj, "Você", 17, Ouro, TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(12, -8), new Vector2(300, 24));
            vidaJ = Barra(pj, new Vector2(12, -38), new Vector2(306, 18), new Color32(0x3f, 0xbf, 0x5a, 255), out vidaJTxt);
            calorJ = Barra(pj, new Vector2(12, -62), new Vector2(306, 14), new Color32(0xf0, 0x7a, 0x1e, 255), out calorJTxt);

            // retrato do alvo
            painelAlvo = Caixa(raiz, "Alvo", new Vector2(0, 1), new Vector2(0, 1), new Vector2(372, -24), new Vector2(300, 72), Moldura);
            nomeA = Rotulo(painelAlvo, "", 17, new Color32(0xff, 0x8a, 0x7a, 255), TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(12, -8), new Vector2(280, 24));
            vidaA = Barra(painelAlvo, new Vector2(12, -38), new Vector2(276, 18), new Color32(0xd2, 0x3b, 0x2e, 255), out vidaATxt);
            painelAlvo.gameObject.SetActive(false);

            // barra de conjuração (acima da barra de ações)
            painelConj = Caixa(raiz, "Conjuracao", new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(0, 130), new Vector2(320, 22), Fundo);
            conjPreench = Preenchimento(painelConj, new Color32(0xf2, 0xc3, 0x5a, 255));
            conjTxt = Rotulo(painelConj, "", 13, Color.black, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(320, 22));
            painelConj.gameObject.SetActive(false);

            // registro de combate (baixo, esquerda)
            var reg = Caixa(raiz, "Registro", new Vector2(0, 0), new Vector2(0, 0), new Vector2(24, 24), new Vector2(430, 170), new Color(0, 0, 0, 0.55f));
            registro = Rotulo(reg, "", 14, TextoClaro, TextAnchor.LowerLeft, new Vector2(0, 0), new Vector2(0, 0), new Vector2(10, 8), new Vector2(410, 154));

            // aviso de erro (centro) e mensagem (topo)
            erro = Rotulo(raiz, "", 20, new Color32(0xff, 0x5a, 0x4a, 255), TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, 230), new Vector2(700, 30));
            mensagem = Rotulo(raiz, "", 16, Ouro, TextAnchor.MiddleCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -130), new Vector2(900, 26));

            // painel de fim de luta
            painelFim = Caixa(raiz, "Fim", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(460, 200), Moldura);
            fimTitulo = Rotulo(painelFim, "", 34, Ouro, TextAnchor.UpperCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -20), new Vector2(440, 44));
            fimTexto = Rotulo(painelFim, "", 16, TextoClaro, TextAnchor.UpperCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -76), new Vector2(420, 110));
            painelFim.gameObject.SetActive(false);
        }

        // ---------------- construção ----------------
        RectTransform Caixa(Transform pai, string nome, Vector2 ancora, Vector2 pivo, Vector2 pos, Vector2 tam, Color cor)
        {
            var go = new GameObject(nome, typeof(RectTransform), typeof(Image));
            var rt = (RectTransform)go.transform;
            rt.SetParent(pai, false);
            rt.anchorMin = rt.anchorMax = ancora;
            rt.pivot = pivo;
            rt.anchoredPosition = pos;
            rt.sizeDelta = tam;
            go.GetComponent<Image>().color = cor;
            return rt;
        }

        Text Rotulo(Transform pai, string txt, int tam, Color cor, TextAnchor alinhamento, Vector2 ancora, Vector2 pivo, Vector2 pos, Vector2 size)
        {
            var go = new GameObject("Texto", typeof(RectTransform), typeof(Text));
            var rt = (RectTransform)go.transform;
            rt.SetParent(pai, false);
            rt.anchorMin = rt.anchorMax = ancora;
            rt.pivot = pivo;
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;
            var t = go.GetComponent<Text>();
            t.font = fonte;
            t.fontSize = tam;
            t.color = cor;
            t.alignment = alinhamento;
            t.text = txt;
            t.raycastTarget = false;
            var s = go.AddComponent<Shadow>();
            s.effectColor = new Color(0, 0, 0, 0.8f);
            return t;
        }

        RectTransform Preenchimento(RectTransform pai, Color cor)
        {
            var go = new GameObject("Preenchimento", typeof(RectTransform), typeof(Image));
            var rt = (RectTransform)go.transform;
            rt.SetParent(pai, false);
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            go.GetComponent<Image>().color = cor;
            return rt;
        }

        RectTransform Barra(RectTransform pai, Vector2 pos, Vector2 tam, Color cor, out Text texto)
        {
            var fundo = Caixa(pai, "Barra", new Vector2(0, 1), new Vector2(0, 1), pos, tam, Fundo);
            var p = Preenchimento(fundo, cor);
            texto = Rotulo(fundo, "", 12, TextoClaro, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, tam);
            return p;
        }

        static void Encher(RectTransform p, float f) { p.anchorMax = new Vector2(Mathf.Clamp01(f), 1f); }

        // ---------------- o que o jogo chama ----------------
        public void MontarBarra(ItemDaBarra[] barra)
        {
            foreach (var s in slots) Destroy(s.caixa.gameObject);
            slots.Clear();
            int n = Mathf.Min(10, barra.Length);
            float largura = 64f, espaco = 6f, total = n * largura + (n - 1) * espaco;
            for (int i = 0; i < n; i++)
            {
                var b = barra[i];
                var cx = Caixa(raiz, "Slot " + b.id, new Vector2(0.5f, 0), new Vector2(0, 0),
                               new Vector2(-total / 2 + i * (largura + espaco), 40), new Vector2(largura, largura), Moldura);
                Rotulo(cx, ((i + 1) % 10).ToString(), 13, Ouro, TextAnchor.UpperRight, new Vector2(1, 1), new Vector2(1, 1), new Vector2(-4, -2), new Vector2(20, 16));
                Rotulo(cx, b.nome, 11, TextoClaro, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, -4), new Vector2(60, 40));
                var sombra = Preenchimento(cx, new Color(0, 0, 0, 0.65f)).GetComponent<Image>();
                var rec = Rotulo(cx, "", 18, Color.white, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(60, 30));
                slots.Add(new Slot { id = b.id, caixa = cx, sombra = sombra, recarga = rec, conjuracao = b.conjuracao });
            }
        }

        public void AtualizarJogador(float hp, float hpMax, float calor)
        {
            Encher(vidaJ, hp / Mathf.Max(1f, hpMax));
            vidaJTxt.text = "Vida " + Mathf.RoundToInt(hp) + " / " + Mathf.RoundToInt(hpMax);
            Encher(calorJ, calor / 100f);
            calorJTxt.text = "Calor da forja " + Mathf.RoundToInt(calor);
        }

        public void Alvo(string nome, float vida, bool visivel)
        {
            painelAlvo.gameObject.SetActive(visivel);
            nomeA.text = nome;
            Encher(vidaA, vida);
            vidaATxt.text = Mathf.RoundToInt(vida * 100f) + "%";
        }

        public void MostrarConjuracao(string nome, float progresso, bool ativa)
        {
            painelConj.gameObject.SetActive(ativa);
            if (!ativa) return;
            Encher(conjPreench, progresso);
            conjTxt.text = nome;
        }

        // restante: segundos até cada habilidade voltar; global: recarga global restante
        public void Recargas(Dictionary<string, float> restante, float global)
        {
            foreach (var s in slots)
            {
                float r = 0f;
                restante.TryGetValue(s.id, out r);
                float mostrar = Mathf.Max(r, global);
                s.sombra.enabled = mostrar > 0.05f;
                s.recarga.text = r > 0.05f ? (r >= 10f ? Mathf.CeilToInt(r).ToString() : r.ToString("0.0")) : "";
            }
        }

        public void Registro(string linha, string cor = "#f3ead8")
        {
            linhas.Add("<color=" + cor + ">" + linha + "</color>");
            while (linhas.Count > 9) linhas.RemoveAt(0);
            registro.text = string.Join("\n", linhas);
        }

        public void MostrarErro(string texto) { erro.text = texto; erroAte = Time.time + 1.6f; }

        public void Mensagem(string texto) { mensagem.text = texto; }

        public void Fim(bool venceu, string detalhe)
        {
            painelFim.gameObject.SetActive(true);
            fimTitulo.text = venceu ? "Vitória" : "Derrota";
            fimTitulo.color = venceu ? new Color32(0x5f, 0xcf, 0x8a, 255) : new Color32(0xe5, 0x48, 0x4d, 255);
            fimTexto.text = detalhe;
        }

        public void EsconderFim() { painelFim.gameObject.SetActive(false); }

        public void Flutuar(string texto, Vector3 mundo, Color cor, int tamanho = 26)
        {
            var t = Rotulo(raiz, texto, tamanho, cor, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(240, 40));
            t.fontStyle = FontStyle.Bold;
            flutuantes.Add(new Flutuante { texto = t, mundo = mundo + new Vector3(Random.Range(-0.4f, 0.4f), 0, 0), vida = 1.2f });
        }

        void Update()
        {
            if (erro.text.Length > 0 && Time.time > erroAte) erro.text = "";
            var cam = Camera.main;
            for (int i = flutuantes.Count - 1; i >= 0; i--)
            {
                var f = flutuantes[i];
                f.vida -= Time.deltaTime;
                if (f.vida <= 0f || cam == null) { Destroy(f.texto.gameObject); flutuantes.RemoveAt(i); continue; }
                Vector3 tela = cam.WorldToScreenPoint(f.mundo + Vector3.up * (2.2f + (1.2f - f.vida) * 1.2f));
                f.texto.enabled = tela.z > 0f;
                Vector2 local;
                RectTransformUtility.ScreenPointToLocalPointInRectangle(raiz, tela, null, out local);
                ((RectTransform)f.texto.transform).anchoredPosition = local;
                var c = f.texto.color;
                c.a = Mathf.Clamp01(f.vida / 0.6f);
                f.texto.color = c;
            }
        }
    }
}
