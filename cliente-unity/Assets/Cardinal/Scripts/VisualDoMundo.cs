// Ficha de arte: diz quais modelos 3D usar no lugar das formas simples. Crie pelo menu
// "Cardinal > Criar ficha de arte", arraste os modelos (FBX ou prefab) e rode "Cardinal > Montar cena de teste".
// Campo vazio = a forma simples continua. Trocar a arte nunca mexe na regra do jogo.
using System;
using UnityEngine;

namespace Cardinal
{
    [CreateAssetMenu(menuName = "Cardinal/Ficha de arte", fileName = "VisualDoMundo")]
    public class VisualDoMundo : ScriptableObject
    {
        [Serializable]
        public class ModeloDeMonstro
        {
            [Tooltip("id do bestiário: coelho_chifrudo, lobo_cinzento, javali_de_ferro, golem_de_minerio...")]
            public string id;
            public GameObject modelo;
            [Tooltip("Altura em metros na cena")]
            public float altura = 1.2f;
            [Tooltip("Graus a girar se o modelo ficar virado para o lado errado (90, 180 ou -90). Normalmente 0: a frente é achada sozinha.")]
            public float giro = 0f;
            [Tooltip("Cor multiplicada sobre a do modelo. Transparente (alfa 0) = a cor padrão do monstro.")]
            public Color cor;
        }

        [Header("Personagem")]
        public GameObject jogador;
        public float alturaDoJogador = 1.9f;
        [Tooltip("Espada na mão direita. Vazio = procura 'sword_1handed' no projeto.")]
        public GameObject arma;

        [Header("Monstros (um por id do bestiário)")]
        public ModeloDeMonstro[] monstros = new ModeloDeMonstro[0];

        [Header("Cenário")]
        public GameObject[] arvores = new GameObject[0];
        public float alturaDasArvores = 5f;
        public GameObject casa;
        public float alturaDaCasa = 5f;

        [Header("Animações")]
        [Tooltip("Pasta extra onde procurar clipes (ex.: o pacote KayKit Character Animations). Vazio = só a pasta do modelo.")]
        public string pastaDeAnimacoes = "";
    }
}
