// O que o servidor do Algoritmo Cardinal responde, no formato que o JsonUtility do Unity entende.
// Os nomes dos campos são os do JSON (em português). Campo que não vem fica com o valor padrão.
using System;

namespace Cardinal
{
    [Serializable] public class Perfil { public string token; public string preset; public string nome; public float poder; public float xp; public int vitorias; public int derrotas; }

    [Serializable] public class MonstroInfo { public string id; public string nome; public bool chefe; public int mutacao; public bool errante; }

    [Serializable]
    public class ItemDaBarra
    {
        public string id; public string nome; public string tipo; public float custo_calor;
        public float recarga; public float conjuracao; public float alcance_min; public float alcance_max; public string efeito;
    }

    [Serializable]
    public class RegrasClassico
    {
        public float recarga_global; public float alcance_corpo; public float velocidade_de_corrida; public float velocidade_da_arma;
        public float raio_de_aggro; public float limite; public float[] inicio_do_jogador; public float[] inicio_do_monstro;
        public float tolerancia_na_conjuracao;
    }

    [Serializable] public class Conjuracao { public string id; public float inicio; public float fim; }

    [Serializable] public class Recarga { public string id; public float resta; }

    [Serializable]
    public class EstadoJogador
    {
        public float hp; public float hp_max; public float calor; public float[] pos; public Conjuracao conjurando;
        public float recarga_global; public Recarga[] recargas_lista; public float defesa;
    }

    [Serializable] public class EstadoMonstro { public float vida; public float[] pos; public bool aggro; public float atordoado; }

    [Serializable]
    public class Evento
    {
        public float t; public string tipo; public string fonte; public float valor; public string id; public string motivo; public float fim; public float ate;
        public string Chave() { return t.ToString("0.000") + "|" + tipo + "|" + id + "|" + fonte + "|" + valor.ToString("0.0"); }
    }

    [Serializable]
    public class Retrato
    {
        public float t; public bool encerrada; public bool venceu; public EstadoJogador jogador; public EstadoMonstro monstro;
        public float dano; public Evento[] eventos;
    }

    [Serializable]
    public class InicioClassico
    {
        public string luta; public int semente; public MonstroInfo monstro; public ItemDaBarra[] barra; public RegrasClassico regras;
        public Retrato retrato; public float ajuda_de_aprendiz;
    }

    [Serializable] public class Drop { public string material; public string raridade; }

    [Serializable] public class FimDaLuta { public bool venceu; public float tempo; public float dano; public float xp; public Drop[] drops; }

    [Serializable] public class Erro { public string erro; }

    // --- mundo público (GET /api/mundo) e perfil (POST /api/perfil) ---
    [Serializable] public class ZonaPublica { public string id; public string nome; public float poder_minimo; public bool mare; public bool estouro; public int mutacao; }
    [Serializable] public class EventoDoMundo { public int id; public int dia; public string tipo; public string texto; }
    [Serializable] public class PedidoDaGuilda { public int id; public string texto; public string emissor; public int recompensa; public int expira_em; public string tipo; public string zona; }
    [Serializable] public class MundoPublico { public int dia; public ZonaPublica[] zonas; public EventoDoMundo[] eventos; public PedidoDaGuilda[] pedidos; }
    [Serializable] public class Obra { public string titulo; public string qualidade; public float nota; public bool trincou; }
    [Serializable]
    public class PerfilCompleto
    {
        public string preset; public string nome; public string texto; public float poder; public float calor; public float xp;
        public int vitorias; public int derrotas; public int moedas; public Drop[] inventario; public Obra[] obras;
    }

    // --- zona viva (/api/zona/*) ---
    [Serializable] public class ConjZona { public string id; public string alvo; public float inicio; public float fim; }

    [Serializable]
    public class JogadorZona
    {
        public string id; public string apelido; public string grupo;
        public float hp; public float hp_max; public float calor; public float[] pos; public bool caido; public float renasce_em;
        public string alvo; public bool em_combate; public ConjZona conjurando; public float recarga_global;
        public Recarga[] recargas_lista; public float defesa;
    }

