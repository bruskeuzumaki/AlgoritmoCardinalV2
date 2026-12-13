// Guarda os modelos de cada monstro (filhos deste objeto) e mostra o da luta atual.
// Sem modelo para o id, mostra a forma simples ("padrao").
using System;
using UnityEngine;

namespace Cardinal
{
    public class ModelosDeMonstro : MonoBehaviour
    {
        [Serializable] public class Par { public string id; public GameObject modelo; }

        public GameObject padrao;
        public Par[] modelos = new Par[0];

        public void Mostrar(string id)
        {
            bool achou = false;
            foreach (var p in modelos)
            {
                bool este = p.modelo != null && p.id == id;
                if (p.modelo != null) p.modelo.SetActive(este);
                achou |= este;
            }
            if (padrao != null) padrao.SetActive(!achou);
        }
    }
}
