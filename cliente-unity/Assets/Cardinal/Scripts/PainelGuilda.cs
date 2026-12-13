// O balcão da Guilda de Aventureiros (falar com a Mestra na vila, tecla E).
// Mostra suas moedas, os pedidos que você aceitou (com progresso, Entregar e Abandonar), os contratos de caça
// (sempre há) e os pedidos do mundo que você consegue cumprir. Vende o saque da mochila.
using System.Collections;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace Cardinal
{
    public class PainelGuilda : MonoBehaviour
    {
        public ClienteCardinal rede;
        public ZonaVivaCliente zona;
        public Hud hud;

        RectTransform tela, painel, lista;
        Text cabecalho, aviso;
        QuadroDaGuilda quadro;
        bool aberto;

        public bool Aberto { get { return aberto; } }
        public QuadroDaGuilda Ultimo { get { return quadro; } }

        void Awake()
        {
            tela = Ui.Tela("Guilda", 20);
            painel = Ui.Caixa(tela, "Painel", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(860, 720), Ui.Moldura);
            painel.gameObject.AddComponent<Outline>().effectColor = Ui.Ouro;
            Ui.Rotulo(painel, "Guilda de Aventureiros", 30, Ui.Ouro, TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, -16), new Vector2(600, 40));
            cabecalho = Ui.Rotulo(painel, "", 16, Ui.Texto, TextAnchor.UpperRight, new Vector2(1, 1), new Vector2(1, 1), new Vector2(-24, -24), new Vector2(400, 24));
            aviso = Ui.Rotulo(painel, "", 15, new Color32(0x8f, 0xd0, 0xff, 255), TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, -58), new Vector2(812, 22));
            lista = Ui.Caixa(painel, "Lista", new Vector2(0, 1), new Vector2(0, 1), new Vector2(0, -86), new Vector2(860, 570), new Color(0, 0, 0, 0));
            Ui.Botao(painel, "Fechar (Esc)", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-24, 18), new Vector2(160, 40), Fechar);
            tela.gameObject.SetActive(false);
        }

        public void Abrir()
        {
            aberto = true;
            Interface.Ocupada = true;
            tela.gameObject.SetActive(true);
            aviso.text = "";
            StartCoroutine(Chamar("/api/guilda", ""));
        }

        public void Fechar()
        {
            aberto = false;
            Interface.Ocupada = false;
            tela.gameObject.SetActive(false);
        }

        void Update()
        {
            if (aberto && Entrada.Apertou(Tecla.Esc)) Fechar();
        }

        IEnumerator Chamar(string rota, string pedido)
        {
            string corpo = "{\"token\":" + ClienteCardinal.Texto(zona.Token ?? "") + (pedido.Length > 0 ? ",\"pedido\":" + ClienteCardinal.Texto(pedido) : "") + "}";
            yield return rede.Post(rota, corpo, txt =>
            {
                quadro = JsonUtility.FromJson<QuadroDaGuilda>(txt);
                if (quadro.entregue != null && !string.IsNullOrEmpty(quadro.entregue.id))
                {
                    aviso.text = "Entregue! +" + quadro.entregue.recompensa + " moedas. " + quadro.entregue.mudanca;
                    hud.Registro("Guilda: pedido entregue, +" + quadro.entregue.recompensa + " moedas. " + quadro.entregue.mudanca, "#f2c35a");
                }
                if (quadro.venda != null && quadro.venda.itens > 0)
                {
                    aviso.text = "Vendeu " + quadro.venda.itens + " itens por " + quadro.venda.moedas + " moedas.";
                    hud.Registro("Guilda: saque vendido por " + quadro.venda.moedas + " moedas.", "#f2c35a");
                }
                if (quadro.expirados != null && quadro.expirados.Length > 0) aviso.text = "Um pedido aceito venceu e voltou para a Guilda.";
                Montar();
            }, e => aviso.text = e);
        }

        void Montar()
        {
            Ui.Limpar(lista);
            cabecalho.text = "Dia " + quadro.dia + "  ·  " + quadro.moedas + " moedas";
            float y = 0f;

            // mochila
            int itens = quadro.saque != null ? quadro.saque.itens : 0;
            Ui.Rotulo(lista, "Mochila: " + itens + " itens de saque (a Guilda paga " + (quadro.saque != null ? quadro.saque.valor : 0) + " moedas)",
                      15, Ui.Suave, TextAnchor.MiddleLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, y - 4), new Vector2(560, 30));
            if (itens > 0)
                Ui.Botao(lista, "Vender saque", new Vector2(1, 1), new Vector2(1, 1), new Vector2(-24, y - 4), new Vector2(160, 30),
                         () => StartCoroutine(Chamar("/api/guilda/vender", "")), Ui.BotaoBom);
            y -= 44f;

            y = Secao("Seus pedidos", y);
            if (quadro.meus == null || quadro.meus.Length == 0) y = Linha("Nenhum. Aceite um contrato abaixo.", "", y, 26f);
            else
                foreach (var m in quadro.meus)
                {
                    string prog = m.tipo == "caca" ? m.feitos + " / " + m.total : (m.pronto ? "obra pronta para entregar" : "forje com nota " + m.total + "+ na bigorna");
                    var id = m.id;
                    y = Linha(m.titulo, prog + "  ·  " + m.recompensa + " moedas", y, 46f);
                    Ui.Botao(lista, "Entregar", new Vector2(1, 1), new Vector2(1, 1), new Vector2(-150, y + 40), new Vector2(110, 30),
                             () => StartCoroutine(Chamar("/api/guilda/entregar", id)), m.pronto ? Ui.BotaoBom : Ui.CorDoBotao);
                    Ui.Botao(lista, "Abandonar", new Vector2(1, 1), new Vector2(1, 1), new Vector2(-24, y + 40), new Vector2(110, 30),
                             () => StartCoroutine(Chamar("/api/guilda/abandonar", id)));
                }

            y = Secao("Contratos de caça (sempre abertos)", y);
            foreach (var c in quadro.contratos) y = ItemDoQuadro(c, c.titulo, y);

            y = Secao("Pedidos do mundo", y);
            if (quadro.pedidos == null || quadro.pedidos.Length == 0) y = Linha("O quadro do mundo está vazio agora (os aventureiros do mundo atendem rápido).", "", y, 26f);
            else
                for (int i = 0; i < Mathf.Min(4, quadro.pedidos.Length); i++)
                {
                    var p = quadro.pedidos[i];
                    y = ItemDoQuadro(p, p.emissor + ": " + p.requisito, y);
                }
        }

        float Secao(string titulo, float y)
        {
            y -= 8f;
            Ui.Rotulo(lista, titulo, 18, Ui.Ouro, TextAnchor.MiddleLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, y), new Vector2(800, 28));
            return y - 32f;
        }

        float Linha(string titulo, string detalhe, float y, float altura)
        {
            Ui.Rotulo(lista, titulo, 15, Ui.Texto, TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, y), new Vector2(560, 22));
            if (detalhe.Length > 0)
                Ui.Rotulo(lista, detalhe, 13, Ui.Suave, TextAnchor.UpperLeft, new Vector2(0, 1), new Vector2(0, 1), new Vector2(24, y - 21), new Vector2(560, 20));
            return y - altura;
        }

        float ItemDoQuadro(PedidoDoQuadro p, string titulo, float y)
        {
            bool aceito = false;
            if (quadro.meus != null) foreach (var m in quadro.meus) if (m.id == p.id) aceito = true;
            string detalhe = (p.disponivel ? p.recompensa + " moedas" : p.motivo) + (p.texto != null && p.texto.Length > 0 && p.do_mundo ? "" : "");
            y = Linha(titulo, detalhe, y, 46f);
            if (p.disponivel && !aceito)
            {
                var id = p.id;
                Ui.Botao(lista, "Aceitar", new Vector2(1, 1), new Vector2(1, 1), new Vector2(-24, y + 40), new Vector2(110, 30),
                         () => StartCoroutine(Chamar("/api/guilda/aceitar", id)), Ui.BotaoBom);
            }
            return y;
        }
    }
}
