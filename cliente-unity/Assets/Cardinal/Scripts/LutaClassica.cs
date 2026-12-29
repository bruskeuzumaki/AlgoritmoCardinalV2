// A luta no modo clássico (alvo selecionado), falando com /api/classico/* do servidor.
// Tab ou clique seleciona o alvo; 1 a 0 usam as habilidades da barra; WASD anda; Enter começa outra luta.
// Este script não calcula dano nem decide nada: manda a posição e as habilidades, e desenha o retrato.
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Cardinal
{
    public class LutaClassica : MonoBehaviour
    {
        public ClienteCardinal rede;
        public Jogador jogador;
        public Transform monstro;
        public GameObject anelDeAlvo;
        public Hud hud;
        [Tooltip("aprendiz, guerreiro, ferreiro ou guardiao")]
        public string preset = "guerreiro";
        public string zona = "campo_aberto";

        string token;
        InicioClassico ini;
        float t0;
        bool ativo, enviando, alvoSelecionado, ocupado;
        readonly List<string> fila = new List<string>();
        readonly HashSet<string> vistos = new HashSet<string>();
        readonly Dictionary<string, float> prontoEm = new Dictionary<string, float>();
        readonly Dictionary<string, string> nomes = new Dictionary<string, string>();
        float gcdAte, proximoEnvio, conjInicio, conjFim;
        string conjId = "";
        Vector2 ultimaPosEnviada = new Vector2(999, 999);
        Vector3 monstroDestino;
        float proximoMundo;
        int ultimoEventoDoMundo = -1;
        bool buscandoMundo;
        PerfilCompleto perfil;

        float Agora { get { return Time.realtimeSinceStartup - t0; } }

        IEnumerator Start()
        {
            hud.Mensagem("Conectando ao servidor...");
            yield return Entrar();
        }

        IEnumerator Entrar()
        {
            ocupado = true;
            hud.EsconderFim();
            if (string.IsNullOrEmpty(token))
            {
                yield return rede.Post("/api/jogador", "{\"preset\":" + ClienteCardinal.Texto(preset) + "}",
                    txt => token = JsonUtility.FromJson<Perfil>(txt).token,
                    e => hud.Mensagem("Sem servidor (" + e + "). Rode: python servidor.py  e aperte Enter."));
            }
            if (!string.IsNullOrEmpty(token))
            {
                string corpo = "{\"token\":" + ClienteCardinal.Texto(token) + ",\"zona\":" + ClienteCardinal.Texto(zona) + "}";
                yield return rede.Post("/api/classico/iniciar", corpo, txt => Comecar(JsonUtility.FromJson<InicioClassico>(txt)),
                    e => hud.Mensagem("Não deu para começar a luta: " + e + ". Enter tenta de novo."));
            }
            ocupado = false;
        }

        void Comecar(InicioClassico i)
        {
            ini = i;
            t0 = Time.realtimeSinceStartup;
            ativo = true;
            alvoSelecionado = false;
            fila.Clear(); vistos.Clear(); prontoEm.Clear(); nomes.Clear();
            gcdAte = 0f; conjId = "";
            foreach (var b in i.barra) nomes[b.id] = b.nome;
            var pj = i.regras.inicio_do_jogador;
            var pm = i.regras.inicio_do_monstro;
            jogador.Corrigir(new Vector2(pj[0], pj[1]));
            ultimaPosEnviada = new Vector2(pj[0], pj[1]);
            monstro.gameObject.SetActive(true);
            var modelos = monstro.GetComponent<ModelosDeMonstro>();
            if (modelos != null) modelos.Mostrar(i.monstro.id);
            monstro.position = new Vector3(pm[0], 0f, pm[1]);
            monstroDestino = monstro.position;
            hud.MontarBarra(i.barra);
            hud.Mensagem((i.monstro.errante ? "A área estava vazia: um " + i.monstro.nome + " errante apareceu. " : i.monstro.nome + " está à frente. ")
                         + "Tab seleciona; 1 a " + Mathf.Min(10, i.barra.Length) + " usam as habilidades.");
            hud.Registro("Uma luta começou contra " + i.monstro.nome + ".", "#f2c35a");
            Receber(i.retrato);
        }

        void Update()
        {
            AtualizarMundo();
            if (Entrada.Apertou(Tecla.M) && !string.IsNullOrEmpty(token))
            {
                bool abrir = !hud.MenuAberto;
                hud.MenuVivo(abrir, perfil);
                if (abrir) StartCoroutine(BuscarPerfil());
            }
            hud.Minimapa(jogador.Chao, new Vector2(monstro.position.x, monstro.position.z), monstro.gameObject.activeSelf);
            if (!ativo)
            {
                if (Entrada.Apertou(Tecla.Enter) && !ocupado) StartCoroutine(Entrar());
                return;
            }
            if (Entrada.Apertou(Tecla.Tab)) Selecionar(true);
            if (Entrada.Apertou(Tecla.Esc)) Selecionar(false);
            if (Entrada.CliqueEsquerdo && Camera.main != null)
            {
                RaycastHit hit;
                if (Physics.Raycast(Camera.main.ScreenPointToRay(Entrada.PosicaoDoMouse), out hit, 300f))
                    Selecionar(hit.transform == monstro || hit.transform.IsChildOf(monstro));
            }
            for (int k = 0; k < 10; k++)
                if (Entrada.Apertou((Tecla)((int)Tecla.N1 + k))) Usar(k);

            Vector2 p = jogador.Chao;
            if (Time.time >= proximoEnvio && !enviando)
            {
                if ((p - ultimaPosEnviada).magnitude > 0.05f)
                {
                    fila.Add("{\"tipo\":\"posicao\",\"t\":" + ClienteCardinal.Num(Agora) + ",\"x\":" + ClienteCardinal.Num(p.x) + ",\"z\":" + ClienteCardinal.Num(p.y) + "}");
                    ultimaPosEnviada = p;
                }
                proximoEnvio = Time.time + 0.1f;
                StartCoroutine(Enviar());
            }

            monstro.position = Vector3.MoveTowards(monstro.position, monstroDestino, 9f * Time.deltaTime);
            Vector3 olhar = jogador.transform.position - monstro.position;
            olhar.y = 0f;
            if (olhar.sqrMagnitude > 0.01f) monstro.rotation = Quaternion.Slerp(monstro.rotation, Quaternion.LookRotation(olhar), 8f * Time.deltaTime);
            if (anelDeAlvo != null) anelDeAlvo.SetActive(alvoSelecionado);

            var restante = new Dictionary<string, float>();
            foreach (var kv in prontoEm) restante[kv.Key] = Mathf.Max(0f, kv.Value - Agora);
            hud.Recargas(restante, Mathf.Max(0f, gcdAte - Agora));
            bool conj = conjId.Length > 0 && Agora < conjFim + 0.2f;
            hud.MostrarConjuracao(conj ? NomeDe(conjId) : "", conj ? Mathf.InverseLerp(conjInicio, conjFim, Agora) : 0f, conj);
        }

        // o mundo continua vivo enquanto você luta: dia, marés, estouros, rumores e o quadro da Guilda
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

        void Selecionar(bool sim)
        {
            alvoSelecionado = sim && monstro.gameObject.activeSelf;
            hud.Alvo(ini != null ? ini.monstro.nome : "", ultimaVida, alvoSelecionado);
        }

        void Usar(int k)
        {
            if (ini == null || k >= ini.barra.Length) return;
            var b = ini.barra[k];
            if (!alvoSelecionado && b.efeito != "defesa") { hud.MostrarErro("Nenhum alvo selecionado"); return; }
            if (alvoSelecionado) jogador.Olhar(monstro.position);
            fila.Add("{\"tipo\":\"habilidade\",\"t\":" + ClienteCardinal.Num(Agora) + ",\"id\":" + ClienteCardinal.Texto(b.id) + "}");
        }

        IEnumerator Enviar()
        {
            enviando = true;
            var lote = new List<string>(fila);
            fila.Clear();
            var sb = new StringBuilder();
            sb.Append("{\"token\":").Append(ClienteCardinal.Texto(token)).Append(",\"luta\":").Append(ClienteCardinal.Texto(ini.luta)).Append(",\"entradas\":[");
            sb.Append(string.Join(",", lote)).Append("]}");
            yield return rede.Post("/api/classico/entradas", sb.ToString(), txt => Receber(JsonUtility.FromJson<Retrato>(txt)), e => hud.MostrarErro(e));
            enviando = false;
        }

        float ultimaVida = 1f;

        void Receber(Retrato r)
        {
            if (r == null || !ativo) return;
            var j = r.jogador;
            hud.AtualizarJogador(j.hp, j.hp_max, j.calor);
            ultimaVida = r.monstro.vida;
            hud.Alvo(ini.monstro.nome, r.monstro.vida, alvoSelecionado);
            monstroDestino = new Vector3(r.monstro.pos[0], 0f, r.monstro.pos[1]);
            var servidor = new Vector2(j.pos[0], j.pos[1]);
            if ((servidor - jogador.Chao).magnitude > 1.5f) { jogador.Corrigir(servidor); ultimaPosEnviada = servidor; }
            float atraso = Agora - r.t;   // o retrato é do instante r.t; o relógio local já andou
            gcdAte = r.t + j.recarga_global + atraso;
            prontoEm.Clear();
            if (j.recargas_lista != null) foreach (var rc in j.recargas_lista) prontoEm[rc.id] = r.t + rc.resta + atraso;
            if (j.conjurando != null && !string.IsNullOrEmpty(j.conjurando.id))
            {
                conjId = j.conjurando.id; conjInicio = j.conjurando.inicio; conjFim = j.conjurando.fim;
            }
            else conjId = "";
            if (r.eventos != null) foreach (var e in r.eventos) TratarEvento(e);
            if (r.encerrada && ativo) StartCoroutine(Concluir());
        }

        string NomeDe(string id) { string n; return id != null && nomes.TryGetValue(id, out n) ? n : id; }

        void TratarEvento(Evento e)
        {
            if (!vistos.Add(e.Chave())) return;
            switch (e.tipo)
            {
                case "dano":
                    bool auto = e.fonte == "automatico";
                    Animar(jogador.transform);
                    hud.Flutuar(Mathf.RoundToInt(e.valor).ToString(), monstro.position, auto ? Color.white : new Color32(0xff, 0xd3, 0x4a, 255), auto ? 24 : 32);
                    hud.Registro((auto ? "Seu ataque" : NomeDe(e.fonte)) + " causou " + Mathf.RoundToInt(e.valor) + " de dano.");
                    break;
                case "ferido":
                    Animar(monstro);
                    hud.Flutuar("-" + Mathf.RoundToInt(e.valor), jogador.transform.position, new Color32(0xff, 0x5a, 0x4a, 255), 26);
                    hud.Registro(ini.monstro.nome + " acertou você: " + Mathf.RoundToInt(e.valor) + ".", "#ff8a7a");
                    break;
                case "falhou": hud.MostrarErro(Capitalizar(e.motivo)); break;
                case "interrompida": hud.MostrarErro("Interrompida: " + e.motivo); break;
                case "efeito": hud.Registro(NomeDe(e.id) + " fez efeito.", "#8fd0ff"); break;
                case "vitoria": hud.Registro(ini.monstro.nome + " caiu.", "#5fcf8a"); break;
                case "derrota": hud.Registro("Você caiu.", "#e5484d"); break;
            }
        }

        static void Animar(Transform t)
        {
            var a = t.GetComponent<Animacao>();
            if (a != null) a.Atacar();
        }

        static string Capitalizar(string s) { return string.IsNullOrEmpty(s) ? s : char.ToUpper(s[0]) + s.Substring(1); }

        IEnumerator Concluir()
        {
            ativo = false;
            ocupado = true;
            while (enviando) yield return null;
            string corpo = "{\"token\":" + ClienteCardinal.Texto(token) + ",\"luta\":" + ClienteCardinal.Texto(ini.luta) + "}";
            yield return rede.Post("/api/classico/concluir", corpo, txt =>
            {
                var f = JsonUtility.FromJson<FimDaLuta>(txt);
                if (f.venceu) monstro.gameObject.SetActive(false);
                var sb = new StringBuilder();
                sb.Append("Tempo ").Append(f.tempo.ToString("0.0")).Append(" s · dano ").Append(Mathf.RoundToInt(f.dano));
                if (f.venceu)
                {
                    sb.Append("\nXP +").Append(f.xp.ToString("0.0"));
                    if (f.drops != null && f.drops.Length > 0)
                        foreach (var d in f.drops) sb.Append("\n").Append(d.material.Replace("_", " ")).Append(" (").Append(d.raridade).Append(")");
                    else sb.Append("\nNada caiu desta vez.");
                }
                sb.Append("\n\nEnter: nova luta");
                hud.Fim(f.venceu, sb.ToString());
                Selecionar(false);
            }, e => hud.Mensagem("Erro ao concluir: " + e));
            ocupado = false;
        }
    }
}
