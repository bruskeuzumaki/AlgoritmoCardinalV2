// Sons sintetizados na hora (sem arquivos): golpe, crítico, ferido, bigorna, clique, abate, erro, passo.
// Os de combate tocam na posição do mundo (3D): num fone surround, o golpe vem do lado de onde veio.
using System.Collections.Generic;
using UnityEngine;

namespace Cardinal
{
    public static class Sons
    {
        public static float volume = 0.8f;
        const int Taxa = 44100;
        static readonly Dictionary<string, AudioClip> clipes = new Dictionary<string, AudioClip>();
        static AudioSource fonte2D;
        static readonly System.Random rng = new System.Random(11);

        delegate float Gerador(float t, float dur);

        static AudioClip Clipe(string nome, float dur, Gerador g)
        {
            AudioClip c;
            if (clipes.TryGetValue(nome, out c) && c != null) return c;   // ver Visual.Icone: o clipe pode ter sido destruído entre Plays
            int n = Mathf.CeilToInt(dur * Taxa);
            var dados = new float[n];
            for (int i = 0; i < n; i++) dados[i] = Mathf.Clamp(g(i / (float)Taxa, dur), -1f, 1f);
            c = AudioClip.Create(nome, n, 1, Taxa, false);
            c.SetData(dados, 0);
            clipes[nome] = c;
            return c;
        }

        static float Ruido() { return (float)(rng.NextDouble() * 2.0 - 1.0); }
        static float Seno(float f, float t) { return Mathf.Sin(2f * Mathf.PI * f * t); }

        // pancada seca: ruído curto + baque grave
        static AudioClip Golpe { get { return Clipe("golpe", 0.18f, (t, d) => Ruido() * Mathf.Exp(-t * 45f) * 0.6f + Seno(120f - 200f * t, t) * Mathf.Exp(-t * 18f) * 0.8f); } }
        // crítico / habilidade: pancada + anel metálico
        static AudioClip Critico { get { return Clipe("critico", 0.45f, (t, d) => Ruido() * Mathf.Exp(-t * 40f) * 0.5f + Seno(150f, t) * Mathf.Exp(-t * 14f) * 0.7f
                                                                         + (Seno(820f, t) + 0.6f * Seno(1290f, t)) * Mathf.Exp(-t * 7f) * 0.25f); } }
        // você apanhou: baque grave e abafado
        static AudioClip Ferido { get { return Clipe("ferido", 0.25f, (t, d) => Seno(70f + 40f * Mathf.Exp(-t * 20f), t) * Mathf.Exp(-t * 11f) * 0.9f + Ruido() * Mathf.Exp(-t * 30f) * 0.25f); } }
        // martelo na bigorna: parciais inarmônicas, longas
        static AudioClip Bigorna { get { return Clipe("bigorna", 0.9f, (t, d) => (Seno(910f, t) + 0.7f * Seno(1460f, t) + 0.45f * Seno(2380f, t) + 0.3f * Seno(3310f, t))
                                                                         * Mathf.Exp(-t * 5.5f) * 0.25f + Ruido() * Mathf.Exp(-t * 60f) * 0.4f); } }
        static AudioClip Clique { get { return Clipe("clique", 0.05f, (t, d) => Seno(1800f, t) * Mathf.Exp(-t * 120f) * 0.5f); } }
        // abate: duas notas subindo
        static AudioClip Abate { get { return Clipe("abate", 0.5f, (t, d) => (t < 0.18f ? Seno(660f, t) : Seno(990f, t)) * Mathf.Exp(-(t % 0.18f) * 9f) * 0.35f); } }
        static AudioClip Erro { get { return Clipe("erro", 0.14f, (t, d) => Mathf.Sign(Seno(190f, t)) * 0.18f * (1f - t / d)); } }
        // aviso de golpe pesado: zumbido que sobe
        static AudioClip Aviso { get { return Clipe("aviso", 0.6f, (t, d) => Seno(220f + 260f * t / d, t) * 0.3f * Mathf.Sin(Mathf.PI * t / d)); } }
        static AudioClip Chiado { get { return Clipe("chiado", 1.0f, (t, d) => Ruido() * 0.35f * Mathf.Exp(-t * 2.5f) * (0.6f + 0.4f * Seno(13f, t))); } }

        static void Tocar2D(AudioClip c, float vol)
        {
            if (fonte2D == null)
            {
                var go = new GameObject("Sons 2D");
                Object.DontDestroyOnLoad(go);
                fonte2D = go.AddComponent<AudioSource>();
                fonte2D.spatialBlend = 0f;
            }
            fonte2D.PlayOneShot(c, vol * volume);
        }

        static void Tocar3D(AudioClip c, Vector3 onde, float vol) { AudioSource.PlayClipAtPoint(c, onde, vol * volume); }

        public static void AcertoNormal(Vector3 onde) { Tocar3D(Golpe, onde, 0.9f); }
        public static void AcertoForte(Vector3 onde) { Tocar3D(Critico, onde, 1f); }
        public static void Apanhou(Vector3 onde) { Tocar3D(Ferido, onde, 1f); }
        public static void AvisoDeGolpePesado(Vector3 onde) { Tocar3D(Aviso, onde, 0.9f); }
        public static void AbateFeito() { Tocar2D(Abate, 0.8f); }
        public static void Falha() { Tocar2D(Erro, 0.6f); }
        public static void Click() { Tocar2D(Clique, 0.6f); }
        public static void Martelada(float forca) { Tocar2D(Bigorna, 0.35f + 0.65f * Mathf.Clamp01(forca)); }
        public static void Tempera() { Tocar2D(Chiado, 0.9f); }
    }
}
