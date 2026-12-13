// Menu "Cardinal > Montar cena de teste": monta o Campo Aberto por código (chão, vila, árvores, jogador,
// monstro, câmera e HUD) e salva em Assets/Cardinal/Cenas/CampoAberto.unity.
// Se existir a ficha de arte (Assets/Cardinal/VisualDoMundo.asset, menu "Cardinal > Criar ficha de arte"),
// os modelos dela entram no lugar das formas simples, com tamanho ajustado e um controlador de animação
// criado a partir dos clipes do modelo (parado, correndo, atacando).
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Cardinal.Ferramentas
{
    public static class MontarCena
    {
        const string Pasta = "Assets/Cardinal";
        const string Ficha = Pasta + "/VisualDoMundo.asset";

        [MenuItem("Cardinal/Criar ficha de arte")]
        public static void CriarFicha()
        {
            var v = AssetDatabase.LoadAssetAtPath<VisualDoMundo>(Ficha);
            if (v == null)
            {
                v = ScriptableObject.CreateInstance<VisualDoMundo>();
                v.monstros = new[]
                {
                    new VisualDoMundo.ModeloDeMonstro { id = "coelho_chifrudo", altura = 0.7f },
                    new VisualDoMundo.ModeloDeMonstro { id = "lobo_cinzento", altura = 1.1f },
                    new VisualDoMundo.ModeloDeMonstro { id = "javali_de_ferro", altura = 1.1f },
                };
                AssetDatabase.CreateAsset(v, Ficha);
                AssetDatabase.SaveAssets();
            }
            Selection.activeObject = v;
            EditorGUIUtility.PingObject(v);
        }

        [MenuItem("Cardinal/Montar cena de teste")]
        public static void Montar()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            // o servidor local é http://127.0.0.1 (sem https): o Unity precisa permitir
            PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed;
            GarantirPasta(Pasta, "Materiais");
            GarantirPasta(Pasta, "Cenas");
            GarantirPasta(Pasta, "Animacoes");
            var arte = AssetDatabase.LoadAssetAtPath<VisualDoMundo>(Ficha);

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
            Prim(PrimitiveType.Plane, "Chao", null, new Vector3(0, 0, 10), new Vector3(16, 1, 16), grama);
            Prim(PrimitiveType.Cube, "Trilha", null, new Vector3(0, 0.01f, 10), new Vector3(4, 0.02f, 80), terra).GetComponent<Collider>().enabled = false;

            // vila: algumas casas atrás do jogador
            for (int i = 0; i < 3; i++)
            {
                var casa = new GameObject("Casa " + (i + 1)).transform;
                casa.position = new Vector3(-12 + i * 12, 0, -14 - (i % 2) * 4);
                if (arte != null && arte.casa != null)
                {
                    Modelo(arte.casa, casa, arte.alturaDaCasa, null);
                    casa.rotation = Quaternion.Euler(0, 180, 0);
                    continue;
                }
                Prim(PrimitiveType.Cube, "Paredes", casa, new Vector3(0, 1.5f, 0), new Vector3(5, 3, 4), parede);
                var t = Prim(PrimitiveType.Cube, "Telhado", casa, new Vector3(0, 3.6f, 0), new Vector3(3.6f, 3.6f, 4.2f), telhado);
                t.transform.localRotation = Quaternion.Euler(0, 0, 45);
                Prim(PrimitiveType.Cube, "Porta", casa, new Vector3(0, 0.9f, 2.01f), new Vector3(1, 1.8f, 0.05f), madeira);
            }

            // árvores espalhadas
            var rng = new System.Random(7);
            bool temArvores = arte != null && arte.arvores != null && System.Array.Exists(arte.arvores, a => a != null);
            for (int i = 0; i < 28; i++)
            {
                float x = (float)(rng.NextDouble() * 140 - 70), z = (float)(rng.NextDouble() * 140 - 60);
                float s = 0.8f + (float)rng.NextDouble() * 0.8f;
                if (Mathf.Abs(x) < 6f && z > -20f && z < 40f) continue;   // deixa a trilha e a arena livres
                var arv = new GameObject("Arvore").transform;
                arv.position = new Vector3(x, 0, z);
                if (temArvores)
                {
                    GameObject escolha = null;
                    while (escolha == null) escolha = arte.arvores[rng.Next(arte.arvores.Length)];
                    Modelo(escolha, arv, arte.alturaDasArvores * s, null);
                    arv.rotation = Quaternion.Euler(0, rng.Next(360), 0);
                    continue;
                }
                Prim(PrimitiveType.Cylinder, "Tronco", arv, new Vector3(0, 1.2f * s, 0), new Vector3(0.5f * s, 1.2f * s, 0.5f * s), madeira);
                Prim(PrimitiveType.Sphere, "Copa", arv, new Vector3(0, 3.2f * s, 0), new Vector3(3f * s, 3f * s, 3f * s), folhas);
            }

            // jogador
            var jog = new GameObject("Jogador").transform;
            jog.position = Vector3.zero;
            if (arte != null && arte.jogador != null) Modelo(arte.jogador, jog, arte.alturaDoJogador, arte.pastaDeAnimacoes ?? "");
            else
            {
                Prim(PrimitiveType.Capsule, "Corpo", jog, new Vector3(0, 1f, 0), new Vector3(0.9f, 1f, 0.9f), roupa);
                Prim(PrimitiveType.Sphere, "Cabeca", jog, new Vector3(0, 2.15f, 0), new Vector3(0.6f, 0.6f, 0.6f), pele);
                Prim(PrimitiveType.Cube, "Espada", jog, new Vector3(0.55f, 1.2f, 0.4f), new Vector3(0.1f, 0.1f, 1.3f), aco);
            }
            jog.gameObject.AddComponent<Animacao>();

            // o monstro: uma forma simples padrão e, se houver, um modelo por id do bestiário
            var mon = new GameObject("Monstro").transform;
            mon.position = new Vector3(0, 0, 14);
            var col = mon.gameObject.AddComponent<BoxCollider>();   // para o clique de seleção, com ou sem modelo
            col.center = new Vector3(0, 0.8f, 0.3f);
            col.size = new Vector3(1.4f, 1.6f, 2.4f);
            var padrao = new GameObject("Padrao").transform;
            padrao.SetParent(mon, false);
            var corpo = Prim(PrimitiveType.Capsule, "Corpo", padrao, new Vector3(0, 0.8f, 0), new Vector3(0.9f, 1.1f, 0.9f), lobo);
            corpo.transform.localRotation = Quaternion.Euler(90, 0, 0);
            Prim(PrimitiveType.Sphere, "Cabeca", padrao, new Vector3(0, 1.1f, 1.1f), new Vector3(0.7f, 0.6f, 0.8f), lobo);
            Prim(PrimitiveType.Sphere, "Olho E", padrao, new Vector3(-0.18f, 1.22f, 1.45f), Vector3.one * 0.12f, olhos);
            Prim(PrimitiveType.Sphere, "Olho D", padrao, new Vector3(0.18f, 1.22f, 1.45f), Vector3.one * 0.12f, olhos);
            var modelos = mon.gameObject.AddComponent<ModelosDeMonstro>();
            modelos.padrao = padrao.gameObject;
            var pares = new List<ModelosDeMonstro.Par>();
            if (arte != null && arte.monstros != null)
                foreach (var m in arte.monstros)
                {
                    if (m == null || m.modelo == null || string.IsNullOrEmpty(m.id)) continue;
                    var filho = new GameObject("Modelo " + m.id).transform;
                    filho.SetParent(mon, false);
                    Modelo(m.modelo, filho, m.altura, arte.pastaDeAnimacoes ?? "");
                    filho.gameObject.SetActive(false);
                    pares.Add(new ModelosDeMonstro.Par { id = m.id, modelo = filho.gameObject });
                }
            modelos.modelos = pares.ToArray();
            mon.gameObject.AddComponent<Animacao>();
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
            Debug.Log("Cardinal: cena montada em " + caminho + (arte != null ? " (com a ficha de arte)" : " (formas simples)")
                      + ". Rode o servidor (python servidor.py) e aperte Play.");
        }

        // ---------------------------------------------------------------------------------------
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

        // Instancia um modelo, ajusta a altura e apoia no chão. Com pastaDeAnimacoes != null, liga as animações.
        static GameObject Modelo(GameObject origem, Transform pai, float altura, string pastaDeAnimacoes)
        {
            var go = PrefabUtility.InstantiatePrefab(origem) as GameObject;
            if (go == null) go = Object.Instantiate(origem);
            go.transform.SetParent(pai, false);
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            var limites = Limites(go);
            if (limites.size.y > 0.001f)
            {
                float k = altura / limites.size.y;
                go.transform.localScale = go.transform.localScale * k;
                limites = Limites(go);
                go.transform.position += new Vector3(0, pai.position.y - limites.min.y, 0);
            }
            if (pastaDeAnimacoes != null) LigarAnimacoes(origem, go, pastaDeAnimacoes);
            return go;
        }

        static Bounds Limites(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return new Bounds(go.transform.position, Vector3.zero);
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        // Cria um controlador com Parado <-> Correndo pelo parâmetro "Velocidade" e um gatilho "Atacar".
        static void LigarAnimacoes(GameObject origem, GameObject instancia, string pastaExtra)
        {
            var clipes = Clipes(origem, pastaExtra);
            var parado = Achar(clipes, "idle", "parado");
            var correndo = Achar(clipes, "running_a", "run", "walk", "trot");
            var atacando = Achar(clipes, "1h_melee_attack", "attack", "slice", "bite");
            if (parado == null && correndo == null)
            {
                Debug.LogWarning("Cardinal: nenhum clipe de animação encontrado para " + origem.name +
                                 ". Se as animações estão em outro pacote, preencha 'Pasta De Animacoes' na ficha de arte.");
                return;
            }
            var animador = instancia.GetComponentInChildren<Animator>();
            if (animador == null) animador = instancia.AddComponent<Animator>();
            string caminho = Pasta + "/Animacoes/" + Seguro(origem.name) + ".controller";
            AssetDatabase.DeleteAsset(caminho);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(caminho);
            ctrl.AddParameter("Velocidade", AnimatorControllerParameterType.Float);
            ctrl.AddParameter("Atacar", AnimatorControllerParameterType.Trigger);
            var sm = ctrl.layers[0].stateMachine;
            var sParado = sm.AddState("Parado");
            sParado.motion = parado != null ? parado : correndo;
            sm.defaultState = sParado;
            if (correndo != null)
            {
                var sCorrendo = sm.AddState("Correndo");
                sCorrendo.motion = correndo;
                var ida = sParado.AddTransition(sCorrendo);
                ida.AddCondition(AnimatorConditionMode.Greater, 0.5f, "Velocidade");
                ida.hasExitTime = false;
                ida.duration = 0.1f;
                var volta = sCorrendo.AddTransition(sParado);
                volta.AddCondition(AnimatorConditionMode.Less, 0.5f, "Velocidade");
                volta.hasExitTime = false;
                volta.duration = 0.15f;
            }
            if (atacando != null)
            {
                var sAtaque = sm.AddState("Atacando");
                sAtaque.motion = atacando;
                var ir = sm.AddAnyStateTransition(sAtaque);
                ir.AddCondition(AnimatorConditionMode.If, 0f, "Atacar");
                ir.hasExitTime = false;
                ir.duration = 0.05f;
                var voltar = sAtaque.AddTransition(sParado);
                voltar.hasExitTime = true;
                voltar.exitTime = 0.9f;
                voltar.duration = 0.1f;
            }
            animador.runtimeAnimatorController = ctrl;
            animador.applyRootMotion = false;
        }

        static List<AnimationClip> Clipes(GameObject origem, string pastaExtra)
        {
            var lista = new List<AnimationClip>();
            var pastas = new List<string>();
            string caminho = AssetDatabase.GetAssetPath(origem);
            if (!string.IsNullOrEmpty(caminho))
            {
                foreach (var o in AssetDatabase.LoadAllAssetsAtPath(caminho))
                {
                    var c = o as AnimationClip;
                    if (c != null && !c.name.StartsWith("__preview__")) lista.Add(c);
                }
                pastas.Add(Path.GetDirectoryName(caminho).Replace('\\', '/'));
            }
            if (!string.IsNullOrEmpty(pastaExtra) && AssetDatabase.IsValidFolder(pastaExtra)) pastas.Add(pastaExtra);
            if (pastas.Count > 0)
                foreach (var guid in AssetDatabase.FindAssets("t:AnimationClip", pastas.ToArray()))
                    foreach (var o in AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath(guid)))
                    {
                        var c = o as AnimationClip;
                        if (c != null && !c.name.StartsWith("__preview__") && !lista.Contains(c)) lista.Add(c);
                    }
            return lista;
        }

        static AnimationClip Achar(List<AnimationClip> clipes, params string[] chaves)
        {
            foreach (var chave in chaves)
                foreach (var c in clipes)
                    if (c.name.ToLowerInvariant().Contains(chave)) return c;
            return null;
        }

        static string Seguro(string nome)
        {
            foreach (char ch in Path.GetInvalidFileNameChars()) nome = nome.Replace(ch, '_');
            return nome;
        }
    }
}
