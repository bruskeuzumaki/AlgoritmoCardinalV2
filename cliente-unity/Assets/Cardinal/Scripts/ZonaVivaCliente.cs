// A zona viva: o Campo Aberto com várias criaturas do território ao mesmo tempo (/api/zona/*).
// Tab alterna entre os alvos mais próximos, clique seleciona, 1 a 0 usam habilidades, WASD anda, M abre o menu.
// O servidor decide tudo: quem aparece, quem ataca, quem desiste, quem cai. Este script só desenha e manda intenções.
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Cardinal
{
    public class ZonaVivaCliente : MonoBehaviour
    {
        public ClienteCardinal rede;
        public Jogador jogador;
        [Tooltip("Objeto modelo de monstro (fica desligado; cada criatura é uma cópia dele)")]
        public Transform modeloDeMonstro;
        public Hud hud;
        [Tooltip("aprendiz, guerreiro, ferreiro ou guardiao")]
        public string preset = "guerreiro";
        public string zona = "campo_aberto";

        class Instancia { public Transform t; public GameObject anel; public Vector3 destino; public string monstro = ""; public CriaturaZona dados; public bool morrendo; }

        string token;
        InicioZona ini;
        float t0;
        bool ativo, enviando, ocupado;
        int desde;
        string alvo = "";
        readonly List<string> fila = new List<string>();
        readonly Dictionary<string, Instancia> criaturas = new Dictionary<string, Instancia>();
        readonly Dictionary<string, float> prontoEm = new Dictionary<string, float>();
        readonly Dictionary<string, string> nomes = new Dictionary<string, string>();
        float gcdAte, proximoEnvio, conjInicio, conjFim, proximoMundo;
        string conjId = "";
        bool buscandoMundo;
        int ultimoEventoDoMundo = -1;
        PerfilCompleto perfil;
        Vector2 ultimaPosEnviada = new Vector2(999, 999);

        float Agora { get { return Time.realtimeSinceStartup - t0; } }
        public string Token { get { return token; } }
        public bool PertoDeAlgumaCriatura(Vector3 p, float raio)
        {
            foreach (var kv in criaturas)
                if (kv.Value.t.gameObject.activeSelf && kv.Value.dados != null && kv.Value.dados.contra_voce) return true;
            return false;
        }

        IEnumerator Start()
        {
            if (modeloDeMonstro != null) modeloDeMonstro.gameObject.SetActive(false);
            hud.Abertura("Conectando ao servidor...");
            yield return Entrar();
        }

        // O servidor guarda o personagem; aqui fica só a chave dele (uma por tipo de personagem).
        string ChaveSalva { get { return "cardinal.token." + preset; } }

        [ContextMenu("Esquecer personagem salvo (começar do zero)")]
        public void EsquecerPersonagem()
        {
            PlayerPrefs.DeleteKey(ChaveSalva);
            PlayerPrefs.Save();
            token = null;
            Debug.Log("Cardinal: chave do personagem '" + preset + "' esquecida. O próximo Play cria um novo.");
        }

        IEnumerator Entrar()
        {
            ocupado = true;
            if (string.IsNullOrEmpty(token) && PlayerPrefs.HasKey(ChaveSalva))
            {
                string salvo = PlayerPrefs.GetString(ChaveSalva);
                bool servidorFora = false;
                yield return rede.Post("/api/perfil", "{\"token\":" + ClienteCardinal.Texto(salvo) + "}", txt =>
                {
                    token = salvo;
                    perfil = JsonUtility.FromJson<PerfilCompleto>(txt);
                    hud.Registro("Bem-vindo de volta: " + perfil.moedas + " moedas, " + perfil.vitorias + " vitórias.", "#f2c35a");
                }, e =>
                {
                    if (e.Contains("desconhecido")) PlayerPrefs.DeleteKey(ChaveSalva);   // o servidor não conhece mais: cria outro
                    else { servidorFora = true; hud.Abertura("Sem servidor (" + e + "). Rode: py servidor.py  e aperte Enter."); }
                });
                if (servidorFora) { ocupado = false; yield break; }
            }
            if (string.IsNullOrEmpty(token))
                yield return rede.Post("/api/jogador", "{\"preset\":" + ClienteCardinal.Texto(preset) + "}", txt =>
                {
                    token = JsonUtility.FromJson<Perfil>(txt).token;
                    PlayerPrefs.SetString(ChaveSalva, token);
                    PlayerPrefs.Save();
                }, e => hud.Abertura("Sem servidor (" + e + "). Rode: py servidor.py  e aperte Enter."));
            if (!string.IsNullOrEmpty(token))
            {
                string corpo = "{\"token\":" + ClienteCardinal.Texto(token) + ",\"zona\":" + ClienteCardinal.Texto(zona) + "}";
                yield return rede.Post("/api/zona/entrar", corpo, txt => Comecar(JsonUtility.FromJson<InicioZona>(txt)),
                    e => hud.Mensagem("Não deu para entrar na zona: " + e + ". Enter tenta de novo."));
            }
            ocupado = false;
        }

        void Comecar(InicioZona i)
        {
            ini = i;
            t0 = Time.realtimeSinceStartup;
            ativo = true;
            desde = 0; alvo = "";
            fila.Clear(); prontoEm.Clear(); nomes.Clear();
            foreach (var kv in criaturas) Destroy(kv.Value.t.gameObject);
            criaturas.Clear();
            foreach (var b in i.barra) nomes[b.id] = b.nome;
            var pj = i.regras.inicio_do_jogador;
            jogador.Corrigir(new Vector2(pj[0], pj[1]));
            ultimaPosEnviada = jogador.Chao;
            hud.MontarBarra(i.barra);
            hud.FecharAbertura();
            hud.Mensagem(i.nome + ": criaturas por todo o campo. Tab escolhe o alvo; 1 a " + Mathf.Min(10, i.barra.Length) + " usam as habilidades.");
            hud.Registro("Você entrou em " + i.nome + ".", "#f2c35a");
            Receber(i.retrato);
        }

        void Update()
        {
            AtualizarMundo();
            if (Entrada.Apertou(Tecla.M) && !string.IsNullOrEmpty(token) && !Interface.Ocupada)
            {
                bool abrir = !hud.MenuAberto;
                hud.MenuVivo(abrir, perfil);
                if (abrir) StartCoroutine(BuscarPerfil());
            }
            if (!ativo)
            {
                if (Entrada.Apertou(Tecla.Enter) && !ocupado) { hud.Abertura("Conectando ao servidor..."); StartCoroutine(Entrar()); }
                return;
            }
            if (!Interface.Ocupada)
            {
            if (Entrada.Apertou(Tecla.Tab)) ProximoAlvo();
            if (Entrada.Apertou(Tecla.Esc)) Selecionar("");
            if (Entrada.CliqueEsquerdo && Camera.main != null)
            {
                RaycastHit hit;
                if (Physics.Raycast(Camera.main.ScreenPointToRay(Entrada.PosicaoDoMouse), out hit, 300f))
                    foreach (var kv in criaturas)
                        if (hit.transform == kv.Value.t || hit.transform.IsChildOf(kv.Value.t)) { Selecionar(kv.Key); break; }
            }
            for (int k = 0; k < 10; k++)
                if (Entrada.Apertou((Tecla)((int)Tecla.N1 + k))) Usar(k);
            }

            EnviarPosicaoSePreciso();

            // criaturas deslizam até a posição do servidor e olham para onde vão (ou para você, em combate)
            var posMapa = new List<Vector2>();
            var corMapa = new List<Color>();
            foreach (var kv in criaturas)
            {
                var c = kv.Value;
                if (!c.t.gameObject.activeSelf) continue;
                Vector3 antes = c.t.position;
                c.t.position = Vector3.MoveTowards(c.t.position, c.destino, 10f * Time.deltaTime);
                Vector3 olhar = c.dados != null && c.dados.contra_voce ? jogador.transform.position - c.t.position : c.t.position - antes;
                olhar.y = 0f;
                if (olhar.sqrMagnitude > 0.0001f) c.t.rotation = Quaternion.Slerp(c.t.rotation, Quaternion.LookRotation(olhar), 8f * Time.deltaTime);
                if (c.anel != null)
                {
                    c.anel.SetActive(kv.Key == alvo);
                    float pulso = 1f + 0.07f * Mathf.Sin(Time.time * 6f);
                    c.anel.transform.localScale = new Vector3(2.6f * pulso, 0.01f, 2.6f * pulso);
                }
                posMapa.Add(new Vector2(c.t.position.x, c.t.position.z));
                corMapa.Add(c.dados != null && c.dados.contra_voce ? new Color32(0xff, 0x5a, 0x4a, 255)
                            : c.dados != null && c.dados.pacifica ? new Color32(0xe8, 0xe0, 0xc8, 255) : new Color32(0xff, 0xb0, 0x4a, 255));
            }
            hud.MinimapaVarios(jogador.Chao, posMapa, corMapa);

            var restante = new Dictionary<string, float>();
            foreach (var kv in prontoEm) restante[kv.Key] = Mathf.Max(0f, kv.Value - Agora);
            hud.Recargas(restante, Mathf.Max(0f, gcdAte - Agora));
            bool conj = conjId.Length > 0 && Agora < conjFim + 0.2f;
            hud.MostrarConjuracao(conj ? NomeDe(conjId) : "", conj ? Mathf.InverseLerp(conjInicio, conjFim, Agora) : 0f, conj);
            AtualizarRetratoDoAlvo();
        }

        void EnviarPosicaoSePreciso()
        {
            Vector2 p = jogador.Chao;
            if (Time.time < proximoEnvio || enviando) return;
            if ((p - ultimaPosEnviada).magnitude > 0.05f)
            {
                fila.Add("{\"tipo\":\"posicao\",\"t\":" + ClienteCardinal.Num(Agora) + ",\"x\":" + ClienteCardinal.Num(p.x) + ",\"z\":" + ClienteCardinal.Num(p.y) + "}");
                ultimaPosEnviada = p;
            }
            proximoEnvio = Time.time + 0.1f;
            StartCoroutine(Enviar());
        }

        // --- alvo ----------------------------------------------------------------------------------
        void Selecionar(string id)
        {
            alvo = id ?? "";
            fila.Add("{\"tipo\":\"alvo\",\"t\":" + ClienteCardinal.Num(Agora) + ",\"id\":" + (alvo.Length > 0 ? ClienteCardinal.Texto(alvo) : "null") + "}");
            AtualizarRetratoDoAlvo();
        }

        // Tab: as criaturas vivas mais próximas, primeiro as que estão contra você
        void ProximoAlvo()
        {
            var lista = new List<KeyValuePair<string, Instancia>>();
            foreach (var kv in criaturas)
                if (kv.Value.t.gameObject.activeSelf && kv.Value.dados != null && kv.Value.dados.estado != "voltando"
                    && Vector3.Distance(kv.Value.t.position, jogador.transform.position) < 40f)
                    lista.Add(kv);
            if (lista.Count == 0) { hud.MostrarErro("Nenhuma criatura por perto"); return; }
            lista.Sort((a, b) =>
            {
                int ca = a.Value.dados.contra_voce ? 0 : 1, cb = b.Value.dados.contra_voce ? 0 : 1;
                if (ca != cb) return ca.CompareTo(cb);
                return Vector3.Distance(a.Value.t.position, jogador.transform.position).CompareTo(Vector3.Distance(b.Value.t.position, jogador.transform.position));
            });
            int atual = lista.FindIndex(kv => kv.Key == alvo);
            Selecionar(lista[(atual + 1) % lista.Count].Key);
        }

        void AtualizarRetratoDoAlvo()
        {
            Instancia c;
            if (alvo.Length == 0 || !criaturas.TryGetValue(alvo, out c) || c.dados == null || c.dados.estado == "morta")
            {
                hud.Alvo("", 0f, false);
                hud.AlvoConjurando("", 0f, false);
                return;
            }
            hud.Alvo(c.dados.nome + (c.dados.errante ? " (errante)" : ""), c.dados.vida, true);
            bool pesado = c.dados.golpe_pesado > 0f;
            float prog = ini != null && ini.regras.golpe_pesado > 0 ? 1f - c.dados.golpe_pesado / ini.regras.golpe_pesado : 0f;
            hud.AlvoConjurando("Golpe pesado: interrompa!", prog, pesado);
        }

        void Usar(int k)
        {
            if (ini == null || k >= ini.barra.Length) return;
            var b = ini.barra[k];
            if (alvo.Length == 0 && b.efeito != "defesa") { hud.MostrarErro("Nenhum alvo selecionado"); return; }
            Instancia c;
            if (alvo.Length > 0 && criaturas.TryGetValue(alvo, out c)) jogador.Olhar(c.t.position);
            fila.Add("{\"tipo\":\"habilidade\",\"t\":" + ClienteCardinal.Num(Agora) + ",\"id\":" + ClienteCardinal.Texto(b.id)
                     + ",\"alvo\":" + (alvo.Length > 0 ? ClienteCardinal.Texto(alvo) : "null") + "}");
        }

        // --- rede ------------------------------------------------------------------------------------
        IEnumerator Enviar()
        {
            enviando = true;
            var lote = new List<string>(fila);
            fila.Clear();
            var sb = new StringBuilder();
            sb.Append("{\"token\":").Append(ClienteCardinal.Texto(token)).Append(",\"zona_viva\":").Append(ClienteCardinal.Texto(ini.zona_viva))
              .Append(",\"desde\":").Append(desde).Append(",\"entradas\":[").Append(string.Join(",", lote)).Append("]}");
            yield return rede.Post("/api/zona/entradas", sb.ToString(), txt => Receber(JsonUtility.FromJson<RetratoZona>(txt)), e =>
            {
                hud.MostrarErro(e);
                if (e.Contains("desconhecida")) { ativo = false; hud.Mensagem("A zona fechou. Enter para entrar de novo."); }
            });
            enviando = false;
        }

        void Receber(RetratoZona r)
        {
            if (r == null || !ativo) return;
            var j = r.jogador;
            hud.AtualizarJogador(j.hp, j.hp_max, j.calor);
            jogador.podeAndar = !j.caido;
            var servidor = new Vector2(j.pos[0], j.pos[1]);
            if ((servidor - jogador.Chao).magnitude > 1.5f) { jogador.Corrigir(servidor); ultimaPosEnviada = servidor; }
            if (j.caido) hud.Mensagem("Você caiu. Renascendo na entrada da vila em " + Mathf.CeilToInt(j.renasce_em) + " s...");
            float atraso = Agora - r.t;
            gcdAte = r.t + j.recarga_global + atraso;
            prontoEm.Clear();
            if (j.recargas_lista != null) foreach (var rc in j.recargas_lista) prontoEm[rc.id] = r.t + rc.resta + atraso;
            if (j.conjurando != null && !string.IsNullOrEmpty(j.conjurando.id)) { conjId = j.conjurando.id; conjInicio = j.conjurando.inicio; conjFim = j.conjurando.fim; }
            else conjId = "";
            if (alvo.Length > 0 && string.IsNullOrEmpty(j.alvo) && !CriaturaViva(r, alvo)) alvo = "";

            var vistos = new HashSet<string>();
            if (r.criaturas != null)
                foreach (var c in r.criaturas)
                {
                    vistos.Add(c.id);
                    var inst = Garantir(c);
                    inst.dados = c;
                    bool viva = c.estado != "morta";
                    if (!viva && inst.t.gameObject.activeSelf && !inst.morrendo)
                    {
                        inst.morrendo = true;                    // tomba e some (o efeito desliga o objeto)
                        Efeitos.Morte(inst.t);
                    }
                    else if (viva && (!inst.t.gameObject.activeSelf || inst.morrendo))
                    {
                        inst.morrendo = false;
                        inst.t.gameObject.SetActive(true);
                        inst.t.position = new Vector3(c.pos[0], 0f, c.pos[1]);
                    }
                    inst.destino = new Vector3(c.pos[0], 0f, c.pos[1]);
                    if (inst.monstro != c.monstro)
                    {
                        inst.monstro = c.monstro;
                        var modelos = inst.t.GetComponent<ModelosDeMonstro>();
                        if (modelos != null) modelos.Mostrar(c.monstro);
                    }
                    Color cor = c.contra_voce ? new Color32(0xff, 0x6a, 0x5a, 255) : c.pacifica ? new Color32(0xf3, 0xea, 0xd8, 255) : new Color32(0xff, 0xd3, 0x4a, 255);
                    hud.AtualizarPlaca(c.id, inst.t, c.nome + (c.estado == "voltando" ? " (voltando)" : ""), c.vida, cor, c.id == alvo, 2.1f);
                }
            hud.LimparPlacas(vistos);
            if (r.eventos != null) foreach (var e in r.eventos) { TratarEvento(e); if (e.n > desde) desde = e.n; }
        }

        static bool CriaturaViva(RetratoZona r, string id)
        {
            if (r.criaturas == null) return false;
            foreach (var c in r.criaturas) if (c.id == id) return c.estado != "morta";
            return false;
        }

        Instancia Garantir(CriaturaZona c)
        {
            Instancia inst;
            if (criaturas.TryGetValue(c.id, out inst)) return inst;
            var go = Instantiate(modeloDeMonstro.gameObject, new Vector3(c.pos[0], 0f, c.pos[1]), Quaternion.identity);
            go.name = "Criatura " + c.id;
            go.SetActive(c.estado != "morta");
            var anel = go.transform.Find("Anel de alvo");
            inst = new Instancia { t = go.transform, anel = anel != null ? anel.gameObject : null, destino = go.transform.position };
            criaturas[c.id] = inst;
            return inst;
        }

        string NomeDe(string id) { string n; return id != null && nomes.TryGetValue(id, out n) ? n : id; }

        Vector3 PosDe(string id)
        {
            Instancia c;
            return id != null && criaturas.TryGetValue(id, out c) ? c.t.position : jogador.transform.position;
        }

        string NomeDaCriatura(string id)
        {
            Instancia c;
            return id != null && criaturas.TryGetValue(id, out c) && c.dados != null ? c.dados.nome : "A criatura";
        }

        void TratarEvento(EventoZona e)
        {
            if (e.n <= desde) return;
            switch (e.tipo)
            {
                case "dano":
                {
                    bool auto = e.fonte == "automatico";
                    Animar(jogador.transform);
                    Vector3 onde = PosDe(e.criatura);
                    hud.Flutuar(Mathf.RoundToInt(e.valor).ToString(), onde, auto ? Color.white : new Color32(0xff, 0xd3, 0x4a, 255), auto ? 24 : 34);
                    if (auto) Sons.AcertoNormal(onde); else Sons.AcertoForte(onde);
                    Instancia alvoAtingido;
                    if (e.criatura != null && criaturas.TryGetValue(e.criatura, out alvoAtingido)) Efeitos.Clarao(alvoAtingido.t, Color.white);
                    Efeitos.Faiscas(onde + Vector3.up * 1f, auto ? new Color(1f, 0.85f, 0.5f) : new Color(1f, 0.6f, 0.2f), auto ? 8 : 22);
                    break;
                }
                case "ferido":
                {
                    Instancia c;
                    if (e.criatura != null && criaturas.TryGetValue(e.criatura, out c)) Animar(c.t);
                    bool pesado = e.golpe == "golpe_pesado";
                    Sons.Apanhou(jogador.transform.position);
                    Efeitos.Clarao(jogador.transform, new Color(1f, 0.45f, 0.4f));
                    hud.Flutuar("-" + Mathf.RoundToInt(e.valor), jogador.transform.position, new Color32(0xff, 0x5a, 0x4a, 255), pesado ? 34 : 26);
                    if (pesado) hud.Registro(NomeDaCriatura(e.criatura) + " acertou um golpe pesado: " + Mathf.RoundToInt(e.valor) + ".", "#ff8a7a");
                    break;
                }
                case "aggro": hud.Registro(NomeDaCriatura(e.criatura) + " avança contra você.", "#ffb04a"); break;
                case "monstro_conjurando":
                    Sons.AvisoDeGolpePesado(PosDe(e.criatura));
                    hud.Flutuar("Golpe pesado!", PosDe(e.criatura), new Color32(0xff, 0xb0, 0x4a, 255), 22);
                    break;
                case "interrompeu":
                    hud.Flutuar("Interrompido!", PosDe(e.criatura), new Color32(0x8f, 0xd0, 0xff, 255), 26);
                    hud.Registro(NomeDe(e.id) + " interrompeu o golpe pesado.", "#8fd0ff");
                    break;
                case "abateu":
                {
                    Sons.AbateFeito();
                    var sb = new StringBuilder(e.nome + " caiu. +" + e.xp.ToString("0.0") + " XP");
                    if (e.drops != null) foreach (var d in e.drops) sb.Append(" · ").Append(d.material.Replace("_", " ")).Append(" (").Append(d.raridade).Append(")");
                    hud.Registro(sb.ToString(), "#5fcf8a");
                    if (alvo == e.criatura) alvo = "";
                    break;
                }
                case "desistiu": hud.Registro(NomeDaCriatura(e.criatura) + " desistiu e voltou para o seu canto.", "#c9b89c"); break;
                case "falhou": hud.MostrarErro(Capitalizar(e.motivo)); Sons.Falha(); break;
                case "interrompida": hud.MostrarErro("Interrompida: " + e.motivo); break;
                case "efeito": hud.Registro(NomeDe(e.id) + " fez efeito.", "#8fd0ff"); break;
                case "derrota": hud.Registro("Você caiu.", "#e5484d"); alvo = ""; break;
                case "renasceu": hud.Mensagem("De volta à entrada da vila. A vida volta sozinha fora de combate."); break;
            }
        }

        static void Animar(Transform t)
        {
            var a = t.GetComponent<Animacao>();
            if (a != null) a.Atacar();
        }

        static string Capitalizar(string s) { return string.IsNullOrEmpty(s) ? s : char.ToUpper(s[0]) + s.Substring(1); }

        // --- mundo e perfil (iguais aos da luta clássica) ---------------------------------------------
        void AtualizarMundo()
        {
            if (buscandoMundo || Time.time < proximoMundo) return;
            proximoMundo = Time.time + 4f;
            StartCoroutine(BuscarMundo());
        }

        IEnumerator BuscarMundo()
        {
            buscandoMundo = true;
            yield return rede.Get("/api/mundo", txt =>
            {
                var m = JsonUtility.FromJson<MundoPublico>(txt);
                hud.Mundo(m, zona);
                if (m.eventos != null)
                    foreach (var e in m.eventos)
                    {
                        if (e.id <= ultimoEventoDoMundo) continue;
                        ultimoEventoDoMundo = e.id;
                        string cor = e.tipo == "estouro" ? "#ff8a7a" : e.tipo == "mare" ? "#8fd0ff" : e.tipo == "mutacao" ? "#c98aff" : "#e7c77a";
                        hud.Registro("[Dia " + e.dia + "] " + e.texto, cor);
                    }
            }, e => { });
            buscandoMundo = false;
        }

        IEnumerator BuscarPerfil()
        {
            yield return rede.Post("/api/perfil", "{\"token\":" + ClienteCardinal.Texto(token) + "}", txt =>
            {
                perfil = JsonUtility.FromJson<PerfilCompleto>(txt);
                if (hud.MenuAberto) hud.MenuVivo(true, perfil);
            }, e => { });
        }
    }
}
