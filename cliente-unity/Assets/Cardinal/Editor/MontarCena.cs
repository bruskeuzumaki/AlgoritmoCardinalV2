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
using UnityEngine.EventSystems;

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
            if (arte != null && arte.jogador != null) ArmarMao(Modelo(arte.jogador, jog, arte.alturaDoJogador, arte.pastaDeAnimacoes ?? ""), arte.arma, aco, madeira);
            else
            {
                Prim(PrimitiveType.Capsule, "Corpo", jog, new Vector3(0, 1f, 0), new Vector3(0.9f, 1f, 0.9f), roupa);
                Prim(PrimitiveType.Sphere, "Cabeca", jog, new Vector3(0, 2.15f, 0), new Vector3(0.6f, 0.6f, 0.6f), pele);
                Prim(PrimitiveType.Cube, "Espada", jog, new Vector3(0.55f, 1.2f, 0.4f), new Vector3(0.1f, 0.1f, 1.3f), aco);
            }
            jog.gameObject.AddComponent<Animacao>();
            // os outros jogadores: cópias deste corpo (sem o script de movimento), criadas pela zona viva
            var moldeDeJogador = Object.Instantiate(jog.gameObject);
            moldeDeJogador.name = "Molde de outro jogador";
            moldeDeJogador.SetActive(false);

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
                    var bicho = Modelo(m.modelo, filho, m.altura, arte.pastaDeAnimacoes ?? "", m.giro);
                    Tingir(bicho, m.id, m.cor.a > 0f ? m.cor : CorPadrao(m.id));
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
            // zona viva: o "Monstro" vira o molde de cada criatura (o servidor diz quantas e quais)
            var zonaViva = cerebro.AddComponent<ZonaVivaCliente>();
            zonaViva.rede = rede; zonaViva.jogador = jc; zonaViva.modeloDeMonstro = mon; zonaViva.modeloDeJogador = moldeDeJogador.transform; zonaViva.hud = hud;
            mon.name = "Molde de criatura";

            // a vila: Mestra da Guilda e bigorna (tecla E)
            var ouro = Mat("Guilda", new Color32(0xc9, 0x9a, 0x3a, 255));
            var brasa = Mat("Brasa", new Color32(0xff, 0x7a, 0x2f, 255));
            var mestra = new GameObject("Mestra da Guilda").transform;
            mestra.position = new Vector3(-5, 0, -8);
            Prim(PrimitiveType.Capsule, "Manto", mestra, new Vector3(0, 1f, 0), new Vector3(0.9f, 1f, 0.9f), ouro);
            Prim(PrimitiveType.Sphere, "Cabeca", mestra, new Vector3(0, 2.15f, 0), new Vector3(0.6f, 0.6f, 0.6f), pele);
            Prim(PrimitiveType.Cube, "Quadro", mestra, new Vector3(-1.6f, 1.6f, 0), new Vector3(1.6f, 1.2f, 0.1f), madeira);
            Prim(PrimitiveType.Cube, "Poste", mestra, new Vector3(-1.6f, 0.6f, 0), new Vector3(0.12f, 1.2f, 0.12f), madeira);
            mestra.rotation = Quaternion.Euler(0, 160, 0);
            var bigorna = new GameObject("Bigorna").transform;
            bigorna.position = new Vector3(5, 0, -8);
            Prim(PrimitiveType.Cube, "Base", bigorna, new Vector3(0, 0.35f, 0), new Vector3(0.5f, 0.7f, 0.5f), madeira);
            Prim(PrimitiveType.Cube, "Bigorna", bigorna, new Vector3(0, 0.85f, 0), new Vector3(1.1f, 0.3f, 0.45f), aco);
            Prim(PrimitiveType.Cube, "Forno", bigorna, new Vector3(1.6f, 0.6f, 0.4f), new Vector3(1f, 1.2f, 1f), parede);
            Prim(PrimitiveType.Cube, "Brasa", bigorna, new Vector3(1.6f, 1.0f, -0.05f), new Vector3(0.6f, 0.3f, 0.12f), brasa);

            // cliques nos painéis (Guilda, forja)
            var es = new GameObject("EventSystem", typeof(EventSystem));
#if ENABLE_INPUT_SYSTEM
            es.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
#else
            es.AddComponent<StandaloneInputModule>();