    // outro jogador na mesma zona: só o que todos podem ver
    [Serializable]
    public class OutroJogador
    {
        public string id; public string apelido; public float[] pos; public float vida; public bool caido; public bool grupo; public string conjurando;
    }

    [Serializable]
    public class CriaturaZona
    {
        public string alvo_de;
        public string id; public string monstro; public string nome; public float[] pos; public string estado; public float vida;
        public bool contra_voce; public bool pacifica; public bool errante; public float golpe_pesado; public float atordoada;
    }

    [Serializable]
    public class EventoZona
    {
        public int n; public float t; public string tipo; public string criatura; public string fonte; public float valor;
        public string id; public string motivo; public float fim; public string nome; public string monstro; public float xp;
        public string golpe; public Drop[] drops;
        public string de; public string jogador; public string apelido; public string[] participantes;   // quem fez, nos eventos públicos
    }

    [Serializable] public class RetratoZona { public float t; public JogadorZona jogador; public OutroJogador[] outros; public CriaturaZona[] criaturas; public EventoZona[] eventos; }

    [Serializable]
    public class RegrasZona
    {
        public float recarga_global; public float alcance_corpo; public float velocidade_de_corrida; public float[] inicio_do_jogador;
        public float[] ponto_de_renascer; public float coleira; public float renascimento; public float golpe_pesado; public string[] interrompem;
    }

    [Serializable] public class InicioZona { public string id; public string apelido; public string zona_viva; public string zona; public string nome; public ItemDaBarra[] barra; public RegrasZona regras; public RetratoZona retrato; }

    // --- Guilda do jogador (/api/guilda*) ---
    [Serializable]
    public class PedidoDoQuadro
    {
        public string id; public string titulo; public string texto; public string emissor; public int recompensa; public int expira_em;
        public string tipo; public bool do_mundo; public bool disponivel; public string motivo; public string requisito; public string receita; public int total;
    }

    [Serializable] public class MeuPedido { public string id; public string titulo; public string tipo; public int feitos; public int total; public string receita; public int recompensa; public bool pronto; }
    [Serializable] public class SaqueDaMochila { public int itens; public int valor; }
    [Serializable] public class Entregue { public string id; public int recompensa; public string mudanca; public string obra; }
    [Serializable] public class Venda { public int itens; public int moedas; }

    [Serializable]
    public class QuadroDaGuilda
    {
        public int dia; public int moedas; public PedidoDoQuadro[] contratos; public PedidoDoQuadro[] pedidos; public MeuPedido[] meus;
        public SaqueDaMochila saque; public Entregue entregue; public Venda venda; public string[] expirados;
    }

    // --- forja ao vivo (/api/forja/*) ---
    [Serializable] public class ReceitaForja { public string id; public string titulo; public float[] perfil_alvo; public bool requer_tempera; }
    [Serializable] public class RevenirRegras { public float inicio; public float taxa; public float max; }
    [Serializable] public class RegrasForja { public float carga_plena; public float carga_maxima; public float intervalo_entre_batidas; public RevenirRegras revenir; }
    [Serializable] public class RespostaForja { public float t; public string tipo; public float posicao; public float forca; public string cor; public string resposta; public bool trincou; public float vel; }

    [Serializable]
    public class RetratoForja
    {
        public float t; public string fase; public string onde; public float fole; public string cor; public float incandescencia; public float[] perfil;
        public int golpes; public bool temperada; public bool trincou; public bool revenida; public float acabamento; public RespostaForja[] respostas;
    }

    [Serializable] public class InicioForja { public string forja; public ReceitaForja receita; public string material; public RegrasForja regras; public RetratoForja retrato; }
    [Serializable] public class ItemForjado { public float nota; public string qualidade; public float forma; public float acabamento; public bool trincou; public int golpes; public float tempo; }
    [Serializable] public class DefeitoForja { public string etapa; public int gravidade; public string mensagem; }
    [Serializable] public class FimDaForja { public ItemForjado item; public DefeitoForja[] defeitos; }
}
