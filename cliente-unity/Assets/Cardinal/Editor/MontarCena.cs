// Menu "Cardinal > Montar cena de teste": monta o Campo Aberto por código (chão, vila, árvores, jogador,
// lobo, câmera e HUD) e salva em Assets/Cardinal/Cenas/CampoAberto.unity.
// Feito por código para não depender de arquivos de cena escritos à mão. Formas simples e coloridas
// por enquanto: a arte de verdade entra depois, sem mudar os scripts.
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Cardinal.Ferramentas
{
    public static class MontarCena
    {
        const string Pasta = "Assets/Cardinal";

        [MenuItem("Cardinal/Montar cena de teste")]
        public static void Montar()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            // o servidor local é http://127.0.0.1 (sem https): o Unity precisa permitir
            PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed;
            GarantirPasta(Pasta, "Materiais");
            GarantirPasta(Pasta, "Cenas");

            var cena = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);

            var grama = Mat("Grama", new Color32(0x6f, 0xb4, 0x55, 255));
            var terra = Mat("Terra", new Color32(0xd8, 0xb5, 0x7a, 255));
            var folhas = Mat("Folhas", new Color32(0x3f, 0x7d, 0x3a, 255));
            var madeira = Mat("Madeira", new Color32(0x6b, 0x4a, 0x2a, 255));
            var parede = Mat("Parede", new Color32(0xe8, 0xd2, 0xa8, 255));
            var telhado = Mat("Telhado", new Color32(0xc4, 0x55, 0x3a, 255));
            var roupa = Mat("Jogador", new Color32(0x4a, 0x6f, 0xa8, 255));
            var pele = Mat("Pele", new Color32(0xe9, 0xc3, 0x9a, 255));
            var aco = Mat("Aco", new Color32(0x9a, 0xa0, 0xa8, 255));
            var lobo = Mat("Lobo", new Color32(0x7d, 0x87, 0x96, 255));
            var olhos = Mat("Olhos", new Color32(0xff, 0xd3, 0x4a, 255));
            var anel = Mat("Anel", new Color32(0xff, 0x5a, 0x4a, 255));

            // chão e trilha
            var chao = Prim(PrimitiveType.Plane, "Chao", null, new Vector3(0, 0, 10), new Vector3(16, 1, 16), grama);
            Prim(PrimitiveType.Cube, "Trilha", null, new Vector3(0, 0.01f, 10), new Vector3(4, 0.02f, 80), terra).GetComponent<Collider>().enabled = false;

            // vila: algumas casas atrás do jogador
            for (int i = 0; i < 3; i++)
            {
                var casa = new GameObject("Casa " + (i + 1)).transform;
                casa.position = new Vector3(-12 + i * 12, 0, -14 - (i % 2) * 4);
                Prim(PrimitiveType.Cube, "Paredes", casa, new Vector3(0, 1.5f, 0), new Vector3(5, 3, 4), parede);
                var t = Prim(PrimitiveType.Cube, "Telhado", casa, new Vector3(0, 3.6f, 0), new Vector3(3.6f, 3.6f, 4.2f), telhado);
                t.transform.localRotation = Quaternion.Euler(0, 0, 45);
                t.transform.localScale = new Vector3(3.6f, 3.6f, 4.2f);
                Prim(PrimitiveType.Cube, "Porta", casa, new Vector3(0, 0.9f, 2.01f), new Vector3(1, 1.8f, 0.05f), madeira);
            }

            // árvores espalhadas
            var rng = new System.Random(7);
            for (int i = 0; i < 28; i++)
            {
                float x = (float)(rng.NextDouble() * 140 - 70), z = (float)(rng.NextDouble() * 140 - 60);
                if (Mathf.Abs(x) < 6f && z > -20f && z < 40f) continue;   // deixa a trilha e a arena livres
                var arv = new GameObject("Arvore").transform;
                arv.position = new Vector3(x, 0, z);
                float s = 0.8f + (float)rng.NextDouble() * 0.8f;
                Prim(PrimitiveType.Cylinder, "Tronco", arv, new Vector3(0, 1.2f * s, 0), new Vector3(0.5f * s, 1.2f * s, 0.5f * s), madeira);
                Prim(PrimitiveType.Sphere, "Copa", arv, new Vector3(0, 3.2f * s, 0), new Vector3(3f * s, 3f * s, 3f * s), folhas);
            }

            // jogador
            var jog = new GameObject("Jogador").transform;
            jog.position = Vector3.zero;
            Prim(PrimitiveType.Capsule, "Corpo", jog, new Vector3(0, 1f, 0), new Vector3(0.9f, 1f, 0.9f), roupa);
            Prim(PrimitiveType.Sphere, "Cabeca", jog, new Vector3(0, 2.15f, 0), new Vector3(0.6f, 0.6f, 0.6f), pele);
            Prim(PrimitiveType.Cube, "Espada", jog, new Vector3(0.55f, 1.2f, 0.4f), new Vector3(0.1f, 0.1f, 1.3f), aco);

            // o alvo: um lobo de formas simples
            var mon = new GameObject("Monstro").transform;
            mon.position = new Vector3(0, 0, 14);
            var corpo = Prim(PrimitiveType.Capsule, "Corpo", mon, new Vector3(0, 0.8f, 0), new Vector3(0.9f, 1.1f, 0.9f), lobo);
            corpo.transform.localRotation = Quaternion.Euler(90, 0, 0);
            Prim(PrimitiveType.Sphere, "Cabeca", mon, new Vector3(0, 1.1f, 1.1f), new Vector3(0.7f, 0.6f, 0.8f), lobo);
            Prim(PrimitiveType.Sphere, "Olho E", mon, new Vector3(-0.18f, 1.22f, 1.45f), Vector3.one * 0.12f, olhos);
            Prim(PrimitiveType.Sphere, "Olho D", mon, new Vector3(0.18f, 1.22f, 1.45f), Vector3.one * 0.12f, olhos);
            var aneis = Prim(PrimitiveType.Cylinder, "Anel de alvo", mon, new Vector3(0, 0.02f, 0), new Vector3(2.6f, 0.01f, 2.6f), anel);
            Object.DestroyImmediate(aneis.GetComponent<Collider>());
            aneis.SetActive(false);

            // câmera
            var cam = Camera.main;
            var ctp = cam.gameObject.AddComponent<CameraTerceiraPessoa>();
            ctp.alvo = jog;
            var jc = jog.gameObject.AddComponent<Jogador>();
            jc.cam = ctp;

            // o cérebro: rede, HUD e luta
            var cerebro = new GameObject("Cardinal");
            var rede = cerebro.AddComponent<ClienteCardinal>();
            var hud = cerebro.AddComponent<Hud>();
            var luta = cerebro.AddComponent<LutaClassica>();
            luta.rede = rede; luta.jogador = jc; luta.monstro = mon; luta.anelDeAlvo = aneis; luta.hud = hud;

            RenderSettings.ambientLight = new Color(0.55f, 0.6f, 0.7f);
            Selection.activeGameObject = cerebro;
            string caminho = Pasta + "/Cenas/CampoAberto.unity";
            EditorSceneManager.SaveScene(cena, caminho);
            Debug.Log("Cardinal: cena montada em " + caminho + ". Rode o servidor (python servidor.py) e aperte Play.");
        }

        static void GarantirPasta(string pai, string nome)
        {
            if (!AssetDatabase.IsValidFolder(pai + "/" + nome)) AssetDatabase.CreateFolder(pai, nome);
        }

        static Material Mat(string nome, Color cor)
        {
            string caminho = Pasta + "/Materiais/" + nome + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(caminho);
            if (m == null)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) shader = Shader.Find("Standard");
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, caminho);
            }
            m.color = cor;
            EditorUtility.SetDirty(m);
            return m;
        }

        static GameObject Prim(PrimitiveType tipo, string nome, Transform pai, Vector3 pos, Vector3 escala, Material mat)
        {
            var go = GameObject.CreatePrimitive(tipo);
            go.name = nome;
            if (pai != null) go.transform.SetParent(pai, false);
            go.transform.localPosition = pos;
            go.transform.localScale = escala;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }
    }
}
