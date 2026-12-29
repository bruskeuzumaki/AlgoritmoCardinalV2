// A bancada da forja dentro do Unity (bigorna da vila, tecla E). Mesmo protocolo do navegador (/api/forja/*):
// o cliente manda o que a mão fez (a trajetória do martelo, o tempo segurando a tecla); o servidor esquenta,
// esfria e julga. Mouse: segure o botão, levante o martelo e desça; o golpe acontece quando ele encosta na peça.
// Teclado: ← → escolhem o ponto, segure Espaço para carregar e solte para bater.
// F fogo · 1 2 3 fole · Z X C banho (ar, óleo, água) · N normalizar · R (segure) revenir · lixar: passadas com o mouse
// ou ← → alternados · Enter termina · Esc sai.
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace Cardinal
{
    public class ForjaCliente : MonoBehaviour
    {
        public ClienteCardinal rede;
        public ZonaVivaCliente zona;
        public PainelGuilda guilda;
        public Hud hud;

        // geometria da bancada, em pixels da área (centro = 0,0)
        const float X0 = -300f, X1 = 300f, YA = -40f, ESC = 330f, HP = 90f;

        static readonly Dictionary<string, Color> CoresDoFerro = new Dictionary<string, Color>
        {
            { "fria", new Color32(0x4b, 0x4a, 0x4f, 255) }, { "vermelho escuro", new Color32(0x6b, 0x1a, 0x10, 255) },
            { "vermelho cereja", new Color32(0xa8, 0x20, 0x1a, 255) }, { "vermelho claro", new Color32(0xd8, 0x43, 0x2a, 255) },
            { "laranja", new Color32(0xf0, 0x7a, 0x1e, 255) }, { "amarelo", new Color32(0xf7, 0xc2, 0x34, 255) },
            { "amarelo claro", new Color32(0xfb, 0xe5, 0x8a, 255) }, { "branco", new Color32(0xff, 0xf8, 0xe8, 255) },
        };
        static readonly string[] Oxidos = { "palha_clara", "palha", "marrom", "purpura", "azul", "azul_claro" };
        static readonly float[] TempOxidos = { 220f, 240f, 260f, 280f, 300f, 320f };
        static readonly Color[] CoresOxidos = { new Color32(0xe8, 0xd9, 0xa0, 255), new Color32(0xd9, 0xb8, 0x6a, 255), new Color32(0xa8, 0x6b, 0x3c, 255),
                                                new Color32(0x7a, 0x3c, 0x7a, 255), new Color32(0x3a, 0x5a, 0xa8, 255), new Color32(0x6a, 0x9a, 0xd8, 255) };
        static readonly HashSet<string> Quentes = new HashSet<string> { "vermelho claro", "laranja", "amarelo", "amarelo claro", "branco" };

        class Flut { public Text t; public float vida; }

        RectTransform tela, escolha, bancada, area, peca, martelo, fogo, fim;
        Text titulo, guia, status, fimTitulo, fimTexto, escolhaTexto;
        readonly List<Image> segmentos = new List<Image>();
        readonly List<RectTransform> marcas = new List<RectTransform>();
        readonly List<Flut> flut = new List<Flut>();
        RectTransform marcadorTecla, cargaFundo, cargaPreench;

        string receita = "ferradura", material = "ferro_refinado";
        InicioForja ini;
        RetratoForja snap;
        float t0, proximoBatimento, cargaT0 = -1f, revenirT0 = -1f, ultToque;
        bool ativa, enviando, encerrando;
        string oxido = "";
        float xTecla = 0.5f;
        readonly List<string> fila = new List<string>();
        List<float[]> traco, lixa;
        readonly List<string> toques = new List<string>();

        public bool Aberta { get { return tela != null && tela.gameObject.activeSelf; } }
        float Agora { get { return Time.realtimeSinceStartup - t0; } }

        void Awake()
        {
            tela = Ui.Tela("Forja", 25);
            Ui.Caixa(tela, "Fundo", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1600, 900), new Color32(0x0c, 0x09, 0x08, 250));
            titulo = Ui.Rotulo(tela, "Bancada da forja", 28, Ui.Ouro, TextAnchor.UpperCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -14), new Vector2(1200, 40));

            // escolha da peça
            escolha = Ui.Caixa(tela, "Escolha", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, 0), new Vector2(900, 520), Ui.Moldura);
            escolha.gameObject.AddComponent<Outline>().effectColor = Ui.Ouro;
            escolhaTexto = Ui.Rotulo(escolha, "", 16, Ui.Texto, TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(28, -20), new Vector2(844, 120));

            // bancada
            bancada = Ui.Caixa(tela, "Bancada", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1600, 900), new Color(0, 0, 0, 0));
            status = Ui.Rotulo(bancada, "", 16, Ui.Suave, TextAnchor.UpperCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -56), new Vector2(1400, 24));
            guia = Ui.Rotulo(bancada, "", 17, Ui.Ouro, TextAnchor.UpperCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -84), new Vector2(1400, 26));
            area = Ui.Caixa(bancada, "Area", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, 40), new Vector2(1400, 600), new Color32(0x1a, 0x12, 0x0d, 255));
            fogo = Ui.Caixa(area, "Fogo", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-560, -150), new Vector2(170, 200), new Color32(0x60, 0x20, 0x08, 255));
            Ui.Rotulo(fogo, "fogo", 14, Ui.Suave, TextAnchor.UpperCenter, new Vector2(0.5f, 0), new Vector2(0.5f, 1), new Vector2(0, -4), new Vector2(170, 20));
            string[] baldes = { "ar", "óleo", "água" };
            Color[] cb = { new Color32(0x3a, 0x3a, 0x40, 255), new Color32(0x3d, 0x2f, 0x12, 255), new Color32(0x16, 0x32, 0x4a, 255) };
            for (int i = 0; i < 3; i++)
            {
                var b = Ui.Caixa(area, "Balde", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(450 + i * 85, -190), new Vector2(70, 100), cb[i]);
                Ui.Rotulo(b, baldes[i], 13, Ui.Suave, TextAnchor.UpperCenter, new Vector2(0.5f, 0), new Vector2(0.5f, 1), new Vector2(0, -4), new Vector2(80, 20));
            }
            Ui.Caixa(area, "Bigorna", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, YA - HP - 50), new Vector2(680, 100), new Color32(0x2e, 0x2f, 0x33, 255));
            peca = Ui.Caixa(area, "Peca", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1, 1), new Color(0, 0, 0, 0));
            float w = (X1 - X0) / 8f;
            for (int i = 0; i < 8; i++)
            {
                var s = Ui.Caixa(peca, "Seg", new Vector2(0.5f, 0.5f), new Vector2(0, 0), new Vector2(X0 + i * w, YA - HP), new Vector2(w + 0.5f, HP), CoresDoFerro["fria"]);
                segmentos.Add(s.GetComponent<Image>());
                marcas.Add(Ui.Caixa(peca, "Molde", new Vector2(0.5f, 0.5f), new Vector2(0, 0.5f), new Vector2(X0 + i * w, YA - HP), new Vector2(w, 3), new Color(0.94f, 0.72f, 0.3f, 0.85f)));
            }
            martelo = Ui.Caixa(area, "Martelo", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0), Vector2.zero, new Vector2(70, 26), new Color32(0x9a, 0xa0, 0xa8, 255));
            var cabo = Ui.Caixa(martelo, "Cabo", new Vector2(0.5f, 0.5f), new Vector2(0, 0.5f), new Vector2(20, 0), new Vector2(90, 8), new Color32(0x6b, 0x4a, 0x2a, 255));
            cabo.localRotation = Quaternion.Euler(0, 0, 35);
            marcadorTecla = Ui.Caixa(area, "Ponto", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0), Vector2.zero, new Vector2(14, 14), Ui.Ouro);
            cargaFundo = Ui.Caixa(area, "Carga", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0), Vector2.zero, new Vector2(120, 10), new Color32(0x24, 0x1a, 0x15, 255));
            cargaPreench = Ui.Caixa(cargaFundo, "Preench", new Vector2(0, 0), new Vector2(0, 0), Vector2.zero, new Vector2(0, 10), new Color32(0xff, 0x7a, 0x2f, 255));

            string[] rot = { "F Fogo", "1 Fole fraco", "2 Fole médio", "3 Fole forte", "Z Ar", "X Óleo", "C Água", "N Normalizar", "R Revenir", "Enter Terminar", "Esc Sair" };
            System.Action[] acoes = { AlternarFogo, () => Fole(0.3f), () => Fole(0.6f), () => Fole(0.9f), () => Temperar("ar"), () => Temperar("oleo"),
                                      () => Temperar("agua"), Normalizar, AlternarRevenir, () => StartCoroutine(Concluir()), Fechar };
            for (int i = 0; i < rot.Length; i++)
                Ui.Botao(bancada, rot[i], new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(-660 + i * 132, 24), new Vector2(124, 40), acoes[i]);

            // resultado
            fim = Ui.Caixa(tela, "Fim", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(700, 520), Ui.Moldura);
            fim.gameObject.AddComponent<Outline>().effectColor = Ui.Ouro;
            fimTitulo = Ui.Rotulo(fim, "", 32, Ui.Ouro, TextAnchor.UpperCenter, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -20), new Vector2(660, 44));
            fimTexto = Ui.Rotulo(fim, "", 15, Ui.Texto, TextAnchor.UpperLeft, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -76), new Vector2(640, 360));
            Ui.Botao(fim, "Forjar outra", new Vector2(0.5f, 0), new Vector2(1, 0), new Vector2(-8, 20), new Vector2(180, 40), MostrarEscolha, Ui.BotaoBom);
            Ui.Botao(fim, "Fechar", new Vector2(0.5f, 0), new Vector2(0, 0), new Vector2(8, 20), new Vector2(180, 40), Fechar);
            tela.gameObject.SetActive(false);
        }

        // ---------------- abrir, escolher, acender ----------------
        public void Abrir()
        {
            Interface.Ocupada = true;
            tela.gameObject.SetActive(true);
            MostrarEscolha();
        }

        public void Fechar()
        {
            ativa = false;
            Interface.Ocupada = false;
            tela.gameObject.SetActive(false);
        }

        void MostrarEscolha()
        {
            ativa = false;
            fim.gameObject.SetActive(false);
            bancada.gameObject.SetActive(false);
            escolha.gameObject.SetActive(true);
            titulo.text = "Bancada da forja";
            // botões são refeitos para marcar a escolha atual
            for (int i = escolha.childCount - 1; i >= 0; i--)
                if (escolha.GetChild(i).GetComponent<Button>() != null) Destroy(escolha.GetChild(i).gameObject);
            string encomenda = "";
            if (guilda != null && guilda.Ultimo != null && guilda.Ultimo.meus != null)
                foreach (var m in guilda.Ultimo.meus) if (m.tipo == "encomenda") encomenda += "\n• Encomenda aceita: " + m.titulo;
            escolhaTexto.text = "Escolha a peça e o material. O servidor esquenta, esfria e julga; você bate, sopra o fole e escolhe a hora."
                                + "\nA obra vai para a sua mochila de obras e pode cumprir encomendas da Guilda." + encomenda;
            string[] rs = { "ferradura", "faca", "espada_curta" };
            string[] rn = { "Ferradura (só forma)", "Faca (têmpera)", "Espada curta (têmpera)" };
            for (int i = 0; i < 3; i++)
            {
                string r = rs[i];
                Ui.Botao(escolha, rn[i], new Vector2(0, 1), new Vector2(0, 1), new Vector2(28 + i * 285, -170), new Vector2(270, 50),
                         () => { receita = r; MostrarEscolha(); }, r == receita ? Ui.BotaoBom : Ui.CorDoBotao);
            }
            string[] ms = { "ferro_bruto", "ferro_refinado", "aco" };
            string[] mn = { "Ferro bruto", "Ferro refinado", "Aço" };
            for (int i = 0; i < 3; i++)
            {
                string m = ms[i];
                Ui.Botao(escolha, mn[i], new Vector2(0, 1), new Vector2(0, 1), new Vector2(28 + i * 285, -250), new Vector2(270, 44),
                         () => { material = m; MostrarEscolha(); }, m == material ? Ui.BotaoBom : Ui.CorDoBotao);
            }
            Ui.Botao(escolha, "Acender a forja", new Vector2(0.5f, 0), new Vector2(1, 0), new Vector2(-8, 30), new Vector2(240, 50), () => StartCoroutine(Acender()), Ui.BotaoBom);
            Ui.Botao(escolha, "Fechar", new Vector2(0.5f, 0), new Vector2(0, 0), new Vector2(8, 30), new Vector2(240, 50), Fechar);
        }

        IEnumerator Acender()
        {
            string corpo = "{\"token\":" + ClienteCardinal.Texto(zona.Token ?? "") + ",\"receita\":" + ClienteCardinal.Texto(receita)
                           + ",\"material\":" + ClienteCardinal.Texto(material) + ",\"dispositivo\":\"mouse\"}";
            yield return rede.Post("/api/forja/iniciar", corpo, txt =>
            {
                ini = JsonUtility.FromJson<InicioForja>(txt);
                t0 = Time.realtimeSinceStartup;
                ativa = true; encerrando = false; oxido = ""; xTecla = 0.5f; cargaT0 = -1f; revenirT0 = -1f;
                fila.Clear(); toques.Clear(); traco = null; lixa = null;
                escolha.gameObject.SetActive(false);
                bancada.gameObject.SetActive(true);
                titulo.text = ini.receita.titulo + " · " + ini.material.Replace("_", " ");
                Receber(ini.retrato);
            }, e => escolhaTexto.text = "Não deu para acender: " + e);
        }

        // ---------------- ações ----------------
        string T() { return ClienteCardinal.Num(Agora); }
        bool NaForja { get { return snap != null && snap.fase == "forja"; } }
        bool NaBigorna { get { return NaForja && snap.onde == "bigorna"; } }

        void AlternarFogo() { if (NaForja) fila.Add("{\"tipo\":\"peca\",\"t\":" + T() + ",\"onde\":\"" + (snap.onde == "fogo" ? "bigorna" : "fogo") + "\"}"); }
        void Fole(float n) { if (NaForja) fila.Add("{\"tipo\":\"fole\",\"t\":" + T() + ",\"nivel\":" + ClienteCardinal.Num(n) + "}"); }
        void Temperar(string meio) { if (NaForja) fila.Add("{\"tipo\":\"temperar\",\"t\":" + T() + ",\"meio\":\"" + meio + "\"}"); }
        void Normalizar() { if (NaForja) fila.Add("{\"tipo\":\"normalizar\",\"t\":" + T() + "}"); }

        bool PodeRevenir { get { return snap != null && snap.temperada && !snap.revenida && !snap.trincou; } }
        void AlternarRevenir() { if (revenirT0 < 0f) ComecarRevenir(); else SoltarRevenir(); }
        void ComecarRevenir() { if (PodeRevenir && revenirT0 < 0f) revenirT0 = Agora; }
        void SoltarRevenir()
        {
            if (revenirT0 < 0f) return;
            float fimT = Mathf.Min(Agora, revenirT0 + (ini.regras.revenir != null ? ini.regras.revenir.max : 40f));
            fila.Add("{\"tipo\":\"revenir\",\"t0\":" + ClienteCardinal.Num(revenirT0) + ",\"t\":" + ClienteCardinal.Num(fimT) + "}");
            revenirT0 = -1f;
        }

        static string Ponto(float[] p) { return "[" + ClienteCardinal.Num(p[0]) + "," + ClienteCardinal.Num(p[1]) + "," + ClienteCardinal.Num(p[2]) + "]"; }
        static string Pontos(List<float[]> ps)
        {
            var sb = new StringBuilder("[");
            for (int i = 0; i < ps.Count; i++) { if (i > 0) sb.Append(","); sb.Append(Ponto(ps[i])); }
            return sb.Append("]").ToString();
        }

        // ---------------- laço ----------------
        void Update()
        {
            if (!Aberta) return;
            if (!ativa)
            {
                if (Entrada.Apertou(Tecla.Esc)) Fechar();
                return;
            }
            Teclado();
            Mouse();
            if (toques.Count > 0 && Time.time - ultToque > 0.7f)
            {
                if (toques.Count >= 2) fila.Add("{\"tipo\":\"lixa_tecla\",\"toques\":[" + string.Join(",", toques) + "]}");
                toques.Clear();
            }
            if (Time.time >= proximoBatimento && !enviando)
            {
                proximoBatimento = Time.time + 0.2f;
                StartCoroutine(Enviar());
            }
            Desenhar();
        }

        void Teclado()
        {
            if (Entrada.Apertou(Tecla.Esc)) { Fechar(); return; }
            if (Entrada.Apertou(Tecla.Enter)) { StartCoroutine(Concluir()); return; }
            if (Entrada.Apertou(Tecla.F)) AlternarFogo();
            if (Entrada.Apertou(Tecla.N1)) Fole(0.3f);
            if (Entrada.Apertou(Tecla.N2)) Fole(0.6f);
            if (Entrada.Apertou(Tecla.N3)) Fole(0.9f);
            if (Entrada.Apertou(Tecla.Z)) Temperar("ar");
            if (Entrada.Apertou(Tecla.X)) Temperar("oleo");
            if (Entrada.Apertou(Tecla.C)) Temperar("agua");
            if (Entrada.Apertou(Tecla.N)) Normalizar();
            if (Entrada.Apertou(Tecla.R)) ComecarRevenir();
            if (Entrada.Soltou(Tecla.R)) SoltarRevenir();
            foreach (var lado in new[] { Tecla.Esquerda, Tecla.Direita })
            {
                if (!Entrada.Apertou(lado)) continue;
                int s = lado == Tecla.Esquerda ? -1 : 1;
                if (NaForja) xTecla = Mathf.Clamp(xTecla + s / 16f, 1f / 32f, 31f / 32f);
                else { toques.Add("[" + T() + "," + s + "]"); ultToque = Time.time; if (toques.Count >= 40) { fila.Add("{\"tipo\":\"lixa_tecla\",\"toques\":[" + string.Join(",", toques) + "]}"); toques.Clear(); } }
            }
            if (Entrada.Apertou(Tecla.Espaco) && NaBigorna && cargaT0 < 0f) cargaT0 = Agora;
            if (Entrada.Soltou(Tecla.Espaco) && cargaT0 >= 0f)
            {
                float t = Agora, ini0 = Mathf.Max(cargaT0, t - ini.regras.carga_maxima);
                if (t - cargaT0 >= 0.05f && NaBigorna)
                    fila.Add("{\"tipo\":\"batida_carregada\",\"t0\":" + ClienteCardinal.Num(ini0) + ",\"t\":" + ClienteCardinal.Num(t) + ",\"x\":" + ClienteCardinal.Num(xTecla) + "}");
                cargaT0 = -1f;
            }
        }

        Vector2 Local()
        {
            Vector2 l;
            RectTransformUtility.ScreenPointToLocalPointInRectangle(area, Entrada.PosicaoDoMouse, null, out l);
            return l;
        }

        void Mouse()
        {
            Vector2 l = Local();
            float x = Mathf.Clamp((l.x - X0) / (X1 - X0), -0.5f, 1.5f), y = Mathf.Clamp((l.y - YA) / ESC, -0.3f, 1.5f), t = Agora;
            bool dentro = Mathf.Abs(l.x) < 700f && l.y > -300f && l.y < 300f;
            if (Entrada.CliqueEsquerdo && dentro)
            {
                if (NaBigorna) traco = new List<float[]> { new[] { x, y, t } };
                else if (!NaForja) lixa = new List<float[]> { new[] { x, y, t } };
            }
            if (!Entrada.BotaoEsquerdo)
            {
                traco = null;                         // um balanço que não encostou é só uma finta
                if (lixa != null) { if (lixa.Count >= 2 && lixa[lixa.Count - 1][2] - lixa[0][2] > 0.2f) fila.Add("{\"tipo\":\"lixa\",\"pontos\":" + Pontos(lixa) + "}"); lixa = null; }
                return;
            }
            if (traco != null)
            {
                var u = traco[traco.Count - 1];
                if (t - u[2] < 0.004f) return;
                traco.Add(new[] { x, y, t });
                if (traco.Count > 400) traco.RemoveRange(0, 100);
                if (y <= 0f && u[1] > 0f)
                {
                    fila.Add("{\"tipo\":\"batida\",\"pontos\":" + Pontos(traco) + "}");
                    traco = new List<float[]> { new[] { x, 0f, t } };
                }
            }
            else if (lixa != null)
            {
                lixa.Add(new[] { x, y, t });
                if (lixa.Count >= 560) { fila.Add("{\"tipo\":\"lixa\",\"pontos\":" + Pontos(lixa) + "}"); lixa = new List<float[]> { new[] { x, y, t } }; }
            }
        }

        IEnumerator Enviar()
        {
            enviando = true;
            var lote = new List<string>(fila);
            fila.Clear();
            string corpo = "{\"token\":" + ClienteCardinal.Texto(zona.Token ?? "") + ",\"forja\":" + ClienteCardinal.Texto(ini.forja)
                           + ",\"entradas\":[" + string.Join(",", lote) + "]}";
            yield return rede.Post("/api/forja/entradas", corpo, txt => Receber(JsonUtility.FromJson<RetratoForja>(txt)), e =>
            {
                Flutuar(e, 0.5f, 0.5f, new Color32(0xe5, 0x48, 0x4d, 255));
                if (e.Contains("desconhecida")) { ativa = false; MostrarEscolha(); }
            });
            enviando = false;
        }

        void Receber(RetratoForja r)
        {
            if (r == null || !ativa) return;
            snap = r;
            if (r.respostas != null)
                foreach (var s in r.respostas)
                {
                    if (s.tipo == "martelar") Sons.Martelada(s.forca);
                    if (s.tipo == "temperar") Sons.Tempera();
                    if (s.tipo == "martelar")
                        Flutuar(Mathf.RoundToInt(s.forca * 100) + "% · " + s.resposta, s.posicao, 0.35f,
                                s.resposta.StartsWith("o metal") ? Ui.Ouro : s.resposta.StartsWith("frio") ? new Color32(0xe5, 0x48, 0x4d, 255) : Ui.Texto);
                    else if (s.tipo == "revenir") { oxido = s.cor; Flutuar(s.resposta, 0.5f, 0.45f, Ui.Texto); }
                    else if (!string.IsNullOrEmpty(s.resposta)) Flutuar(s.resposta, 0.5f, 0.45f, s.trincou ? new Color32(0xe5, 0x48, 0x4d, 255) : Ui.Suave);
                }
        }

        void Flutuar(string texto, float x, float y, Color cor)
        {
            var t = Ui.Rotulo(area, texto, 17, cor, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                              new Vector2(X0 + x * (X1 - X0), YA + y * ESC), new Vector2(520, 28));
            t.gameObject.AddComponent<Shadow>().effectColor = Color.black;
            flut.Add(new Flut { t = t, vida = 1.6f });
        }

        // ---------------- desenho ----------------
        void Desenhar()
        {
            if (snap == null) return;
            bool noFogo = snap.onde == "fogo";
            peca.anchoredPosition = noFogo ? new Vector2(-560, -150 - (YA - HP) * 0.25f) : Vector2.zero;
            peca.localScale = noFogo ? new Vector3(0.25f, 0.25f, 1f) : Vector3.one;
            Color cor;
            if (snap.fase == "forja") { if (!CoresDoFerro.TryGetValue(snap.cor ?? "fria", out cor)) cor = CoresDoFerro["fria"]; }
            else if (snap.trincou) cor = new Color32(0x5a, 0x56, 0x50, 255);
            else { int k = System.Array.IndexOf(Oxidos, oxido); cor = k >= 0 ? CoresOxidos[k] : new Color32(0x8a, 0x8f, 0x96, 255); }
            float w = (X1 - X0) / 8f;
            var alvo = ini.receita.perfil_alvo;
            for (int i = 0; i < 8 && snap.perfil != null && i < snap.perfil.Length; i++)
            {
                segmentos[i].color = cor;
                ((RectTransform)segmentos[i].transform).sizeDelta = new Vector2(w + 0.5f, Mathf.Max(2f, snap.perfil[i] * HP));
                marcas[i].anchoredPosition = new Vector2(X0 + i * w, YA - HP + (alvo != null && i < alvo.Length ? alvo[i] : 0f) * HP);
                marcas[i].gameObject.SetActive(!noFogo);
            }
            var fc = fogo.GetComponent<Image>();
            float brilho = 0.35f + 0.6f * snap.fole + 0.08f * Mathf.Sin(Time.time * 9f);
            fc.color = Color.Lerp(new Color32(0x40, 0x12, 0x04, 255), new Color32(0xff, 0xa0, 0x30, 255), Mathf.Clamp01(brilho));

            // martelo segue o mouse na bigorna; lixa na fase fria
            Vector2 l = Local();
            martelo.gameObject.SetActive(NaBigorna || !NaForja);
            martelo.anchoredPosition = new Vector2(l.x, Mathf.Max(l.y, YA));
            martelo.GetComponent<Image>().color = NaBigorna ? new Color32(0x9a, 0xa0, 0xa8, 255) : new Color32(0x7a, 0x6a, 0x52, 255);
            marcadorTecla.gameObject.SetActive(NaBigorna);
            marcadorTecla.anchoredPosition = new Vector2(X0 + xTecla * (X1 - X0), YA + 8f);
            bool carregando = cargaT0 >= 0f;
            cargaFundo.gameObject.SetActive(carregando);
            if (carregando)
            {
                float k = Mathf.Clamp01((Agora - cargaT0) / Mathf.Max(0.1f, ini.regras.carga_plena));
                cargaFundo.anchoredPosition = new Vector2(X0 + xTecla * (X1 - X0), YA + 40f);
                cargaPreench.sizeDelta = new Vector2(120f * k, 10f);
            }

            string corTxt = snap.fase == "forja" ? snap.cor : (snap.trincou ? "trincada" : snap.revenida ? "revenida" : snap.temperada ? "temperada" : "fria");
            status.text = "Cor: " + corTxt + "   ·   Fole " + Mathf.RoundToInt(snap.fole * 100) + "%   ·   Golpes " + snap.golpes + "   ·   " + Mathf.FloorToInt(Agora) + " s";
            guia.text = Guia();
            if (revenirT0 >= 0f)
            {
                float temp = ini.regras.revenir.inicio + ini.regras.revenir.taxa * (Agora - revenirT0);
                int k = -1;
                for (int i = 0; i < TempOxidos.Length; i++) if (temp >= TempOxidos[i] - 5f) k = i;
                guia.text = k >= 0 ? "Película: " + Oxidos[k].Replace("_", " ") + " (solte R na cor desejada)" : "Esquentando... ainda sem cor";
                if (k >= 0) foreach (var s in segmentos) s.color = CoresOxidos[k];
            }
            for (int i = flut.Count - 1; i >= 0; i--)
            {
                var f = flut[i];
                f.vida -= Time.deltaTime;
                if (f.vida <= 0f) { Destroy(f.t.gameObject); flut.RemoveAt(i); continue; }
                var rt = (RectTransform)f.t.transform;
                rt.anchoredPosition += new Vector2(0, 30f * Time.deltaTime);
                var c = f.t.color; c.a = Mathf.Clamp01(f.vida / 0.6f); f.t.color = c;
            }
        }

        string Guia()
        {
            var s = snap;
            if (s.fase == "forja")
            {
                if (s.onde == "fogo") return Quentes.Contains(s.cor) ? "Está " + s.cor + ": tire do fogo (F) e martele. Branco queima o ferro." : "No fogo. Espere o laranja; fole forte esquenta mais rápido.";
                float folga = 0f;
                var alvo = ini.receita.perfil_alvo;
                for (int i = 0; i < s.perfil.Length && i < alvo.Length; i++) folga = Mathf.Max(folga, s.perfil[i] - alvo[i]);
                if (folga < 0.03f) return ini.receita.requer_tempera ? "Forma pronta! Aqueça até vermelho claro e mergulhe: óleo (X) é mais seguro que água (C)." : "Forma pronta! Normalize (N).";
                if (!Quentes.Contains(s.cor)) return "A peça está " + s.cor + ": martelar agora tensiona e trinca. Volte ao fogo (F).";
                return "Segure o botão, levante o martelo e desça onde a peça passa da linha dourada. Ou: ← → e segure Espaço.";
            }
            if (s.temperada && !s.revenida && !s.trincou) return "Temperada. Segure R e solte quando a película chegar à cor: palha a marrom para lâminas.";
            return "Lixe: segure o botão e passe para os lados ao longo da peça (ou alterne ← →). Enter termina a peça.";
        }

        IEnumerator Concluir()
        {
            if (!ativa || encerrando) yield break;
            encerrando = true;
            if (toques.Count >= 2) { fila.Add("{\"tipo\":\"lixa_tecla\",\"toques\":[" + string.Join(",", toques) + "]}"); toques.Clear(); }
            while (enviando) yield return null;
            if (fila.Count > 0) { yield return Enviar(); }
            string corpo = "{\"token\":" + ClienteCardinal.Texto(zona.Token ?? "") + ",\"forja\":" + ClienteCardinal.Texto(ini.forja) + "}";
            yield return rede.Post("/api/forja/concluir", corpo, txt =>
            {
                ativa = false;
                var f = JsonUtility.FromJson<FimDaForja>(txt);
                bancada.gameObject.SetActive(false);
                fim.gameObject.SetActive(true);
                fimTitulo.text = f.item.trincou ? "A peça trincou" : f.item.qualidade + " · nota " + Mathf.RoundToInt(f.item.nota);
                var sb = new StringBuilder();
                sb.Append(ini.receita.titulo).Append(" · ").Append(f.item.golpes).Append(" golpes · ").Append(Mathf.RoundToInt(f.item.tempo)).Append(" s · forma ")
                  .Append(Mathf.RoundToInt(f.item.forma * 100)).Append("% · acabamento ").Append(Mathf.RoundToInt(f.item.acabamento * 100)).Append("%\n\n");
                if (f.defeitos == null || f.defeitos.Length == 0) sb.Append("Peça limpa, sem defeitos.");
                else
                {
                    sb.Append("O que o mestre ferreiro diria:\n");
                    foreach (var d in f.defeitos) sb.Append("• [").Append(d.etapa).Append("] ").Append(d.mensagem).Append("\n");
                }
                fimTexto.text = sb.ToString();
                hud.Registro("Forja: " + ini.receita.titulo + " " + (f.item.trincou ? "trincou" : f.item.qualidade + " (nota " + Mathf.RoundToInt(f.item.nota) + ")") + ".", "#f2c35a");
            }, e => { encerrando = false; Flutuar(e, 0.5f, 0.5f, new Color32(0xe5, 0x48, 0x4d, 255)); });
        }
    }
}