#endif
            var painelGuilda = cerebro.AddComponent<PainelGuilda>();
            painelGuilda.rede = rede; painelGuilda.zona = zonaViva; painelGuilda.hud = hud;
            var forja = cerebro.AddComponent<ForjaCliente>();
            forja.rede = rede; forja.zona = zonaViva; forja.guilda = painelGuilda; forja.hud = hud;
            var vila = cerebro.AddComponent<Vila>();
            vila.jogador = jc; vila.hud = hud; vila.guilda = painelGuilda; vila.forja = forja; vila.mestraDaGuilda = mestra; vila.bigorna = bigorna;

            // ambientação: sol quente de fim de tarde, céu e chão coloridos na luz ambiente, neblina leve ao longe
            foreach (var luz in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (luz.type == LightType.Directional)
                {
                    luz.color = new Color(1f, 0.93f, 0.8f);
                    luz.intensity = 1.25f;
                    luz.shadows = LightShadows.Soft;
                    luz.transform.rotation = Quaternion.Euler(42f, -35f, 0f);
                }
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.62f, 0.72f, 0.88f);
            RenderSettings.ambientEquatorColor = new Color(0.55f, 0.6f, 0.55f);
            RenderSettings.ambientGroundColor = new Color(0.32f, 0.3f, 0.24f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = new Color(0.74f, 0.84f, 0.92f);
            RenderSettings.fogStartDistance = 45f;
            RenderSettings.fogEndDistance = 170f;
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

        // Instancia um modelo dentro de um objeto "Ajuste", que cuida da altura, do chão e da direção.
        // O ajuste fica fora do modelo porque há animações que escrevem escala e rotação na própria raiz dele
        // (o lobo ficava gigante e de lado). Com pastaDeAnimacoes != null, liga as animações e mede na pose de parado.
        static GameObject Modelo(GameObject origem, Transform pai, float altura, string pastaDeAnimacoes, float giro = 0f)
        {
            // antes de instanciar: isto pode reimportar os arquivos
            bool mesmoEsqueleto = pastaDeAnimacoes != null && UsarEsqueletoOriginal(ref origem, pastaDeAnimacoes);
            var ajuste = new GameObject("Ajuste").transform;
            ajuste.SetParent(pai, false);
            var go = PrefabUtility.InstantiatePrefab(origem) as GameObject;
            if (go == null) go = Object.Instantiate(origem);
            go.transform.SetParent(ajuste, false);
            ConsertarMateriais(go);
            if (pastaDeAnimacoes != null)
            {
                var animador = LigarAnimacoes(origem, go, pastaDeAnimacoes, mesmoEsqueleto);
                if (animador != null) VirarParaFrente(ajuste, go, pai);
                ajuste.rotation = Quaternion.AngleAxis(giro, Vector3.up) * ajuste.rotation;
            }
            var limites = LimitesReais(go);
            if (limites.size.y > 0.001f)
            {
                ajuste.localScale = ajuste.localScale * (altura / limites.size.y);
                limites = LimitesReais(go);
                ajuste.position += new Vector3(0, pai.position.y - limites.min.y, 0);
            }
            var an = go.GetComponentInChildren<Animator>();
            if (pastaDeAnimacoes != null && an != null && an.avatar != null && an.avatar.isHuman)
            {
                var pe = an.GetBoneTransform(HumanBodyBones.LeftFoot);
                var pes = ajuste.gameObject.AddComponent<PesNoChao>();
                if (pe != null) pes.tornozelo = Mathf.Max(0f, pe.position.y - pai.position.y);
            }
            return go;
        }

        static Color CorPadrao(string id)
        {
            return id == "lobo_cinzento" ? (Color)new Color32(0x7d, 0x87, 0x96, 255) : Color.white;
        }

        // Multiplica a cor de cada material por uma cópia só deste monstro (o material do pacote não muda).
        static void Tingir(GameObject go, string id, Color cor)
        {
            cor.a = 1f;
            if (cor == Color.white) return;
            var copias = new Dictionary<Material, Material>();   // o mesmo material pode estar em várias partes
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    Material copia;
                    if (copias.TryGetValue(mats[i], out copia)) { mats[i] = copia; continue; }
                    string caminho = Pasta + "/Materiais/" + Seguro(id + "_" + mats[i].name) + ".mat";
                    copia = new Material(mats[i]);
                    copia.color = mats[i].color * cor;
                    AssetDatabase.DeleteAsset(caminho);
                    AssetDatabase.CreateAsset(copia, caminho);
                    copias[mats[i]] = copia;
                    mats[i] = copia;
                }
                r.sharedMaterials = mats;
            }
        }

        // Todos os vértices do modelo na pose atual, em coordenadas do mundo. Os limites prontos do Unity não servem:
        // em malhas com esqueleto eles são folgados e não seguem a pose.
        static List<Vector3> Vertices(GameObject go)
        {
            var pontos = new List<Vector3>();
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var pele = r as SkinnedMeshRenderer;
                if (pele != null && pele.sharedMesh != null)
                {
                    var malha = new Mesh();
                    pele.BakeMesh(malha, true);
                    foreach (var v in malha.vertices) pontos.Add(pele.transform.TransformPoint(v));
                    Object.DestroyImmediate(malha);
                    continue;
                }
                var filtro = r.GetComponent<MeshFilter>();
                if (filtro == null || filtro.sharedMesh == null) continue;
                var b = filtro.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                    pontos.Add(r.transform.TransformPoint(new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z)));
            }
            return pontos;
        }

        static Bounds LimitesReais(GameObject go)
        {
            var pontos = Vertices(go);
            if (pontos.Count == 0) return Limites(go);
            var b = new Bounds(pontos[0], Vector3.zero);
            foreach (var p in pontos) b.Encapsulate(p);
            return b;
        }

        static string Simples(string nome) { return nome.ToLowerInvariant().Replace(".", "").Replace("_", "").Replace("-", "").Replace(" ", ""); }

        static Transform Osso(GameObject go, params string[] chaves)
        {
            foreach (var chave in chaves)
                foreach (var t in go.GetComponentsInChildren<Transform>(true))
                    if (t.GetComponent<Renderer>() == null && Simples(t.name).Contains(chave)) return t;
            return null;
        }

        // O jogo anda para +Z. Bicho de quatro patas pode vir virado para o lado: acha a frente pela cabeça e pela
        // cauda (ou quadril) e gira em passos de 90 graus. Em gente a cabeça fica em cima do quadril, e nada muda.
        static void VirarParaFrente(Transform ajuste, GameObject go, Transform pai)
        {
            var limites = LimitesReais(go);
            Vector3 frente = Vector3.zero;
            var cabeca = Osso(go, "head", "neck");
            var tras = Osso(go, "tail", "hips", "pelvis");
            if (cabeca != null && tras != null)
            {
                frente = cabeca.position - tras.position;
                frente.y = 0f;
                if (frente.magnitude < 0.3f * limites.size.y) return;
            }
            else
            {
                // sem nomes conhecidos: o corpo é o lado comprido e a cabeça, a ponta com o vértice mais alto
                float x = limites.size.x, z = limites.size.z;
                if (Mathf.Max(x, z) < 1.3f * Mathf.Min(x, z)) return;
                Vector3 alto = limites.center;
                foreach (var p in Vertices(go)) if (p.y > alto.y) alto = p;
                frente = x > z ? new Vector3(alto.x - limites.center.x, 0, 0) : new Vector3(0, 0, alto.z - limites.center.z);
                if (frente.magnitude < 0.01f * Mathf.Max(x, z)) return;
            }
            float angulo = Mathf.Round(Vector3.SignedAngle(frente, pai.forward, Vector3.up) / 90f) * 90f;
            ajuste.rotation = Quaternion.AngleAxis(angulo, Vector3.up) * ajuste.rotation;
        }

        // Personagem e animações em arquivos separados, mas com os mesmos ossos (KayKit): usa o esqueleto como ele é
        // (Generic), sem converter para Humanoid. A conversão perdia o movimento das pernas.
        static bool UsarEsqueletoOriginal(ref GameObject origem, string pastaExtra)
        {
            string meu = AssetDatabase.GetAssetPath(origem);
            AnimationClip parado, correndo, atacando;
            var disponiveis = Clipes(origem, pastaExtra);
            Escolher(disponiveis, out parado, out correndo, out atacando);
            var usados = new List<AnimationClip> { parado, correndo };
            foreach (var acao in Acoes) usados.Add(Achar(disponiveis, acao.chaves));
            var arquivos = new HashSet<string>();
            foreach (var c in usados)
                if (c != null && AssetDatabase.GetAssetPath(c) != meu) arquivos.Add(AssetDatabase.GetAssetPath(c));
            if (arquivos.Count == 0) return false;
            var meus = new HashSet<string>();
            foreach (var t in origem.GetComponentsInChildren<Transform>(true)) meus.Add(t.name);
            foreach (var a in arquivos)
            {
                var outro = AssetDatabase.LoadAssetAtPath<GameObject>(a);
                int iguais = 0;
                if (outro != null) foreach (var t in outro.GetComponentsInChildren<Transform>(true)) if (meus.Contains(t.name)) iguais++;
                if (iguais < 12)
                {
                    Debug.Log("Cardinal: " + a + " tem só " + iguais + " ossos em comum com " + origem.name + "; mantendo o esqueleto Humanoid.");
                    return false;
                }
            }
            ParaGeneric(meu);
            foreach (var a in arquivos) ParaGeneric(a);
            origem = AssetDatabase.LoadAssetAtPath<GameObject>(meu);
            return true;
        }

        static void ParaGeneric(string caminho)
        {
            var imp = AssetImporter.GetAtPath(caminho) as ModelImporter;
            if (imp == null || imp.animationType == ModelImporterAnimationType.Generic) return;
            imp.animationType = ModelImporterAnimationType.Generic;
            imp.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            imp.SaveAndReimport();
        }

        // Copia o clipe ligando cada curva ao osso de mesmo nome no personagem (o caminho até o osso pode mudar de
        // um arquivo para outro, e o Unity só liga pelo caminho completo).
        static AnimationClip Recaminhar(AnimationClip c, Transform raiz, string prefixo, bool repetir)
        {
            if (c == null) return null;
            var ossos = new Dictionary<string, string>();
            foreach (var t in raiz.GetComponentsInChildren<Transform>(true))
                if (t != raiz && !ossos.ContainsKey(t.name)) ossos[t.name] = AnimationUtility.CalculateTransformPath(t, raiz);
            var ligacoes = new List<EditorCurveBinding>();
            var curvas = new List<AnimationCurve>();
            var ligados = new HashSet<string>();
            foreach (var b in AnimationUtility.GetCurveBindings(c))
            {
                if (b.type != typeof(Transform) || string.IsNullOrEmpty(b.path)) continue;
                string osso = b.path.Substring(b.path.LastIndexOf('/') + 1);
                string caminho;
                if (!ossos.TryGetValue(osso, out caminho)) continue;
                var nova = b;
                nova.path = caminho;
                ligacoes.Add(nova);
                curvas.Add(AnimationUtility.GetEditorCurve(c, b));
                ligados.Add(osso);
            }
            int pernas = 0;
            foreach (var o in ligados) if (Simples(o).Contains("leg")) pernas++;
            if (repetir || ligados.Count == 0)
                Debug.Log("Cardinal: clipe " + c.name + " ligado a " + ligados.Count + " ossos de " + prefixo + " (" + pernas + " das pernas).");
            if (ligados.Count == 0) return c;
            var copia = new AnimationClip { frameRate = c.frameRate };
            AnimationUtility.SetEditorCurves(copia, ligacoes.ToArray(), curvas.ToArray());
            copia.EnsureQuaternionContinuity();
            var conf = AnimationUtility.GetAnimationClipSettings(copia);
            conf.loopTime = repetir;
            AnimationUtility.SetAnimationClipSettings(copia, conf);
            string destino = Pasta + "/Animacoes/" + Seguro(prefixo) + ".anim";
            AssetDatabase.DeleteAsset(destino);
            AssetDatabase.CreateAsset(copia, destino);
            return copia;
        }

        // Espada na mão direita: a da ficha, a "sword_1handed" do pacote ou, sem nenhuma, uma de formas simples.
        static void ArmarMao(GameObject personagem, GameObject arma, Material aco, Material madeira)
        {
            var mao = Osso(personagem, "handslotr", "handr", "righthand");
            if (mao == null) { Debug.LogWarning("Cardinal: não achei a mão direita de " + personagem.name + "; ele fica sem espada."); return; }
            if (mao.GetComponentInChildren<Renderer>() != null) return;   // o modelo já traz a arma
            if (arma == null)
                foreach (var guid in AssetDatabase.FindAssets("sword_1handed t:Model"))
                {
                    string caminho = AssetDatabase.GUIDToAssetPath(guid);
                    if (arma == null || Path.GetFileNameWithoutExtension(caminho).ToLowerInvariant() == "sword_1handed")
                        arma = AssetDatabase.LoadAssetAtPath<GameObject>(caminho);
                }
            if (arma != null)
            {
                var go = PrefabUtility.InstantiatePrefab(arma) as GameObject;
                if (go == null) go = Object.Instantiate(arma);
                go.transform.SetParent(mao, false);
                ConsertarMateriais(go);
                Debug.Log("Cardinal: espada " + AssetDatabase.GetAssetPath(arma) + " na mão de " + personagem.name + ".");
                return;
            }
            Debug.Log("Cardinal: não achei 'sword_1handed' no projeto; usando uma espada de formas simples. Para a do pacote, importe o arquivo e monte a cena de novo.");
            var simples = new GameObject("Espada simples").transform;
            simples.SetParent(mao, false);
            foreach (var parte in new[] {
                Prim(PrimitiveType.Cube, "Lamina", simples, new Vector3(0, 0.75f, 0), new Vector3(0.16f, 1.1f, 0.05f), aco),
                Prim(PrimitiveType.Cube, "Guarda", simples, new Vector3(0, 0.18f, 0), new Vector3(0.45f, 0.08f, 0.12f), madeira),
                Prim(PrimitiveType.Cube, "Cabo", simples, new Vector3(0, -0.08f, 0), new Vector3(0.08f, 0.45f, 0.08f), madeira) })
                Object.DestroyImmediate(parte.GetComponent<Collider>());
        }

        // Material rosa = shader que não é do URP (pacote feito para o pipeline antigo). Troca por um URP/Lit
        // com a mesma textura e cor, salvo em Assets/Cardinal/Materiais.
        static void ConsertarMateriais(GameObject go)
        {
            var urp = Shader.Find("Universal Render Pipeline/Lit");
            if (urp == null) return;
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var mats = r.sharedMaterials;
                bool mudou = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var m = mats[i];
                    if (m == null || m.shader == null || m.shader.name.StartsWith("Universal Render Pipeline")) continue;
                    string caminho = Pasta + "/Materiais/" + Seguro(m.name) + "_urp.mat";
                    var novo = AssetDatabase.LoadAssetAtPath<Material>(caminho);
                    if (novo == null)
                    {
                        novo = new Material(urp);
                        Texture tex = m.HasProperty("_MainTex") ? m.GetTexture("_MainTex") : null;
                        if (tex == null && m.HasProperty("_BaseMap")) tex = m.GetTexture("_BaseMap");
                        if (tex != null) novo.SetTexture("_BaseMap", tex);
                        novo.color = m.HasProperty("_Color") ? m.color : Color.white;
                        AssetDatabase.CreateAsset(novo, caminho);
                    }
                    mats[i] = novo;
                    mudou = true;
                }
                if (mudou) r.sharedMaterials = mats;
            }
        }

        // Parado e correndo precisam repetir ("Loop Time"); muitos pacotes vêm com isso desligado e a animação
        // toca uma vez e congela.
        // Clipes de personagem (Humanoid) também ficam com a altura presa aos pés, para o corpo não afundar no chão.
        static void Preparar(AnimationClip c, bool repetir)
        {
            if (c == null) return;
            string caminho = AssetDatabase.GetAssetPath(c);
            var imp = AssetImporter.GetAtPath(caminho) as ModelImporter;
            if (imp == null)
            {
                var conf = AnimationUtility.GetAnimationClipSettings(c);
                if (repetir && !conf.loopTime) { conf.loopTime = true; AnimationUtility.SetAnimationClipSettings(c, conf); EditorUtility.SetDirty(c); }
                return;
            }
            var clips = imp.clipAnimations;
            if (clips == null || clips.Length == 0) clips = imp.defaultClipAnimations;
            bool mudou = false;
            foreach (var ca in clips)
            {
                if (ca.name != c.name) continue;
                if (repetir && !ca.loopTime) { ca.loopTime = true; mudou = true; }
                if (imp.animationType == ModelImporterAnimationType.Human && !(ca.lockRootHeightY && ca.heightFromFeet && !ca.keepOriginalPositionY))
                {
                    ca.lockRootHeightY = true;          // Root Transform Position (Y): Bake Into Pose
                    ca.keepOriginalPositionY = false;
                    ca.heightFromFeet = true;           // Based Upon: Feet
                    mudou = true;
                }
                else if (imp.animationType != ModelImporterAnimationType.Human && ca.lockRootHeightY && ca.heightFromFeet)
                {
                    ca.lockRootHeightY = false;         // desfaz o ajuste de Humanoid de uma montagem anterior
                    ca.heightFromFeet = false;
                    ca.keepOriginalPositionY = true;
                    mudou = true;
                }
            }
            if (!mudou) return;
            imp.clipAnimations = clips;
            imp.SaveAndReimport();
        }

        static AnimationClip Carregar(string caminho, string nome)
        {
            if (string.IsNullOrEmpty(caminho)) return null;
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(caminho))
            {
                var r = o as AnimationClip;
                if (r != null && r.name == nome) return r;
            }
            return null;
        }

        static Bounds Limites(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return new Bounds(go.transform.position, Vector3.zero);
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        // Uma ação do personagem: o estado que o Animacao.cs chama pelo nome, os clipes que servem (em ordem de
        // preferência: nomes novos do KayKit, depois os antigos) e quanto ela pode durar.
        class Acao
        {
            public string estado; public bool repetir, fica; public float maximo; public string[] chaves;
            public Acao(string estado, bool repetir, bool fica, float maximo, params string[] chaves)
            { this.estado = estado; this.repetir = repetir; this.fica = fica; this.maximo = maximo; this.chaves = chaves; }
        }

        static readonly Acao[] Acoes =
        {
            new Acao("Golpe", false, false, 0.8f, "melee_1h_attack_slice_diagonal", "1h_melee_attack_slice_diagonal", "melee_1h_attack", "1h_melee_attack",
                     "melee_2h_attack", "2h_melee_attack", "attack", "bite"),
            new Acao("Golpe golpe_firme", false, false, 0.8f, "melee_1h_attack_chop", "1h_melee_attack_chop"),
            new Acao("Golpe investida", false, false, 0.8f, "melee_1h_attack_stab", "1h_melee_attack_stab"),
            new Acao("Golpe lamina_ressoante", false, false, 0.8f, "melee_1h_attack_slice_horizontal", "1h_melee_attack_slice_horizontal"),
            new Acao("Golpe brasa_na_lamina", false, false, 0.8f, "melee_1h_attack_jump_chop", "melee_2h_attack_slice", "2h_melee_attack_slice"),
            new Acao("Golpe martelo_de_batalha", false, false, 0.9f, "melee_2h_attack_chop", "2h_melee_attack_chop"),
            new Acao("Golpe olhar_do_armeiro", false, false, 0.8f, "melee_2h_attack_stab", "2h_melee_attack_stab"),
            new Acao("Golpe couraca_de_ferro", false, false, 0.9f, "melee_block_hit", "block_hit", "melee_block", "block"),
            new Acao("Conjurando", true, true, 0f, "ranged_magic_spellcasting", "spellcasting", "melee_2h_idle", "2h_melee_idle"),
            new Acao("Ferido", false, false, 0.6f, "hit_a", "hit_b", "hitreact", "hitrecieve"),
            new Acao("No ar", true, true, 0f, "jump_idle"),
            new Acao("Pouso", false, false, 0.35f, "jump_land"),
            new Acao("Caido", false, true, 0f, "death_a", "death_b", "death"),
        };

        // Cria o controlador: Parado <-> Correndo pelo parâmetro "Velocidade", e um estado para cada ação que o modelo
        // tem clipe. O Animacao.cs pede os estados pelo nome; o que não existir é ignorado (ou vira um bote).
        static Animator LigarAnimacoes(GameObject origem, GameObject instancia, string pastaExtra, bool mesmoEsqueleto)
        {
            AnimationClip parado, correndo, atacando;
            var disponiveis = Clipes(origem, pastaExtra);
            Escolher(disponiveis, out parado, out correndo, out atacando);
            if (parado == null && correndo == null)
            {
                Debug.LogWarning("Cardinal: nenhum clipe de animação encontrado para " + origem.name +
                                 ". Se as animações estão em outro pacote, preencha 'Pasta De Animacoes' na ficha de arte.");
                return null;
            }
            // Preparar reimporta o FBX, o que pode invalidar os outros clipes do mesmo arquivo: guarda onde cada um
            // está, prepara todos e só então carrega de novo.
            int n = Acoes.Length + 2;
            var escolhidos = new AnimationClip[n];
            var repetir = new bool[n];
            escolhidos[0] = parado; escolhidos[1] = correndo;
            repetir[0] = repetir[1] = true;
            for (int i = 0; i < Acoes.Length; i++) { escolhidos[i + 2] = Achar(disponiveis, Acoes[i].chaves); repetir[i + 2] = Acoes[i].repetir; }
            var caminhos = new string[n];
            var nomes = new string[n];
            for (int i = 0; i < n; i++)
            {
                if (escolhidos[i] == null) continue;
                caminhos[i] = AssetDatabase.GetAssetPath(escolhidos[i]);
                nomes[i] = escolhidos[i].name;
            }
            // com o esqueleto original os clipes são copiados logo abaixo: não é preciso mexer no arquivo do pacote
            if (!mesmoEsqueleto) for (int i = 0; i < n; i++) Preparar(Carregar(caminhos[i], nomes[i]), repetir[i]);
            for (int i = 0; i < n; i++) escolhidos[i] = Carregar(caminhos[i], nomes[i]);
            if (!mesmoEsqueleto) AvisarRigDiferente(origem, escolhidos[0] != null ? escolhidos[0] : escolhidos[1]);
            var animador = instancia.GetComponentInChildren<Animator>();
            if (animador == null) animador = instancia.AddComponent<Animator>();
            if (mesmoEsqueleto)
            {
                for (int i = 0; i < n; i++)
                    escolhidos[i] = Recaminhar(escolhidos[i], animador.transform, origem.name + "_" + (i < 2 ? (i == 0 ? "Parado" : "Correndo") : Acoes[i - 2].estado), repetir[i]);
            }
            parado = escolhidos[0];
            correndo = escolhidos[1];

            string caminho = Pasta + "/Animacoes/" + Seguro(origem.name) + ".controller";
            AssetDatabase.DeleteAsset(caminho);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(caminho);
            ctrl.AddParameter("Velocidade", AnimatorControllerParameterType.Float);
            var sm = ctrl.layers[0].stateMachine;
            var sParado = sm.AddState("Parado");
            sParado.motion = parado != null ? parado : correndo;
            sm.defaultState = sParado;
            AnimatorState sCorrendo = null;
            if (correndo != null)
            {
                sCorrendo = sm.AddState("Correndo");
                sCorrendo.motion = correndo;
                // só há clipe de andar (caso do lobo): toca mais rápido para acompanhar a corrida
                if (!nomes[1].ToLowerInvariant().Contains("run")) sCorrendo.speed = 1.8f;
                Ligar(sParado, sCorrendo, AnimatorConditionMode.Greater, 0.1f);
                Ligar(sCorrendo, sParado, AnimatorConditionMode.Less, 0.15f);
            }
            var feitas = new List<string>();
            for (int i = 0; i < Acoes.Length; i++)
            {
                var clipe = escolhidos[i + 2];
                if (clipe == null) continue;
                var acao = Acoes[i];
                var estado = sm.AddState(acao.estado);
                estado.motion = clipe;
                if (acao.maximo > 0f) estado.speed = Mathf.Max(1f, clipe.length / acao.maximo);
                feitas.Add(acao.estado + "=" + nomes[i + 2]);
                if (acao.fica) continue;            // sai só quando o jogo mandar (caído, no ar, conjurando)
                if (sCorrendo != null)
                {
                    var correr = Ligar(estado, sCorrendo, AnimatorConditionMode.Greater, 0.12f);
                    correr.hasExitTime = true;      // andando, não espera o fim do golpe: evita deslizar parado
                    correr.exitTime = 0.6f;
                }
                var voltar = estado.AddTransition(sParado);
                voltar.hasExitTime = true;
                voltar.exitTime = 0.9f;
                voltar.duration = 0.1f;
            }
            Debug.Log("Cardinal: ações de " + origem.name + ": " + (feitas.Count > 0 ? string.Join(", ", feitas) : "nenhuma além de parado e correndo") + ".");
            animador.runtimeAnimatorController = ctrl;
            animador.applyRootMotion = false;
            // deixa o modelo na pose de parado: é nela que a altura e a direção são medidas
            (parado != null ? parado : correndo).SampleAnimation(animador.gameObject, 0f);
            return animador;
        }

        static AnimatorStateTransition Ligar(AnimatorState de, AnimatorState para, AnimatorConditionMode modo, float duracao)
        {
            var t = de.AddTransition(para);
            t.AddCondition(modo, 0.5f, "Velocidade");
            t.hasExitTime = false;
            t.duration = duracao;
            return t;
        }

        static List<AnimationClip> Clipes(GameObject origem, string pastaExtra)
        {
            var lista = new List<AnimationClip>();
            var pastas = new List<string>();
            string caminho = AssetDatabase.GetAssetPath(origem);
            if (!string.IsNullOrEmpty(caminho))
            {
                // Só o próprio arquivo, se ele já traz animações: o esqueleto de um lobo não toca o clipe de outro
                // bicho da mesma pasta nem os de um personagem.
                foreach (var o in AssetDatabase.LoadAllAssetsAtPath(caminho))
                {
                    var c = o as AnimationClip;
                    if (c != null && !c.name.StartsWith("__preview__")) lista.Add(c);
                }
                if (lista.Exists(c => !EhPose(c))) return lista;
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

        static ModelImporter Importador(Object o)
        {
            return o == null ? null : AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(o)) as ModelImporter;
        }

        // Animação de outro arquivo só toca se os dois usarem o mesmo tipo de esqueleto (Generic ou Humanoid).
        static void AvisarRigDiferente(GameObject origem, AnimationClip clipe)
        {
            var a = Importador(origem);
            var b = Importador(clipe);
            if (a == null || b == null || a == b) return;
            if (a.animationType != b.animationType)
                Debug.LogWarning("Cardinal: o modelo " + origem.name + " é " + a.animationType + " e as animações são " + b.animationType +
                                 ". Elas não vão tocar. Use 'Cardinal > Converter personagem para Humanoid'.");
        }

        [MenuItem("Cardinal/Diagnosticar arte")]
        public static void Diagnosticar()
        {
            var arte = AssetDatabase.LoadAssetAtPath<VisualDoMundo>(Ficha);
            if (arte == null) { EditorUtility.DisplayDialog("Cardinal", "Não há ficha de arte. Use 'Cardinal > Criar ficha de arte'.", "OK"); return; }
            var sb = new System.Text.StringBuilder("=== Diagnóstico da ficha de arte ===\n");
            DiagnosticarModelo(sb, "Jogador", arte.jogador, arte.pastaDeAnimacoes);
            if (arte.monstros != null)
                foreach (var m in arte.monstros) if (m != null) DiagnosticarModelo(sb, "Monstro " + m.id, m.modelo, arte.pastaDeAnimacoes);
            sb.Append("Árvores: ").Append(arte.arvores == null ? 0 : System.Array.FindAll(arte.arvores, a => a != null).Length).Append(" modelo(s)\n");
            sb.Append("Casa: ").Append(arte.casa != null ? AssetDatabase.GetAssetPath(arte.casa) : "(forma simples)").Append("\n");
            sb.Append("Pasta de animações: ").Append(string.IsNullOrEmpty(arte.pastaDeAnimacoes) ? "(vazia)" :
                      arte.pastaDeAnimacoes + (AssetDatabase.IsValidFolder(arte.pastaDeAnimacoes) ? "" : "  <- PASTA NÃO EXISTE")).Append("\n");
            Debug.Log(sb.ToString());
            EditorUtility.DisplayDialog("Cardinal", "Diagnóstico escrito no Console. Copie o texto e mande no chat.", "OK");
        }

        static void DiagnosticarModelo(System.Text.StringBuilder sb, string rotulo, GameObject modelo, string pastaExtra)
        {
            sb.Append("\n[").Append(rotulo).Append("] ");
            if (modelo == null) { sb.Append("(forma simples)\n"); return; }
            sb.Append(AssetDatabase.GetAssetPath(modelo)).Append("\n");
            var imp = Importador(modelo);
            sb.Append("  esqueleto: ").Append(imp != null ? imp.animationType.ToString() : "(não é FBX)").Append("\n");
            var anim = modelo.GetComponentInChildren<Animator>();
            sb.Append("  Animator no modelo: ").Append(anim != null ? (anim.avatar != null ? "sim, avatar " + (anim.avatar.isHuman ? "Humanoid" : "Generic") : "sim, sem avatar") : "não").Append("\n");
            var clipes = Clipes(modelo, pastaExtra);
            sb.Append("  clipes encontrados (").Append(clipes.Count).Append("): ");
            for (int i = 0; i < Mathf.Min(20, clipes.Count); i++) sb.Append(clipes[i].name).Append(i < clipes.Count - 1 ? ", " : "");
            AnimationClip parado, correndo, atacando;
            Escolher(clipes, out parado, out correndo, out atacando);
            sb.Append("\n  escolhidos: parado=").Append(Nome(parado))
              .Append(", correndo=").Append(Nome(correndo))
              .Append(", atacando=").Append(atacando != null ? atacando.name : "(nenhum: usa o bote por código)").Append("\n");
            var shaders = new HashSet<string>();
            foreach (var r in modelo.GetComponentsInChildren<Renderer>(true))
                foreach (var m in r.sharedMaterials) if (m != null && m.shader != null) shaders.Add(m.shader.name);
            sb.Append("  shaders: ").Append(string.Join(", ", shaders)).Append("\n");
        }

        static string Nome(AnimationClip c) { return c == null ? "(nenhum)" : c.name; }

        [MenuItem("Cardinal/Converter personagem para Humanoid")]
        public static void ConverterParaHumanoid()
        {
            var arte = AssetDatabase.LoadAssetAtPath<VisualDoMundo>(Ficha);
            var imp = arte != null ? Importador(arte.jogador) : null;
            if (imp == null) { EditorUtility.DisplayDialog("Cardinal", "Ponha um modelo FBX em 'Jogador' na ficha de arte primeiro.", "OK"); return; }
            imp.animationType = ModelImporterAnimationType.Human;
            imp.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            imp.SaveAndReimport();
            Avatar avatar = null;
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(imp.assetPath)) if (o is Avatar) avatar = (Avatar)o;
            if (avatar == null || !avatar.isHuman)
            {
                EditorUtility.DisplayDialog("Cardinal", "O Unity não conseguiu mapear o esqueleto como Humanoid. Abra o FBX, aba Rig, 'Configure...' e confira os ossos.", "OK");
                return;
            }
            int n = 0;
            if (!string.IsNullOrEmpty(arte.pastaDeAnimacoes) && AssetDatabase.IsValidFolder(arte.pastaDeAnimacoes))
                foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { arte.pastaDeAnimacoes }))
                {
                    var ai = AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid)) as ModelImporter;
                    if (ai == null || ai == imp) continue;
                    ai.animationType = ModelImporterAnimationType.Human;
                    ai.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
                    ai.sourceAvatar = avatar;
                    ai.SaveAndReimport();
                    n++;
                }
            EditorUtility.DisplayDialog("Cardinal", "Personagem convertido para Humanoid" + (n > 0 ? " e " + n + " arquivo(s) de animação também" : "") +
                                        ". Agora rode 'Cardinal > Montar cena de teste' de novo.", "OK");
        }

        static bool EhPose(AnimationClip c) { return c.name.ToLowerInvariant().Replace("-", "").Replace("_", "").Contains("tpose"); }

        // Uma escolha só, usada ao montar a cena e no diagnóstico. A ordem das chaves é a preferência
        // (nomes novos do KayKit, "Melee_1H_Attack_...", e os antigos, "1H_Melee_Attack_..."; soco só em último caso).
        static void Escolher(List<AnimationClip> clipes, out AnimationClip parado, out AnimationClip correndo, out AnimationClip atacando)
        {
            parado = Achar(clipes, "idle_a", "idle", "parado");
            correndo = Achar(clipes, "running_a", "run", "gallop", "trot", "walk");
            atacando = Achar(clipes, Acoes[0].chaves);
        }

        // Nome exato primeiro ("Death_A" e não "Death_A_Pose"), depois quem contém a chave. Poses congeladas não servem.
        static AnimationClip Achar(List<AnimationClip> clipes, params string[] chaves)
        {
            foreach (var chave in chaves)
            {
                foreach (var c in clipes)
                {
                    string nome = c.name.ToLowerInvariant();
                    if (nome.Substring(nome.LastIndexOf('|') + 1) == chave) return c;
                }
                foreach (var c in clipes)
                {
                    string nome = c.name.ToLowerInvariant();
                    if (nome.Contains(chave) && !nome.EndsWith("pose")) return c;
                }
            }
            return null;
        }

        static string Seguro(string nome)
        {
            foreach (char ch in Path.GetInvalidFileNameChars()) nome = nome.Replace(ch, '_');
            return nome;
        }
    }
}
