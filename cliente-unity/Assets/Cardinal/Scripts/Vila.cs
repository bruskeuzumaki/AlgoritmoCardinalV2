// A vila: pontos de interação (Mestra da Guilda, bigorna). Chegue perto e aperte E.
using UnityEngine;

namespace Cardinal
{
    public class Vila : MonoBehaviour
    {
        public Jogador jogador;
        public Hud hud;
        public PainelGuilda guilda;
        public ForjaCliente forja;
        public Transform mestraDaGuilda;
        public Transform bigorna;
        public float alcance = 3.5f;

        void Update()
        {
            if (Interface.Ocupada || jogador == null) { hud.Dica(""); return; }
            Vector3 p = jogador.transform.position;
            bool pertoGuilda = mestraDaGuilda != null && Vector3.Distance(p, mestraDaGuilda.position) <= alcance;
            bool pertoBigorna = bigorna != null && Vector3.Distance(p, bigorna.position) <= alcance;
            if (pertoGuilda)
            {
                hud.Dica("E: falar com a Mestra da Guilda");
                if (Entrada.Apertou(Tecla.E)) guilda.Abrir();
            }
            else if (pertoBigorna)
            {
                hud.Dica("E: usar a bigorna");
                if (Entrada.Apertou(Tecla.E)) forja.Abrir();
            }
            else hud.Dica("");
        }
    }
}
